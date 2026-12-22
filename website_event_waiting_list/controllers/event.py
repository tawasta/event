##############################################################################
#
#    Author: Futural Oy
#    Copyright 2021- Futural Oy (https://futural.fi)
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
import logging

from odoo import http
from odoo.exceptions import ValidationError
from odoo.http import request

from odoo.addons.website_event.controllers.main import WebsiteEventController

from ..models.event_event import BYPASS_SEATS_CHECK_CONTEXT_KEY

_logger = logging.getLogger(__name__)


class WebsiteEventControllerWaiting(WebsiteEventController):
    def _prepare_registration_new_values(self, event, **post):
        """Let one seat of a sold out ticket be ordered for the waiting list.

        Core stops an order of a sold out ticket. With a waiting list it can be
        ordered once, and the registration joins the waiting list. The other
        tickets keep the limits of core, so their seats are not counted with the
        waiting ones.
        """
        values = super()._prepare_registration_new_values(event, **post)
        if not values or not event.waiting_list:
            return values
        slot = request.env["event.slot"].browse(int(values["event_slot_id"] or 0))
        no_ticket = request.env["event.event.ticket"]
        orders = values["tickets"]
        sold_out = event._are_sold_out(
            [(slot, order["ticket"] or no_ticket) for order in orders]
        )
        waiting, seated = [], []
        for order, is_sold_out in zip(orders, sold_out, strict=True):
            (waiting if is_sold_out else seated).append(order)
        waiting_ok = all(order["quantity"] <= 1 for order in waiting)
        seated_ok = all(
            order["quantity"] <= order["current_limit_per_order"] for order in seated
        )
        values["limit_check"] = waiting_ok and seated_ok
        if event.seats_limited:
            seats_available = slot.seats_available if slot else event.seats_available
            # Below zero when the limit was lowered under the registrations
            values["availability_check"] = sum(
                order["quantity"] for order in seated
            ) <= max(seats_available, 0)
        return values

    @http.route()
    def registration_confirm(self, event, **post):
        """Let one seat of a sold out slot or ticket join the waiting list.

        Only the first check of core, which stops an order of a sold out slot or
        ticket, allows one seat of it (see
        ``event.event._verify_seats_availability``). A cancelled or ended event
        has no waiting list, so core's check stays for it.
        """
        if event.waiting_list and event.event_registrations_open:
            event = event.with_context(**{BYPASS_SEATS_CHECK_CONTEXT_KEY: True})
        return super().registration_confirm(event, **post)

    def _get_registration_confirm_values(self, event, attendees_sudo):
        """Tell the confirmation page which of the registrations are waiting.

        The waiting ones get no tickets, so they are left out of ``attendees``.
        """
        values = super()._get_registration_confirm_values(event, attendees_sudo)
        waiting = attendees_sudo.filtered(lambda r: r.state == "wait")
        values["attendees"] = attendees_sudo - waiting
        values["waiting_attendees"] = waiting
        values["all_waiting"] = bool(waiting) and waiting == attendees_sudo
        return values

    def _get_waiting_registration(self, event, token):
        """Return the registration of this event that owns the token, or nothing.

        sudo: the visitor is usually public and cannot read registrations, the
        unguessable token from the emailed link is the proof of access.
        """
        return (
            request.env["event.registration"]
            .sudo()
            .search(
                [
                    ("event_id", "=", event.id),
                    ("waiting_list_access_token", "=", token),
                ],
                limit=1,
            )
        )

    @http.route(
        ['/event/<model("event.event"):event>/waiting-list/manage/<string:token>'],
        type="http",
        auth="public",
        methods=["GET"],
        website=True,
        sitemap=False,
        readonly=True,
    )
    def waiting_list_manage(self, event, token, confirm_failed=None, **post):
        """Public page to confirm or cancel a waiting-list registration.

        Deliberately independent of ``website_event_cancellation``: own
        token, route and page, so this module never needs that one
        installed.
        """
        registration = self._get_waiting_registration(event, token)
        if not registration:
            raise request.not_found()
        return request.render(
            "website_event_waiting_list.manage_waiting_registration",
            {
                # The event of the registration comes from sudo: an event that is
                # not published cannot be read by the public visitor
                "event": registration.event_id,
                "registration": registration,
                "confirm_failed": bool(confirm_failed),
            },
        )

    @http.route(
        ['/event/<model("event.event"):event>/waiting-list/manage/<string:token>'],
        type="http",
        auth="public",
        methods=["POST"],
        website=True,
        sitemap=False,
    )
    def waiting_list_manage_action(self, event, token, new_state=None, **post):
        """Confirm or cancel the waiting registration. Only POST changes the state."""
        registration = self._get_waiting_registration(event, token)
        if not registration:
            raise request.not_found()
        confirm_failed = False
        # Only a registration on the waiting list can be changed from here
        if registration.state == "wait":
            if new_state == "open":
                confirm_failed = not self._confirm_waiting_registration(registration)
            elif new_state == "cancel":
                registration.action_waiting_cancel()
        # Redirect so a page reload does not resubmit the form
        path = request.httprequest.path
        return request.redirect(f"{path}?confirm_failed=1" if confirm_failed else path)

    def _confirm_waiting_registration(self, registration):
        """Confirm the registration. Returns whether it succeeded."""
        try:
            with request.env.cr.savepoint():
                registration.with_context(
                    waiting_list_defer_mail=True
                ).action_waiting_confirm()
        except ValidationError as exc:
            # Someone else took the seat between the email being sent and this
            # click. The page shows it is no longer confirmable.
            _logger.info(
                "Waiting-list confirmation of registration %s rejected: %s",
                registration.id,
                exc,
            )
            return False
        # Outside the savepoint: core commits while sending the mails
        registration._update_mail_schedulers()
        return True
