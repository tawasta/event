##############################################################################
#
#    Author: Futural Oy
#    Copyright 2026- Futural Oy (https://futural.fi)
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

from odoo import models


class EventRegistrationSurveyXlsx(models.AbstractModel):
    """The survey answer report with one row per registration: the answers
    of all the surveys of the registration form are on the same row."""

    _name = "report.event_registration_survey_report_xlsx.registration_xlsx"
    _inherit = "report.survey_user_input_report_xlsx.user_input_report_xlsx"
    _description = "Event Registration Survey Answers XLSX"

    def _get_report_rows(self, records):
        return [
            (registration, registration.survey_answer_ids) for registration in records
        ]

    def _get_record_columns(self):
        return [
            (self.env._("Event"), 30, lambda registration: registration.event_id.name),
            (
                self.env._("Attendee"),
                25,
                lambda registration: registration.name or "",
            ),
            (self.env._("Email"), 30, lambda registration: registration.email or ""),
            (self.env._("Phone"), 18, lambda registration: registration.phone or ""),
            (
                self.env._("Company"),
                25,
                lambda registration: registration.company_name or "",
            ),
            (
                self.env._("Ticket"),
                22,
                lambda registration: registration.event_ticket_id.name or "",
            ),
            (
                self.env._("Status"),
                14,
                lambda registration: registration._fields["state"].convert_to_export(
                    registration.state, registration
                ),
            ),
            (
                self.env._("Registered on"),
                17,
                lambda registration: self._to_local(registration.create_date),
            ),
        ]

    def _get_sheet_name(self):
        return self.env._("Registrations")
