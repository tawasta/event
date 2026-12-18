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
# 2. Known third party imports:
# 3. Odoo imports (openerp):
from odoo import fields, models

# 4. Imports from Odoo modules:

# 5. Local imports in the relative form:

# 6. Unknown third party imports:


class SurveyUserInput(models.Model):
    # 1. Private attributes
    _name = "survey.user_input"
    _inherit = ["survey.user_input", "mail.thread", "mail.activity.mixin"]

    # 2. Fields declaration
    event_ticket_id = fields.Many2one(
        "event.event.ticket", string="Event Ticket", readonly=True, store=True
    )
    event_id = fields.Many2one("event.event", string="Event", readonly=True, store=True)
    registration_id = fields.Many2one(
        "event.registration", string="Event Registration", readonly=True, store=True
    )
    phone = fields.Char(readonly=True)
    firstname = fields.Char(
        "First Name",
        help="Attendee first name, mainly used to identify him in the survey "
        "session leaderboard.",
    )
    lastname = fields.Char(
        "Last Name",
        help="Attendee last name, mainly used to identify him in the survey "
        "session leaderboard.",
    )

    # 4. Compute and search fields, in the same order that fields declaration

    # 5. Constraints and onchanges

    # 6. CRUD methods

    # 7. Action methods

    # 8. Business methods


class SurveyUserInputLine(models.Model):
    # 1. Private attributes
    _inherit = "survey.user_input.line"

    # 2. Fields declaration
    event_ticket_id = fields.Many2one(
        related="user_input_id.event_ticket_id",
        string="Event Ticket",
        readonly=True,
        store=True,
    )
    event_id = fields.Many2one(
        related="user_input_id.event_id", string="Event", readonly=True, store=True
    )
    registration_id = fields.Many2one(
        related="user_input_id.registration_id",
        string="Event Registration",
        readonly=True,
        store=True,
    )

    # 3. Default methods

    # 4. Compute and search fields, in the same order that fields declaration

    # 5. Constraints and onchanges

    # 6. CRUD methods

    # 7. Action methods

    # 8. Business methods
