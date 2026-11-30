# -*- coding: utf-8 -*-
#from datetime import datetime
#from dateutil.relativedelta import relativedelta

from odoo import fields, models, _
#from odoo.exceptions import UserError

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    software_name = fields.Char(string='Sofware Name', related='company_id.software_name', readonly=False)
    software_code = fields.Char(string='Sofware Code', related='company_id.software_code', readonly=False)
    software_version = fields.Char(string='Sofware Version', related='company_id.software_version', readonly=False)
    dfe_transmitter_id = fields.Many2one('res.partner',related='company_id.dfe_transmitter_id',string='Transmitter', readonly=False,index=True)
    dfe_base_req_url = fields.Char(string='Base Req URL', related='company_id.dfe_base_req_url', readonly=False)
    dfe_client_id = fields.Char(string='Client ID', related='company_id.dfe_client_id', readonly=False)
    dfe_client_secret = fields.Char(string='Client Secret', related='company_id.dfe_client_secret', readonly=False)
    dfe_transmitter_key = fields.Char(string='Transmitter Key', related='company_id.dfe_transmitter_key', readonly=False)
    dfe_repository_pe = fields.Many2one('efatura.domain',related='company_id.dfe_repository_pe',string='Repository PE', readonly=False,index=True)
    dfe_dfa_link = fields.Char(string='DFA Link', related='company_id.dfe_dfa_link', readonly=False)
    dfe_dfa_footer_text = fields.Char(string='DFA Footer Text', related='company_id.dfe_dfa_footer_text', readonly=False)
    dfe_nif_search_url = fields.Char(string='NIF SEARCH URL', related='company_id.dfe_nif_search_url', readonly=False)

