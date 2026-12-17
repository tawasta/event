import json
from urllib.parse import urlencode

from odoo.http import request, route

from odoo.addons.website_event_booth_sale.controllers.event_booth import (
    WebsiteEventBoothController,
)


class WebsiteEventBoothForceLoginController(WebsiteEventBoothController):
    @route()
    def event_booth_contact_form(self, event, booth_ids=None, booth_category_id=None):
        # Return to this same form after login so the booth selection is kept
        if request.env.user._is_public():
            return request.redirect(
                self._get_booth_login_url(request.httprequest.full_path)
            )
        return super().event_booth_contact_form(
            event, booth_ids=booth_ids, booth_category_id=booth_category_id
        )

    @route()
    def event_booth_registration_confirm(
        self, event, booth_category_id, event_booth_ids, **kwargs
    ):
        # Stop before the core existing-email check, which would otherwise tell
        # a public caller whether an email belongs to a partner. The JS follows
        # the redirect, e.g. when the session was revoked while the form was open.
        if request.env.user._is_public():
            login_url = self._get_booth_login_url(f"/event/{event.id}/booth")
            return json.dumps({"redirect": login_url})
        return super().event_booth_registration_confirm(
            event, booth_category_id, event_booth_ids, **kwargs
        )

    def _get_booth_login_url(self, redirect_path):
        return "/web/login?" + urlencode({"redirect": redirect_path})
