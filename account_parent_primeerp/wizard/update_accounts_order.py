# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.tools.translate import _
from odoo.exceptions import UserError, ValidationError
import time
import os
from odoo.fields import Datetime, Date
from datetime import datetime, date

import json
import requests
from xml.etree import ElementTree as ET

import logging

_logger = logging.getLogger(__name__)

from pytz import timezone, UTC

class update_accounts_order(models.TransientModel):
    _name = 'update.accounts.order'
    _description = 'Update Accounts Order'

    def get_account_childs(self,account_id,childs_ids=[]):
        accounts = self.env['account.account'].search([('parent_id','=',account_id),('company_ids','in',self.env.company.id)],order='code')
        
        if not accounts:
            return childs_ids
        else:
            for res in accounts:
                childs_ids.append(res.id)
                self.get_account_childs(res.id,childs_ids)
        return childs_ids

    def action_update_accounts_order(self):    
        for res in self:
        
            accounts = self.env['account.account'].search([('old_account','!=',True),('parent_id','=',False)],order='code',limit=1)
            ordering = 1
            for rec in accounts:
                print("ACCOUNT ID:::::::::::::::::::::::::::::::::::: ",rec.id)
                account_childs_ids,empty_childs=[],[]
                account_childs_ids = self.get_account_childs(rec.id,empty_childs)
                print("ACCOUNT CHILDS::::::::::::::::::::::::::::::::::::")
                print(account_childs_ids)
                rec.write({'sequence':ordering})
                ordering += 1
                
                if account_childs_ids:
                    for child in account_childs_ids:
                        account = self.env['account.account'].browse(child)
                        account.write({'sequence':ordering})
                        ordering += 1
                        
        return True

