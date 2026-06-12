# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPurchaseMultiDiscount(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({
            "name": "Multi Discount Vendor",
        })
        cls.tax = cls.env["account.tax"].create({
            "name": "21% Purchase",
            "type_tax_use": "purchase",
            "amount_type": "percent",
            "amount": 21.0,
        })
        cls.product = cls.env["product.product"].create({
            "name": "Multi Discount Product",
            "type": "service",
            "purchase_ok": True,
            "supplier_taxes_id": [(6, 0, [cls.tax.id])],
        })
        # Force global tax rounding so expected totals match the documented example.
        cls.env.company.tax_calculation_rounding_method = "round_globally"

        cls.purchase_order = cls.env["purchase.order"].create({
            "partner_id": cls.partner.id,
            "order_line": [
                (0, 0, {
                    "product_id": cls.product.id,
                    "product_qty": 2.0,
                    "price_unit": 100.0,
                    "discount": 10.0,
                    "discount2": 5.0,
                    "discount3": 2.0,
                    "taxes_id": [(6, 0, [cls.tax.id])],
                    "date_planned": fields.Datetime.now(),
                }),
            ],
        })

    def test_01_multi_discount_price_unit(self):
        """The three discounts must be applied sequentially."""
        line = self.purchase_order.order_line
        self.assertAlmostEqual(line._get_multi_discounted_price_unit(), 83.79, places=2)

    def test_02_purchase_order_line_amounts(self):
        """Subtotal, tax and total must use the sequentially discounted price."""
        line = self.purchase_order.order_line
        self.assertAlmostEqual(line.price_subtotal, 167.58, places=2)
        self.assertAlmostEqual(line.price_tax, 35.19, places=2)
        self.assertAlmostEqual(line.price_total, 202.77, places=2)

    def test_03_no_discount(self):
        """When all discounts are zero, amounts must match the gross price."""
        line = self.purchase_order.order_line
        line.write({"discount": 0.0, "discount2": 0.0, "discount3": 0.0})
        self.assertAlmostEqual(line.price_subtotal, 200.0, places=2)

    def test_04_discount_change_recomputes_amounts(self):
        """Changing an extra discount must recompute the line totals."""
        line = self.purchase_order.order_line
        old_subtotal = line.price_subtotal
        line.discount2 = 8.0
        self.assertNotAlmostEqual(line.price_subtotal, old_subtotal, places=2)

    def test_05_vendor_bill_inherits_discounts(self):
        """A vendor bill created from a PO must keep the three discounts."""
        self.purchase_order.button_confirm()
        self.purchase_order.order_line.qty_received = 2.0
        action = self.purchase_order.action_create_invoice()
        invoice = self.env["account.move"].browse(action["res_id"])
        inv_line = invoice.invoice_line_ids
        self.assertEqual(len(inv_line), 1)
        self.assertEqual(inv_line.discount, 10.0)
        self.assertEqual(inv_line.discount2, 5.0)
        self.assertEqual(inv_line.discount3, 2.0)

    def test_06_vendor_bill_discount_change_recomputes_amounts(self):
        """Changing a discount on a vendor bill line must recompute totals."""
        self.purchase_order.button_confirm()
        self.purchase_order.order_line.qty_received = 2.0
        action = self.purchase_order.action_create_invoice()
        invoice = self.env["account.move"].browse(action["res_id"])
        inv_line = invoice.invoice_line_ids
        old_subtotal = inv_line.price_subtotal
        inv_line.discount3 = 8.0
        self.assertNotAlmostEqual(inv_line.price_subtotal, old_subtotal, places=2)

    def test_07_chatter_purchase_order_line(self):
        """Changing a discount on a PO line must log a message on the PO."""
        message_count = len(self.purchase_order.message_ids)
        self.purchase_order.order_line.discount2 = 7.0
        self.assertGreater(len(self.purchase_order.message_ids), message_count)

    def test_08_chatter_account_move_line(self):
        """Changing a discount on a vendor bill line must log a message on the move."""
        self.purchase_order.button_confirm()
        self.purchase_order.order_line.qty_received = 2.0
        action = self.purchase_order.action_create_invoice()
        invoice = self.env["account.move"].browse(action["res_id"])
        inv_line = invoice.invoice_line_ids
        message_count = len(invoice.message_ids)
        inv_line.discount3 = 9.0
        self.assertGreater(len(invoice.message_ids), message_count)
