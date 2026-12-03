from odoo import models


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    def _compute_account_id(self):
        """Suggest the ticket rule's income account over the product's own one."""
        res = super()._compute_account_id()
        for line in self._filter_event_ticket_lines():
            wanted_income_account = line._get_event_rule_income_account()
            if not wanted_income_account:
                continue
            fiscal_position = line.move_id.fiscal_position_id
            line.account_id = fiscal_position.map_account(wanted_income_account)
        return res

    def _filter_event_ticket_lines(self):
        """Pick the product lines that deal with event sales."""
        event_lines = []
        for line in self:
            if line.display_type != "product" or not line.product_id:
                continue
            if not line.move_id.is_sale_document(include_receipts=True):
                continue
            # Invoice lines know the event only through the sale order line
            if not line.sale_line_ids[:1].event_id:
                continue
            event_lines.append(line)
        return self.browse().concat(*event_lines)

    def _get_event_rule_income_account(self):
        """Find the income account the ticket product's rule gives for the event tag."""
        self.ensure_one()
        account_obj = self.env["account.account"]
        # Billing users without event rights may recompute the account; only the
        # tags are read to pick the rule
        related_event = self.sale_line_ids[:1].event_id.sudo()
        events_analytic_accounting_tags = related_event._get_analytic_accounting_tags()

        if len(events_analytic_accounting_tags) != 1:
            # Without a rule tag there is no rule; several are blocked on the event
            return account_obj

        for rule in self.product_id.product_event_analytic_accounting_rule_ids:
            if rule.event_tag_id != events_analytic_accounting_tags[0]:
                continue
            # The field is limited to accounting users, but billing users run this
            # directly through the invoice's fiscal position update button
            wanted_income_account = rule.sudo().income_account_id
            if not wanted_income_account:
                return account_obj
            # Branches use the accounts of their parent companies. A rule shared
            # between companies can hold only one company's account.
            if wanted_income_account.company_id not in self.company_id.parent_ids:
                return account_obj
            return wanted_income_account
        return account_obj
