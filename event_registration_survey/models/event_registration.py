##############################################################################
#
#    Author: Oy Tawasta OS Technologies Ltd.
#    Copyright 2021- Oy Tawasta OS Technologies Ltd. (https://tawasta.fi)
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program. If not, see http://www.gnu.org/licenses/agpl.html
#
##############################################################################
# 1. Standard library imports:
import logging

# 2. Known third party imports:
# 3. Odoo imports (openerp):
from odoo import api, fields, models

_logger = logging.getLogger(__name__)

# 4. Imports from Odoo modules:

# 5. Local imports in the relative form:

# 6. Unknown third party imports:

# Value of the "other" choice of a choice question; its text is the comment
OTHER_CHOICE_VALUE = "-1"


class EventRegistration(models.Model):
    # 1. Private attributes
    _inherit = "event.registration"

    # 2. Fields declaration
    survey_answer_ids = fields.Many2many(
        "survey.user_input", string="Survey User Input", readonly=True
    )

    # 3. Default methods

    # 4. Compute and search fields, in the same order that fields declaration

    # 5. Constraints and onchanges

    # 6. CRUD methods

    # 7. Action methods

    # 8. Business methods
    @api.model
    def _parse_survey_answers(self, registration_info):
        """Turn the posted answers of one attendee into survey answers.

        The keys are "{question_id}" for an answer, "{question_id}_{row_id}"
        for a matrix row and "{question_id}_comment" for a comment.

        :param dict registration_info: the answers of one attendee, keyed by
            survey id, as sorted by the registration controller
        :return: ``{survey_id: {"answers": {question_id: answer},
            "comments": {question_id: comment}}}``
        :rtype: dict
        """
        parsed = {}
        for survey_key, details in registration_info.items():
            if not isinstance(details, dict) or not str(survey_key).isdigit():
                continue
            answers = {}
            comments = {}
            for key, value in details.items():
                question_key, _separator, suffix = key.partition("_")
                # The values come from the browser: only text, or a list of
                # texts for checkboxes, is an answer
                if not question_key.isdigit() or not self._is_posted_answer(value):
                    continue
                question_id = int(question_key)
                if suffix == "comment":
                    if isinstance(value, str):
                        comments[question_id] = value.strip()
                elif suffix.isdigit():
                    columns = value if isinstance(value, list) else [value]
                    column_ids = [int(col) for col in columns if str(col).isdigit()]
                    if column_ids:
                        answers.setdefault(question_id, {})[int(suffix)] = column_ids
                elif not suffix:
                    answers[question_id] = self._remove_other_choice(value)
            parsed[int(survey_key)] = {"answers": answers, "comments": comments}
        return parsed

    @api.model
    def _get_question_answer(self, question, answers):
        """The answer to the question, if its shape fits the question type.

        Survey's validation expects a dict for a matrix, a list or a text for
        a choice and a text otherwise; any other shape is no answer.
        """
        answer = answers.get(question.id)
        if question.question_type == "matrix":
            expected = dict
        elif question.question_type in ("simple_choice", "multiple_choice"):
            expected = (list, str)
        else:
            expected = str
        return answer if isinstance(answer, expected) else None

    @api.model
    def _is_posted_answer(self, value):
        """Whether the value is a text or a list of texts."""
        if isinstance(value, list):
            return all(isinstance(item, str) for item in value)
        return isinstance(value, str)

    @api.model
    def _remove_other_choice(self, value):
        """Drop the "other" choice, as its answer is the comment.

        No choice is an empty list, as survey sends it: an empty string would
        be saved as an empty choice next to the comment.
        """
        if isinstance(value, list):
            return [item for item in value if item != OTHER_CHOICE_VALUE]
        return [] if value == OTHER_CHOICE_VALUE else value

    @api.model
    def _get_active_survey_questions(self, survey, answers):
        """Return the questions of the survey shown with these answers.

        A conditional question is shown when one of its triggering answers is
        selected, as in the registration form.

        :param survey.survey survey: survey of the registration form
        :param dict answers: answers keyed by question id
        :rtype: survey.question
        """
        selected_ids = set()
        choice_questions = survey.question_ids.filtered(
            lambda question: question.question_type
            in ("simple_choice", "multiple_choice")
        )
        for question in choice_questions:
            value = answers.get(question.id)
            values = value if isinstance(value, list) else [value]
            selected_ids.update(int(item) for item in values if str(item).isdigit())
        return survey.question_ids.filtered(
            lambda question: not question.triggering_answer_ids
            or selected_ids & set(question.triggering_answer_ids.ids)
        )

    @api.model
    def _get_survey_answer_errors(self, event, form_details):
        """Validate the survey answers of every attendee with survey's rules.

        :param event.event event: event the registration is for
        :param dict form_details: the answers of the attendees, as sorted by
            the registration controller
        :return: error messages keyed by the id of the question element of the
            form, "{counter}-{question_id}-{survey_id}"
        :rtype: dict
        """
        errors = {}
        surveys = event.sudo().survey_ids
        for counter, registration_info in form_details.items():
            parsed = self._parse_survey_answers(registration_info)
            for survey in surveys:
                details = parsed.get(survey.id, {"answers": {}, "comments": {}})
                questions = self._get_active_survey_questions(
                    survey, details["answers"]
                )
                for question in questions:
                    answer = self._get_question_answer(question, details["answers"])
                    comment = details["comments"].get(question.id)
                    error = self._get_required_answer_error(
                        question, answer, comment
                    ) or question.validate_question(answer, comment).get(question.id)
                    if error:
                        errors[f"{counter}-{question.id}-{survey.id}"] = error
        return errors

    @api.model
    def _get_required_answer_error(self, question, answer, comment):
        """The error of a required question without an answer.

        Survey skips this check when its participants can go back to earlier
        pages and checks it on the last page instead; the registration form
        has one page, so it is checked here for every survey.
        """
        if not question.constr_mandatory or answer:
            return False
        if comment and question.comment_count_as_answer:
            return False
        return question.constr_error_msg or self.env._(
            "This question requires an answer."
        )

    def _get_survey_attendee_values(self, survey, answers):
        """The details of the attendee for their answer sheet.

        :param survey.survey survey: survey of the registration form
        :param dict answers: the attendee's answers keyed by question id
        :rtype: dict
        """
        self.ensure_one()
        values = {
            "email": self.email,
            "nickname": self.name,
            "phone": self.phone,
            "firstname": False,
            "lastname": False,
        }
        for question in survey.question_ids:
            answer = answers.get(question.id)
            if not isinstance(answer, str):
                continue
            if question.save_as_firstname:
                values["firstname"] = answer
            if question.save_as_lastname:
                values["lastname"] = answer
        return values

    @api.private
    def process_survey(self, registration_id, survey_info):
        """Save the survey answers of the registration (queue job).

        Not callable over RPC, as the answers are saved as superuser.

        :param int registration_id: registration of the attendee
        :param dict survey_info: the answers of the attendee, as sorted by the
            registration controller
        """
        registration = self.browse(registration_id)
        # A rerun of the job must not save the answers again
        if registration.survey_answer_ids:
            return
        parsed = self._parse_survey_answers(survey_info)
        # The ids come from the posted form, so only the surveys of the event of
        # this registration, and the questions of those surveys, are saved
        surveys = registration.event_id.sudo().survey_ids.filtered(
            lambda survey: survey.id in parsed
        )
        answer_ids = []
        for survey in surveys:
            details = parsed[survey.id]
            answer_sudo = survey._create_answer(
                user=self.env.user, test_entry=False, check_attempts=False
            )
            # The user who registered can register other attendees too: the
            # answer sheet gets the attendee's own details and answers instead
            # of the ones prefilled from the user
            answer_sudo.user_input_line_ids.unlink()
            answer_sudo.write(
                registration._get_survey_attendee_values(survey, details["answers"])
            )
            posted_questions = survey.question_ids.browse(
                list(set(details["answers"]) | set(details["comments"]))
            )
            questions = (
                self._get_active_survey_questions(survey, details["answers"])
                & posted_questions
            )
            for question in questions:
                answer = self._get_question_answer(question, details["answers"])
                comment = details["comments"].get(question.id)
                if question.validate_question(answer, comment):
                    _logger.info(
                        "Invalid answer to question %s of registration %s",
                        question.id,
                        registration.id,
                    )
                    continue
                answer_sudo._save_lines(question, answer, comment)
            answer_sudo.write(
                {
                    "event_ticket_id": registration.event_ticket_id.id,
                    "event_id": registration.event_id.id,
                    "registration_id": registration.id,
                }
            )
            answer_sudo._mark_done()
            answer_ids.append(answer_sudo.id)
        registration.write({"survey_answer_ids": [(6, 0, answer_ids)]})
