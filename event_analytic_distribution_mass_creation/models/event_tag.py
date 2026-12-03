from odoo import _, models
from odoo.exceptions import ValidationError


class EventTag(models.Model):
    _inherit = "event.tag"

    def _check_single_analytic_accounting_tag(self, record_name):
        """Helper for blocking the use of several rule tags"""
        analytic_accounting_tags = self.filtered(
            "category_id.use_in_analytic_accounting_rules"
        )

        if len(analytic_accounting_tags) <= 1:
            return

        raise ValidationError(
            _(
                "%(name)s has several tags from the categories used in analytic "
                "accounting rules: %(tags)s. Keep only one of them.",
                name=record_name,
                tags=", ".join(analytic_accounting_tags.mapped("display_name")),
            )
        )
