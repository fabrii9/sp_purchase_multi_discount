# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    "name": "Purchase Multi Discount",
    "version": "18.0.1.0.0",
    "category": "Purchase",
    "summary": "Multiple sequential discounts on purchase order lines and vendor bills",
    "description": """
        This module adds two extra percentage discounts on purchase order lines and
        vendor bill lines. The three discounts (standard discount plus discount2 and
        discount3) are applied sequentially to compute the net unit price, subtotal,
        taxes and total.
    """,
    "depends": [
        "purchase",
        "account",
        "mail",
        # stock_account define _get_gross_unit_price; este módulo lo
        # sobreescribe para la diferencia de precio de facturas de compra.
        "purchase_stock",
    ],
    "data": [
        "views/purchase_order_views.xml",
        "views/account_move_views.xml",
        "reports/purchase_order_report.xml",
        "reports/account_move_report.xml",
    ],
    "installable": True,
    "application": False,
    "license": "LGPL-3",
}
