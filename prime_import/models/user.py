# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import re
import logging
from odoo import api, fields, models
from psycopg2 import IntegrityError
from odoo.tools.translate import _
_logger = logging.getLogger(__name__)

class res_users(models.Model):
    _inherit = 'res.users'

    original_id = fields.Integer(string='Original ID')

class rgm_flat_user(models.Model):
    _name = 'prime.flat.user'
    _description = "Flat User"

    name = fields.Char(string='Name', required=True)
    login = fields.Char(string='Login', required=True)
    original_id = fields.Integer(string='Original ID')
    creation_date = fields.Datetime(string='Creation Date', index=True)
    last_login = fields.Datetime(string='Latest Login', index=True)
    partner_original_id = fields.Integer(string='Partner Original ID')
    oauth_provider_original_id = fields.Integer(string='OAuth Provider Original ID')
    oauth_uid_original_id = fields.Integer(string='OAuth User Original ID')
    oauth_access_token = fields.Char(string='OAuth Access Token')
    user_active = fields.Boolean(default=True)

    def action_create_users(self):
        count = 0
        users = self.env['prime.flat.user'].search([])
        _logger.info("LEN USERS::::::::::::::::::::::::::: - %s", len(users))
        for rec in users:
            user_obj = self.env['res.users'].search([('original_id', '=', rec.original_id)],limit=1)
            partner_id = False
            if not user_obj:
                partner_obj = self.env['res.partner'].search([('original_id', '=', rec.partner_original_id)],limit=1)
                if partner_obj:
                    partner_id = partner_obj.id
                    
                values = {
                    'login':rec.login,
                    'original_id':rec.original_id,
                    #'lang':rec.lang,
                    #'active':rec.user_active,
                    'partner_id':partner_id,
                }
                self.env['res.users'].create(values)
                count += 1
                _logger.info("COUNT::::::::::::::::::::::::::: - %s", count)
