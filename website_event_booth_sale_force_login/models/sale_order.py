from odoo import _, models
from odoo.exceptions import AccessError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _cart_update(self, product_id, line_id=None, add_qty=0, set_qty=0, **kwargs):
        # The shop cart routes pass extra request keys through to here, so this
        # is the one place that catches every way of booking a booth
        if kwargs.get("event_booth_pending_ids") and self.env.user._is_public():
            raise AccessError(_("Sign in to book an event booth."))
        return super()._cart_update(
            product_id, line_id=line_id, add_qty=add_qty, set_qty=set_qty, **kwargs
        )
