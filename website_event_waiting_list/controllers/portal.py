from odoo import _

from odoo.addons.website_my_events.controllers.portal import PortalMyEvents


class PortalMyEventsWaitingList(PortalMyEvents):
    def _get_state_labels(self):
        labels = super()._get_state_labels()
        labels["wait"] = _("On the waiting list")
        return labels

    def _get_state_badge_classes(self):
        classes = super()._get_state_badge_classes()
        classes["wait"] = "text-bg-warning"
        return classes
