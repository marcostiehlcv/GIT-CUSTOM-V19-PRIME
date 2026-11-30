# -*- coding: utf-8 -*-
#############################################################################
#
#    Prime Consulting, SA
#
#############################################################################

from odoo import models, fields
from odoo.tools.translate import _

class res_company(models.Model):
    _inherit = "res.company"
    
    mobile = fields.Char(related='partner_id.mobile', store=True, readonly=False)
    fax = fields.Char(related='partner_id.fax', store=True, readonly=False)
    nif = fields.Char(related='partner_id.nif', store=True, readonly=False)
    share_capital = fields.Monetary(string='Share Capital',currency_field='currency_id')
