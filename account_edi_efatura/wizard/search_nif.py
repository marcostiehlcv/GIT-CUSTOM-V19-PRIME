# -*- coding: utf-8 -*-
from odoo import models, fields
from odoo.tools.translate import _
from odoo.exceptions import ValidationError

import json
import requests

import logging

_logger = logging.getLogger(__name__)

DEFAULT_EFATURA_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

from pytz import timezone, UTC

class SearchNIF(models.TransientModel):
    _name = 'efatura.nif.search'
    _description = 'Efatura NIF Search'

    nif = fields.Char(string='NIF', index=True)
    name = fields.Char(string='Name', index=True)
    search_nif_line = fields.One2many('efatura.nif.search.line', 'nif_search_id', 'NIF Search Results')
    
    def action_search_nif(self):
        res = {}

        current_company = self.env.company

        _logger.info("CURRENT COMPANY::::::::::::::::::::::::::: - %s", current_company.id)

        dfe_client_id = current_company.dfe_client_id
        dfe_client_secret = current_company.dfe_client_secret
        dfe_transmitter_key = current_company.dfe_transmitter_key
        dfe_nif_search_url = current_company.dfe_nif_search_url        
        dfe_repository_pe_code = current_company.dfe_repository_pe.shortcut if current_company.dfe_repository_pe else False
        
        _logger.info("DFE NIF SEARCH URL::::::::::::::::::::::::::: - %s", dfe_nif_search_url)

        missing_fields = []
        if not dfe_client_id: missing_fields.append('Client ID')
        if not dfe_client_secret: missing_fields.append('Client Secret')
        if not dfe_transmitter_key: missing_fields.append('Transmitter Key')
        if not dfe_nif_search_url: missing_fields.append('NIF Search URL')
        if not dfe_repository_pe_code: missing_fields.append('Repository Code')

        if missing_fields:
            raise ValidationError(
                _("The company '%s' is not configured correctly for the NIF search. "
                  "The following fields are missing: %s") % (current_company.name, ', '.join(missing_fields))
            )
        
        for rec in self:
            search_nif_id=rec.id
            vals_list = []
            for ln in rec.search_nif_line:
                ln.unlink()

            if rec.nif and rec.name:
                dfe_base_req_url = dfe_nif_search_url + '?Name=' + rec.name + '&TaxId=' + rec.nif
            elif rec.nif and not rec.name:
                dfe_base_req_url = dfe_nif_search_url + '?TaxId=' + rec.nif
            elif not rec.nif and rec.name:
                dfe_base_req_url = dfe_nif_search_url + '?Name=' + rec.name

            _logger.info("BASE URL::::::::::::::::::::::::::: - %s", dfe_base_req_url)

            headers={'accept': 'application/json','cv-ef-repository-code': dfe_repository_pe_code,'cv-ef-signature-type': 'internally-detached','cv-ef-mw-core-transmitter-key': dfe_transmitter_key,'cv-ef-iam-client-id':dfe_client_id,'cv-ef-iam-client-secret':dfe_client_secret}

            _logger.info("HEADERS::::::::::::::::::::::::::: - %s", headers)

            response = requests.get(dfe_base_req_url, verify=False,headers=headers)
            _logger.info("STATUS CODE::::::::::::::::::::::::::: - %s", response.status_code)
            _logger.info("RESPONSE TEXT::::::::::::::::::::::::::: - %s", response.text)

            content = json.loads(response.text)
            succeeded = content.get('succeeded')
            
            if succeeded:
                payload = content.get('payload')
                try:
                    if len(payload)>0:
                        for item in payload:
                            type_code = item.get('TypeCode')
                            type_description = item.get('TypeDescription')
                            tax_id = item.get('TaxId')
                            nif_name = item.get('Name')
                
                            vals = (0, 0, {
                                'nif_search_id': search_nif_id,
                                'type_code': type_code,
                                'type_description': type_description,
                                'tax_id':tax_id,
                                'name':nif_name,
                            })
                            vals_list.append(vals)
                    else:
                        if "messages" in response.text:
                            messages = content.get('messages')
                            if len(messages)>0:
                                for item in messages:
                                    message_description = item.get('description')
                                    if 'erro 401' in message_description:
                                        raise ValidationError(_('The server returned error 401. Please, try again!'))
                except Exception:
                    raise ValidationError(_('An error ocurred calling the service to validate NIF name!'))
            if vals_list:
                rec.write({'search_nif_line':vals_list})
        return {
                'view_type': 'form',
                'view_mode': 'form',
                'res_model': 'efatura.nif.search',
                'type': 'ir.actions.act_window',
                'view_id' : False,
                'res_id' : search_nif_id,
                'context': {'search_nif_line':vals_list},
                'target': 'new',
        }
        
class SearchNIFLine(models.TransientModel):
    _name = 'efatura.nif.search.line'
    _description = "Efatura NIF Search Lines"

    nif_search_id = fields.Many2one('efatura.nif.search', string='NIF Search',index=True)
    type_code = fields.Char(string='Type Code', index=True)
    type_description = fields.Char(string='Type Description', index=True)
    tax_id = fields.Char(string='NIF', index=True)
    name = fields.Char(string='Name', index=True)
        
