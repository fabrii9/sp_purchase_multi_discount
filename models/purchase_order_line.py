# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.tools import float_is_zero


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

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
    # Compute overrides
    # -------------------------------------------------------------------------

    @api.depends("product_qty", "price_unit", "taxes_id", "discount", "discount2", "discount3")
    def _compute_amount(self):
        return super()._compute_amount()

    @api.depends("discount", "discount2", "discount3", "price_unit")
    def _compute_price_unit_discounted(self):
        for line in self:
            line.price_unit_discounted = line._get_multi_discounted_price_unit()

    def _prepare_base_line_for_taxes_computation(self):
        """Feed the tax engine with the net unit price after all discounts.

        The stored ``price_unit`` and ``discount`` fields are kept unchanged so
        reports and the UI still display the gross price and the three discount
        percentages.
        """
        base_line = super()._prepare_base_line_for_taxes_computation()
        base_line["price_unit"] = self._get_multi_discounted_price_unit()
        base_line["discount"] = 0.0
        return base_line

    def _get_gross_price_unit(self):
        """Apply the three sequential discounts before the standard gross price logic."""
        self.ensure_one()
        price_unit = self._get_multi_discounted_price_unit()
        if self.taxes_id:
            qty = self.product_qty or 1
            price_unit = self.taxes_id.compute_all(
                price_unit,
                currency=self.order_id.currency_id,
                quantity=qty,
                rounding_method="round_globally",
            )["total_void"]
            price_unit = price_unit / qty
        if self.product_uom.id != self.product_id.uom_id.id:
            price_unit *= self.product_uom.factor / self.product_id.uom_id.factor
        return price_unit

    # -------------------------------------------------------------------------
    # Invoice propagation
    # -------------------------------------------------------------------------

    def _prepare_account_move_line(self, move=False):
        res = super()._prepare_account_move_line(move=move)
        res.update({
            "discount2": self.discount2,
            "discount3": self.discount3,
        })
        return res

    # -------------------------------------------------------------------------
    # Chatter tracking
    # -------------------------------------------------------------------------

    def write(self, vals):
        tracked_fields = {"discount", "discount2", "discount3"}
        if not (tracked_fields & set(vals.keys())):
            return super().write(vals)

        precision = self.env["decimal.precision"].precision_get("Discount")
        old_values = {}
        for line in self:
            old_values[line.id] = {
                "order_id": line.order_id.id,
                "product_name": line.product_id.display_name or line.name,
                "discount": line.discount,
                "discount2": line.discount2,
                "discount3": line.discount3,
            }

        res = super().write(vals)

        for line in self:
            old = old_values.get(line.id, {})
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

            if changes and old.get("order_id"):
                body = _(
                    "Discount updated on line %(product)s:\n%(changes)s",
                    product=line.product_id.display_name or line.name,
                    changes="\n".join(changes),
                )
                self.env["purchase.order"].browse(old["order_id"]).message_post(body=body)

        return res
