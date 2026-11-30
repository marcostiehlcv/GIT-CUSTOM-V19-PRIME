# -*- coding: utf-8 -*-

from odoo import api, fields, models, tools

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def float_to_integer(self,number):
        x = number % 1
        if x == 0:
            rec_number = int(number)
        else:
            rec_number = number
        return rec_number
