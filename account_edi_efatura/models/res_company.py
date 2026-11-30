# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
#from odoo.exceptions import UserError
#from datetime import datetime, date

#from dateutil.relativedelta import relativedelta
#import time

class ResCompany(models.Model):
    _inherit = 'res.company'

    @api.model
    def _get_default_repository_pe(self):
        dfe_repository_pe = self.env['efatura.domain'].search([('domain', '=', 'repositorio_pe'),('shortcut', '=', '3')], limit=1)

        if dfe_repository_pe:
            return dfe_repository_pe
        return self.env['efatura.domain']
    software_name = fields.Char(string="Sofware Name")
    software_code = fields.Char(string="Sofware Code")
    software_version = fields.Char(string="Sofware Version")    
    dfe_transmitter_id = fields.Many2one('res.partner',string='Transmitter',index=True)
    dfe_base_req_url = fields.Char(string='Base Req URL')
    dfe_client_id = fields.Char(string='Client ID')
    dfe_client_secret = fields.Char(string='Client Secret')
    dfe_transmitter_key = fields.Char(string='Transmitter Key')
    dfe_repository_pe = fields.Many2one('efatura.domain',string='Repository PE',domain=[('domain', '=', 'repositorio_pe')], copy=False,default=_get_default_repository_pe)
    dfe_dfa_link = fields.Char(string='DFA Link')
    dfe_dfa_footer_text = fields.Char(string='DFA Footer Text')
    dfe_nif_search_url = fields.Char(string='NIF SEARCH URL')
