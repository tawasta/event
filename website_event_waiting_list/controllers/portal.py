from odoo.http import request

from odoo.addons.website_my_events.controllers.portal import PortalMyEvents


class PortalMyEventsWaitingList(PortalMyEvents):
    def _get_state_labels(self):
        labels = super()._get_state_labels()
        labels["wait"] = request.env._("On the waiting list")
        return labels

    def _get_state_badge_classes(self):
        classes = super()._get_state_badge_classes()
        classes["wait"] = "text-bg-warning"
        return classes
