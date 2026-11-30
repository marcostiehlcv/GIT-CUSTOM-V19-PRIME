# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, models, fields, _

import logging

_logger = logging.getLogger(__name__)

class ProductCategory(models.Model):
    _inherit = 'product.category'

    code = fields.Char(string='Code',copy=False)

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    categ_code = fields.Char(related='categ_id.code',string='Category Code',store=True)
    dfe_location_id = fields.Many2one('cv.location', string='Location', index=True, ondelete="restrict")
    address = fields.Char(string='Address')
    address_mandatory = fields.Boolean(string='Address Mandatory', default=False, copy=False)
    dfe_reason_not_settlement_tax_id = fields.Many2one('efatura.domain',string='Reasons for Non-Settlement of Tax',domain=[('domain', '=', 'motivo_nao_liquidacao_imposto')], copy=True)
    dfe_reason_not_settlement_tax_mandatory = fields.Boolean(string='Reasons for Non-Settlement of Tax',compute='_get_no_tax_reason_desc',index=True)

    @api.depends('taxes_id')
    def _get_no_tax_reason_desc(self):
        #print("GET NO TAX REASON DESC::::::::::::::::::::::::::::::::::::")
        for rec in self:
            dfe_reason_not_settlement_tax_mandatory = False
            #print("#1:::::::::::::::::::::::::::::::::::::::")
            if rec.taxes_id:
                #print("#2:::::::::::::::::::::::::::::::::::::::")
                for res in rec.taxes_id:
                    #print("#3:::::::::::::::::::::::::::::::::::::::",len(rec.taxes_id))
                    #if res.dfe_code_type_tax_id.shortcut == 'NA' or res.tax_group_id.retention_tax:
                    if res.dfe_code_type_tax_id.shortcut == 'NA':
                        dfe_reason_not_settlement_tax_mandatory = True
            
            rec.dfe_reason_not_settlement_tax_mandatory = dfe_reason_not_settlement_tax_mandatory

    @api.onchange('categ_id')
    def _onchange_categ_id(self):
        for rec in self:
            if rec.categ_id:
                categ = self.env['product.category'].search([('id', '=', rec.categ_id.id)],limit=1)
                for res in categ:
                    if res.code == 'ARENT':
                        rec.address_mandatory = True
                    else:
                        rec.address_mandatory = False
