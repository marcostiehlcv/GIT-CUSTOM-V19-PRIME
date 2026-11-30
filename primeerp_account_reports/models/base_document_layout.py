# -*- coding: utf-8 -*-

from odoo import api, fields, models, tools

class BaseDocumentLayout(models.TransientModel):
    _inherit = 'base.document.layout'

    nif = fields.Char(related='company_id.nif', readonly=True)
    street = fields.Char(related='company_id.street', readonly=True)
    currency_id = fields.Many2one('res.currency',related='company_id.currency_id', readonly=True)
    share_capital = fields.Monetary(string='Share Capital',related='company_id.share_capital', readonly=True,currency_field='currency_id')

    def get_current_user(self):
        return self.env.user.name
