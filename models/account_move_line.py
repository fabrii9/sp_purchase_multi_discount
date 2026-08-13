# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.tools import float_is_zero


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    discount2 = fields.Float(
        string="Disc.2 (%)",
        digits="Discount",
        default=0.0,
    )
    discount3 = fields.Float(
        string="Disc.3 (%)",
        digits="Discount",
        default=0.0,
    )

    # -------------------------------------------------------------------------
    # Helpers
    # -------------------------------------------------------------------------

    def _get_multi_discounted_price_unit(self):
        """Return the unit price after applying the three sequential discounts."""
        self.ensure_one()
        price = self.price_unit or 0.0
        price *= 1 - ((self.discount or 0.0) / 100.0)
        price *= 1 - ((self.discount2 or 0.0) / 100.0)
        price *= 1 - ((self.discount3 or 0.0) / 100.0)
        return price

    # -------------------------------------------------------------------------
    # Valuation (price difference on vendor bills)
    # -------------------------------------------------------------------------

    def _get_gross_unit_price(self):
        """Apply the three sequential discounts in the price-difference machinery.

        The standard method (``stock_account``) only applies the native
        ``discount`` when no tax is price-included, ignoring ``discount2`` and
        ``discount3``. On vendor bill validation that made Odoo compute a
        false (huge) price difference against the receipt value, creating
        wrong stock valuation layers and overwriting the product cost.
        """
        self.ensure_one()
        if float_is_zero(self.quantity, precision_rounding=self.product_uom_id.rounding):
            return self.price_unit
        if self.discount != 100:
            if not any(t.price_include for t in self.tax_ids) and (
                self.discount or self.discount2 or self.discount3
            ):
                price_unit = self._get_multi_discounted_price_unit()
            else:
                price_unit = self.price_subtotal / self.quantity
        else:
            price_unit = 0
        return -price_unit if self.move_id.move_type == "in_refund" else price_unit

    # -------------------------------------------------------------------------
    # Compute overrides
    # -------------------------------------------------------------------------

    @api.depends("quantity", "discount", "discount2", "discount3", "price_unit", "tax_ids", "currency_id")
    def _compute_totals(self):
        return super()._compute_totals()

    # -------------------------------------------------------------------------
    # Chatter tracking
    # -------------------------------------------------------------------------

    def write(self, vals):
        tracked_fields = {"discount", "discount2", "discount3"}
        if not (tracked_fields & set(vals.keys())):
            return super().write(vals)

        precision = self.env["decimal.precision"].precision_get("Discount")
        old_values = {}
        for line in self.filtered(lambda l: l.display_type == "product"):
            old_values[line.id] = {
                "move_id": line.move_id.id,
                "product_name": line.product_id.display_name or line.name,
                "discount": line.discount,
                "discount2": line.discount2,
                "discount3": line.discount3,
            }

        res = super().write(vals)

        for line in self:
            old = old_values.get(line.id, {})
            if not old or not old.get("move_id"):
                continue

            changes = []
            for field in ("discount", "discount2", "discount3"):
                old_value = old.get(field, 0.0)
                new_value = line[field]
                if not float_is_zero(new_value - old_value, precision_digits=precision):
                    label = self._fields[field].string
                    changes.append(_(
                        "%(label)s: %(old_value)s → %(new_value)s",
                        label=label,
                        old_value=old_value,
                        new_value=new_value,
                    ))

            if changes:
                body = _(
                    "Discount updated on line %(product)s:\n%(changes)s",
                    product=line.product_id.display_name or line.name,
                    changes="\n".join(changes),
                )
                self.env["account.move"].browse(old["move_id"]).message_post(body=body)

        return res


class AccountMove(models.Model):
    _inherit = "account.move"

    def _prepare_product_base_line_for_taxes_computation(self, product_line):
        """Feed the tax engine with the net unit price after all discounts.

        The stored ``price_unit`` and ``discount`` fields are kept unchanged so
        reports and the UI still display the gross price and the three discount
        percentages. Only applied on invoices/vendor bills to avoid altering
        journal entries.
        """
        base_line = super()._prepare_product_base_line_for_taxes_computation(product_line)
        if self.is_invoice(include_receipts=True):
            base_line["price_unit"] = product_line._get_multi_discounted_price_unit()
            base_line["discount"] = 0.0
        return base_line
