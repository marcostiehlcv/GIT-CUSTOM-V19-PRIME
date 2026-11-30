# -*- coding: utf-8 -*-

from odoo import api, fields, models, tools

class AccountMove(models.Model):
    _inherit = 'account.move'

    euros_currency_id = fields.Many2one('res.currency', store=True,
        string='Euros Currency',
        default=1)
    amount_total_euros = fields.Monetary(string='Total Euros', compute='_compute_amount_euros', currency_field='euros_currency_id')

    def float_to_integer(self,number):
        rec_number = int(number)
        return rec_number

    @api.depends('amount_total')
    def _compute_amount_euros(self):
        for rec in self:
            if rec.amount_total and rec.amount_total > 0:
                rec.amount_total_euros = round(rec.amount_total / 110.265, 2)
            else:
                rec.amount_total_euros = 0

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    journal_code = fields.Char(string='Journal Code',related='journal_id.code',store=True,index=True)
    second_level_category_id = fields.Many2one('product.category', string='Product Class', compute='_compute_second_level_category', store=True)

    @api.depends('product_id')
    def _compute_second_level_category(self):
        for record in self:
            second_level_category = False
            if record.product_id.categ_id:
                # Traverse up to find the root category
                category = record.product_id.categ_id
                while category.parent_id:
                    if not category.parent_id.parent_id:  # If the parent has no parent, this is the root
                        second_level_category = category
                        break
                    category = category.parent_id
            record.second_level_category_id = second_level_category