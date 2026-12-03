from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

INCOME_ACCOUNT_TYPES = ("income", "income_other")


class ProductEventAnalyticAccountingRule(models.Model):
    _inherit = "product.event.analytic.accounting.rule"

    # The analytic accounting group, which may edit the rules, is given to all
    # internal users, so the account steering revenue is limited like in core
    income_account_id = fields.Many2one(
        "account.account",
        ondelete="restrict",
        domain=[
            ("deprecated", "=", False),
            ("account_type", "in", INCOME_ACCOUNT_TYPES),
        ],
        groups="account.group_account_readonly",
        help="Income account suggested for the invoice lines of the tickets that "
        "are sold with this product in the events that have the tag",
    )

    @api.constrains("income_account_id")
    def _check_income_account_type(self):
        """Enforce the field domain also for values written outside the form."""
        for rule in self:
            income_account = rule.income_account_id
            if not income_account:
                continue
            if income_account.deprecated or (
                income_account.account_type not in INCOME_ACCOUNT_TYPES
            ):
                raise ValidationError(
                    _(
                        "The account %(account)s of the rule must be an active "
                        "income account.",
                        account=income_account.display_name,
                    )
                )

    @api.constrains("income_account_id", "company_id")
    def _check_income_account_company(self):
        """Keep the income account usable in the company of the analytic account."""
        for rule in self:
            if not rule.income_account_id or not rule.company_id:
                continue
            # Branches use the accounts of their parent companies
            if rule.income_account_id.company_id not in rule.company_id.parent_ids:
                raise ValidationError(
                    _(
                        "The income account %(account)s must belong to the company "
                        "of the analytic account %(analytic_account)s of the rule, "
                        "or to its parent company.",
                        account=rule.income_account_id.display_name,
                        analytic_account=rule.analytic_account_id.display_name,
                    )
                )
