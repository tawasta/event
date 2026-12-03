from odoo import fields, models


class AccountAnalyticDistributionModel(models.Model):
    _inherit = "account.analytic.distribution.model"

    generated_from_event_rules = fields.Boolean(
        string="Generated from Event Rules",
        copy=False,
        help="Created from the event analytic accounting rules of the ticket "
        "products. Generating analytic distributions on the event keeps this "
        "model up to date. Untick to keep manual changes.",
    )

    def _get_fields_to_check(self):
        # Core matches on every field of the model, so a ticked flag that the
        # lines never send would stop generated models from being suggested.
        # The result may be a set or a list, depending on the other overrides.
        return [
            fname
            for fname in super()._get_fields_to_check()
            if fname != "generated_from_event_rules"
        ]
