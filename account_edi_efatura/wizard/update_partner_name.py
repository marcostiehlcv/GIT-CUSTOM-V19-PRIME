# -*- coding: utf-8 -*-
from odoo import models
from odoo.tools.translate import _
from odoo.exceptions import ValidationError

import json
import requests

import logging

_logger = logging.getLogger(__name__)

DEFAULT_EFATURA_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

class EfaturaUpdatePartnerName(models.TransientModel):
    _name = 'efatura.update.parter.name'
    _description = 'Update Partners Names'

    def update_partners_names(self):
        current_company = self.env.company

        _logger.info("CURRENT COMPANY::::::::::::::::::::::::::: - %s", current_company.id)

        dfe_client_id = current_company.dfe_client_id
        dfe_client_secret = current_company.dfe_client_secret
        dfe_transmitter_key = current_company.dfe_transmitter_key
        dfe_nif_search_url = current_company.dfe_nif_search_url
        
        dfe_repository_pe_code = current_company.dfe_repository_pe.shortcut if current_company.dfe_repository_pe else False
    
        for res in self:
            #partners_list = [5270]
            partners = self.env['res.partner'].search([])
            for rec in partners:
                if rec.nif and rec.nif!='0' and rec.country_id and not rec.parent_id:
                    #print("PARTNER ID::::::::::::::::::::::: ",rec.id)
                    if rec.country_id.code == 'CV':
                        dfe_base_req_url = dfe_nif_search_url + '?TaxId=' + rec.nif
                        _logger.info("REQUEST URL::::::::::::::::::::::::::: - %s", dfe_base_req_url)
                        response = requests.get(dfe_base_req_url, verify=False, headers={'accept': 'application/json','cv-ef-repository-code': dfe_repository_pe_code,'cv-ef-signature-type': 'internally-detached','cv-ef-mw-core-transmitter-key': dfe_transmitter_key,'cv-ef-iam-client-id':dfe_client_id,'cv-ef-iam-client-secret':dfe_client_secret})
                        _logger.info("STATUS CODE::::::::::::::::::::::::::: - %s", response.status_code)
                        _logger.info("RESPONSE TEXT::::::::::::::::::::::::::: - %s", response.text)

                        content = json.loads(response.text)
                        succeeded = content.get('succeeded')
                        
                        if succeeded:
                            #print("SUCCESS::::::::::::::::::::::::::::")
                            payload = content.get('payload')
                            #print("PAYLOAD:::::::::::::::::::::::::::: ",payload)
                            _logger.info("PAYLOAD::::::::::::::::::::::::::: - %s", payload)
                            try:
                                if len(payload)>0:
                                    payload_dict = payload[0]
                                    tin_name = payload_dict.get('Name')
                                    old_name = rec.name
                                    #print(tin_name)
                                    tin_name = tin_name.replace('Ã‰','É')
                                    tin_name = tin_name.replace('Ã‡','Ç')
                                    tin_name = tin_name.replace('ÃŠ','Ê')
                                    tin_name = tin_name.replace('Ãš','Ú')
                                    tin_name = tin_name.replace('Ã”','Ô')
                                    tin_name = tin_name.replace('Ã‚','Â')
                                    tin_name = tin_name.replace('Ãƒ','Ã')
                                    tin_name = tin_name.replace('Ã“','Ó')
                                    tin_name = tin_name.replace('Âª','ª')
                                    _logger.info("TIN NAME::::::::::::::::::::::::::: - %s", tin_name)
                                    rec.write({'name':tin_name,'name_old':old_name})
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
                    
        return True

