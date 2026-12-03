from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestTicketIncomeAccount(AccountTestInvoicingCommon):
    """Which income account does the invoice line of an event ticket get?

    One ticket product, "Standard ticket", is used for all events. It has its
    own income account, and its event tag rules give the tickets of concerts
    and theatre plays income accounts of their own:

        Event tag   Income account of the rule
        ---------   --------------------------
        Concert     Concert ticket income
        Theatre     Theatre ticket income

    The tags "Concert" and "Theatre" belong to the category "Event type",
    which is used in the rules. The tag "Finnish" belongs to the category
    "Language", which is not.

    Each test sells tickets on a sales order, creates the invoice the normal
    way and checks the income account of the invoice lines.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.company_data["company"]

        # Only analytic accounting users may create the rules of a product
        cls.user.groups_id |= cls.env.ref("analytic.group_analytic_accounting")

        cls._create_income_accounts()
        cls._create_event_tags()
        cls._create_ticket_product_with_rules()

    @classmethod
    def _create_income_accounts(cls):
        cls.product_income_account = cls.company_data["default_account_revenue"]
        cls.concert_income_account = cls.copy_account(
            cls.product_income_account, {"name": "Concert ticket income"}
        )
        cls.theatre_income_account = cls.copy_account(
            cls.product_income_account, {"name": "Theatre ticket income"}
        )

    @classmethod
    def _create_event_tags(cls):
        event_type_category = cls.env["event.tag.category"].create(
            {"name": "Event type", "use_in_analytic_accounting_rules": True}
        )
        cls.concert_tag = cls.env["event.tag"].create(
            {"name": "Concert", "category_id": event_type_category.id}
        )
        cls.theatre_tag = cls.env["event.tag"].create(
            {"name": "Theatre", "category_id": event_type_category.id}
        )

        language_category = cls.env["event.tag.category"].create(
            {"name": "Language", "use_in_analytic_accounting_rules": False}
        )
        cls.finnish_tag = cls.env["event.tag"].create(
            {"name": "Finnish", "category_id": language_category.id}
        )

    @classmethod
    def _create_ticket_product_with_rules(cls):
        # A rule always needs an analytic account, although these tests only
        # look at the income account
        analytic_plan = cls.env["account.analytic.plan"].create({"name": "Event types"})
        concert_analytic_account = cls.env["account.analytic.account"].create(
            {
                "name": "Concerts",
                "plan_id": analytic_plan.id,
                "company_id": cls.company.id,
            }
        )
        theatre_analytic_account = cls.env["account.analytic.account"].create(
            {
                "name": "Theatre",
                "plan_id": analytic_plan.id,
                "company_id": cls.company.id,
            }
        )

        cls.ticket_product = cls.env["product.product"].create(
            {
                "name": "Standard ticket",
                "detailed_type": "event",
                "list_price": 50.0,
                "property_account_income_id": cls.product_income_account.id,
                "product_event_analytic_accounting_rule_ids": [
                    Command.create(
                        {
                            "event_tag_id": cls.concert_tag.id,
                            "analytic_account_id": concert_analytic_account.id,
                            "income_account_id": cls.concert_income_account.id,
                        }
                    ),
                    Command.create(
                        {
                            "event_tag_id": cls.theatre_tag.id,
                            "analytic_account_id": theatre_analytic_account.id,
                            "income_account_id": cls.theatre_income_account.id,
                        }
                    ),
                ],
            }
        )
        rules = cls.ticket_product.product_event_analytic_accounting_rule_ids
        cls.concert_rule = rules.filtered(
            lambda rule: rule.event_tag_id == cls.concert_tag
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _create_event(self, name, tags):
        """Create an event with the given tags and one ticket type for sale."""
        return self.env["event.event"].create(
            {
                "name": name,
                "date_begin": "2099-06-01 16:00:00",
                "date_end": "2099-06-01 22:00:00",
                "tag_ids": [Command.set([tag.id for tag in tags])],
                "event_ticket_ids": [
                    Command.create(
                        {"name": "Standard", "product_id": self.ticket_product.id}
                    )
                ],
            }
        )

    def _sell_one_ticket_to_each_event_and_invoice(self, events, fiscal_position=None):
        """Sell the tickets on one sales order and return the order's invoice."""
        order_lines = []
        for event in events:
            order_lines.append(
                Command.create(
                    {
                        "product_id": self.ticket_product.id,
                        "event_id": event.id,
                        "event_ticket_id": event.event_ticket_ids.id,
                        "product_uom_qty": 1,
                    }
                )
            )
        sale_order_vals = {
            "partner_id": self.partner_a.id,
            "company_id": self.company.id,
            "order_line": order_lines,
        }
        if fiscal_position:
            sale_order_vals["fiscal_position_id"] = fiscal_position.id

        sale_order = self.env["sale.order"].create(sale_order_vals)
        sale_order.action_confirm()
        return sale_order._create_invoices()

    def _get_invoice_line_of_event(self, invoice, event):
        return invoice.invoice_line_ids.filtered(
            lambda line: line.sale_line_ids.event_id == event
        )

    # ------------------------------------------------------------------
    # Tests
    # ------------------------------------------------------------------

    def test_ticket_line_gets_income_account_of_event_tag_rule(self):
        concert = self._create_event("Summer concert", tags=[self.concert_tag])

        invoice = self._sell_one_ticket_to_each_event_and_invoice([concert])

        self.assertEqual(
            invoice.invoice_line_ids.account_id, self.concert_income_account
        )

    def test_rule_without_income_account_keeps_product_income_account(self):
        self.concert_rule.income_account_id = False
        concert = self._create_event("Summer concert", tags=[self.concert_tag])

        invoice = self._sell_one_ticket_to_each_event_and_invoice([concert])

        self.assertEqual(
            invoice.invoice_line_ids.account_id, self.product_income_account
        )

    def test_tag_outside_rule_categories_does_not_count_as_rule_tag(self):
        # "Finnish" is not in a rule category, so "Concert" is the event's only
        # rule tag. If "Finnish" counted, the event would have two rule tags and
        # could not be saved.
        concert = self._create_event(
            "Summer concert in Finnish", tags=[self.concert_tag, self.finnish_tag]
        )

        invoice = self._sell_one_ticket_to_each_event_and_invoice([concert])

        self.assertEqual(
            invoice.invoice_line_ids.account_id, self.concert_income_account
        )

    def test_event_without_rule_tag_keeps_product_income_account(self):
        # Without a rule tag no rule can be picked. An event can have at most
        # one rule tag, which the base module checks when the tags are saved.
        meetup = self._create_event("Volunteer meetup", tags=[])

        invoice = self._sell_one_ticket_to_each_event_and_invoice([meetup])

        self.assertEqual(
            invoice.invoice_line_ids.account_id, self.product_income_account
        )

    def test_each_ticket_line_gets_income_account_of_its_own_event(self):
        concert = self._create_event("Summer concert", tags=[self.concert_tag])
        play = self._create_event("Hamlet", tags=[self.theatre_tag])

        invoice = self._sell_one_ticket_to_each_event_and_invoice([concert, play])

        concert_line = self._get_invoice_line_of_event(invoice, concert)
        play_line = self._get_invoice_line_of_event(invoice, play)
        self.assertEqual(concert_line.account_id, self.concert_income_account)
        self.assertEqual(play_line.account_id, self.theatre_income_account)

    def test_fiscal_position_maps_income_account_of_rule(self):
        export_income_account = self.copy_account(
            self.product_income_account, {"name": "Concert ticket income, export"}
        )
        export_fiscal_position = self.env["account.fiscal.position"].create(
            {
                "name": "Export",
                "company_id": self.company.id,
                "account_ids": [
                    Command.create(
                        {
                            "account_src_id": self.concert_income_account.id,
                            "account_dest_id": export_income_account.id,
                        }
                    )
                ],
            }
        )
        concert = self._create_event("Summer concert", tags=[self.concert_tag])

        invoice = self._sell_one_ticket_to_each_event_and_invoice(
            [concert], fiscal_position=export_fiscal_position
        )

        self.assertEqual(invoice.invoice_line_ids.account_id, export_income_account)
