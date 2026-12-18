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
import json
import logging

# 2. Known third party imports:
# 3. Odoo imports (openerp):
from odoo import http
from odoo.exceptions import UserError
from odoo.http import request

# 4. Imports from Odoo modules:
from odoo.addons.website_event_sale.controllers.main import WebsiteEventSaleController

# 5. Local imports in the relative form:

# 6. Unknown third party imports:

_logger = logging.getLogger(__name__)


class EventRegistrationSurvey(WebsiteEventSaleController):
    def _merge_survey_post_data(self, post):
        """Merge the JSON-encoded ``post-data`` field into a flat dict.

        Survey answers are posted as one JSON-encoded field rather than
        individual form fields, since Odoo's POST binding only keeps the
        first value for a repeated name, dropping extra multiple_choice/
        matrix selections.

        :param dict post: values posted by the registration form
        :return: a copy of ``post`` with ``post-data`` merged in and removed
        :rtype: dict
        """
        post = dict(post)
        post_data_raw = post.pop("post-data", None)
        if post_data_raw:
            try:
                post_data = json.loads(post_data_raw)
            except json.JSONDecodeError:
                post_data = None
            if isinstance(post_data, dict):
                post.update(post_data)
            else:
                _logger.error("Failed to parse 'post-data' as a JSON object")
        return post

    @http.route()
    def registration_confirm(self, event, **post):
        """Merge the survey answers, then delegate to core.

        The sorted answers are stashed on the request so
        :meth:`_create_attendees_from_registration_post` can reuse them
        further down the call chain.

        :param event.event event: event the registration is for
        :param post: values posted by the registration form
        """
        post = self._merge_survey_post_data(post)
        if event.sudo().survey_ids:
            form_details = self._sort_form_details(post)
            # The browser check can be bypassed, so the answers are validated
            # again before any registration is created
            errors = request.env["event.registration"]._get_survey_answer_errors(
                event, form_details
            )
            if errors:
                raise UserError(
                    request.env._(
                        "Check the answers of the registration form and try again."
                    )
                )
            request.event_registration_survey_form_details = form_details
        return super().registration_confirm(event, **post)

    @http.route(
        '/event/<model("event.event"):event>/registration/survey/validate',
        type="jsonrpc",
        auth="public",
        website=True,
    )
    def registration_survey_validate(self, event, values):
        """Validate the survey answers of the registration form.

        Called by the form before it is submitted, so that the errors are
        shown in the form with the values the visitor entered.

        :param event.event event: event the registration is for
        :param dict values: the answers of the form, keyed by field name
        :return: error messages keyed by the id of the question element
        :rtype: dict
        """
        if not isinstance(values, dict):
            return {}
        return request.env["event.registration"]._get_survey_answer_errors(
            event, self._sort_form_details(values)
        )

    def _process_attendees_form(self, event, form_details):
        """Route to the survey-aware parser for events using a survey.

        Core calls this more than once per request (seat availability,
        then pricing), so the sorted details from
        :meth:`registration_confirm` are reused instead of re-sorting.

        :param event.event event: event the registration is for
        :param dict form_details: values posted by the registration form
        :return: list of dicts, one per attendee registration
        :rtype: list
        """
        if event.sudo().survey_ids:
            sorted_details = getattr(
                request, "event_registration_survey_form_details", None
            ) or self._sort_form_details(form_details)
            return self._process_attendees_form_survey(event, sorted_details)
        return super()._process_attendees_form(event, form_details)

    def _create_attendees_from_registration_post(self, event, registration_data):
        """Create the attendees, then schedule survey processing for each.

        :param event.event event: event the registration is for
        :param list registration_data: list of dicts, one per attendee
            registration
        :return: the created attendees
        :rtype: event.registration
        """
        attendees_sudo = super()._create_attendees_from_registration_post(
            event, registration_data
        )
        form_details = getattr(request, "event_registration_survey_form_details", None)
        if form_details:
            for reg, form_detail in zip(
                attendees_sudo, form_details.values(), strict=True
            ):
                reg.with_delay(eta=60).process_survey(reg.id, form_detail)
        return attendees_sudo

    def _process_attendees_form_survey(self, event, form_details):
        """Build the registration values from the sorted survey answers.

        The ticket and slot of each attendee go through core, so that a ticket
        of another event, or one that is not on sale, is refused as in core.

        :param event.event event: event the registration is for
        :param dict form_details: return value of :meth:`_sort_form_details`
        :return: list of dicts, one per attendee registration
        :rtype: list
        """
        core_registrations = self._process_attendees_tickets(event, form_details)

        registrations = {}
        # Only the questions of the surveys of this event, under the key of
        # their own survey, are read: those are the validated answers
        surveys = event.sudo().survey_ids
        for (registration_counter, registration_info), core_registration in zip(
            form_details.items(), core_registrations, strict=True
        ):
            registrations[registration_counter] = core_registration

            partner_values = {}
            for survey in surveys:
                survey_info = registration_info.get(str(survey.id))
                if not isinstance(survey_info, dict):
                    continue
                for current_question in survey.question_ids:
                    value = survey_info.get(str(current_question.id))
                    if not isinstance(value, str):
                        continue
                    if current_question.save_as_firstname:
                        partner_values["firstname"] = value
                    if current_question.save_as_lastname:
                        partner_values["lastname"] = value
                    if current_question.save_as_email:
                        partner_values["email"] = value
                    if current_question.save_as_phone:
                        partner_values["phone"] = value

            registrations[registration_counter].update(partner_values)

        for registration_counter, registration in registrations.items():  # noqa: B007
            lastname = registration.pop("lastname", "")
            firstname = registration.pop("firstname", "")
            registration["name"] = f"{lastname} {firstname}".strip()

        _logger.debug(
            "Registration values from controller:\n%s", list(registrations.values())
        )

        return list(registrations.values())

    def _process_attendees_tickets(self, event, form_details):
        """Check the ticket and slot of each attendee as core does.

        :param event.event event: event the registration is for
        :param dict form_details: return value of :meth:`_sort_form_details`
        :return: list of dicts with the ticket and slot, one per attendee, in
            the order of ``form_details``
        :rtype: list
        :raises UserError: if a ticket is not on sale for the event
        """
        core_details = {}
        for registration_counter, registration_info in form_details.items():
            core_details[f"{registration_counter}-event_ticket_id"] = (
                registration_info.get("event_ticket_id") or "0"
            )
            if registration_info.get("event_slot_id"):
                core_details[f"{registration_counter}-event_slot_id"] = (
                    registration_info["event_slot_id"]
                )
        return super()._process_attendees_form(event, core_details)

    def _sort_form_details(self, form_details):
        """Organize data posted from the attendee details form in a nested dictionary.

        Turns flat ``{counter}-{field}-{survey_counter}`` keys (e.g.
        ``'1-3-2': '0401234567'``) into ``{'1': {'2': {'3': '0401234567'}}}``,
        one sub-dict per attendee and per survey on their form.

        :param dict form_details: posted data from the frontend registration form
        :rtype: dict
        """
        registrations = {}
        for key, value in form_details.items():
            # Only "{counter}-..." fields are ours (see event_templates.xml);
            # anything else - csrf_token, nb_register-*, or a field posted by
            # an unrelated module - is left alone.
            if "-" not in key or key.startswith("nb_register"):
                continue
            registration_counter, attr_name = key.split("-", 1)
            if not registration_counter.isdigit():
                continue
            if registration_counter not in registrations:
                registrations[registration_counter] = {}
            if "-" in attr_name:
                field_name, survey_counter = attr_name.split("-", 1)
                registrations[registration_counter].setdefault(survey_counter, {})[
                    field_name
                ] = value
            else:
                registrations[registration_counter][attr_name] = value
        _logger.debug("Sorted registration details:\n%s", registrations)
        return registrations
