from odoo import api, models


class EventType(models.Model):
    _inherit = "event.type"

    # Events copy the tags of their template, so a wrong template is stopped
    # before it breaks every event created from it
    @api.constrains("tag_ids")
    def _check_single_analytic_accounting_tag(self):
        for event_type in self:
            event_type.tag_ids._check_single_analytic_accounting_tag(
                event_type.display_name
            )
