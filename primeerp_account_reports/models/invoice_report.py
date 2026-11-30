# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models
from odoo.tools import SQL


class AccountInvoiceReport(models.Model):
    _inherit = "account.invoice.report"

    second_level_category_id = fields.Many2one(
        "product.category",
        string="Product Class",
    )

    def _select(self):
        return SQL(
            "%s, line.second_level_category_id AS second_level_category_id",
            super()._select(),
        )