# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import base64
import logging

import xlrd
import ssl
import xmlrpc.client

from odoo import api, fields, models
from odoo import tools, _
from odoo.exceptions import ValidationError, AccessError

_logger = logging.getLogger(__name__)

class res_partner(models.Model):
    _inherit = 'res.partner'

    original_id = fields.Integer(string='Original ID')

class rgm_flat_partner(models.Model):
    _name = 'prime.flat.partner'
    _description = "Flat Partner"

    name = fields.Char(string='Name', required=True)
    original_id = fields.Integer(string='Original ID')
    creation_date = fields.Datetime(string='Creation Date', index=True)
    ref = fields.Char(string='Reference', index=True)
    lang = fields.Char(string='Lang', index=True)
    vat = fields.Char(string='VAT', index=True)
    nif = fields.Char(string='NIF', index=True)
    website = fields.Char('Website Link')
    comment = fields.Html(string='Notes')
    employee = fields.Boolean(help="Check this box if this contact is an Employee.")
    function = fields.Char(string='Job Position')
    type = fields.Selection(
        [('contact', 'Contact'),
         ('invoice', 'Invoice Address'),
         ('delivery', 'Delivery Address'),
         ('other', 'Other Address'),
        ], string='Address Type',
        default='contact')
    # address fields
    street = fields.Char('Street')
    street2 = fields.Char('Street 2')
    zip = fields.Char('Zip')
    city = fields.Char()
    country_id = fields.Integer(string='Country ID')
    country_code = fields.Char(string="Country Code")
    email = fields.Char('Email')
    phone = fields.Char('Phone')
    mobile = fields.Char('Mobile')
    is_company = fields.Boolean(string='Is a Company', default=False)
    color = fields.Integer(string='Color Index', default=0)
    company_name = fields.Char('Company Name')
    partner_active = fields.Boolean(default=True)
    location_id = fields.Integer(string='Location ID')
    location_code = fields.Char(string="Location Code")
    company_parent_id = fields.Integer(string='Parent Original ID')

    def action_create_partner(self):
        count = 0
        partners = self.env['prime.flat.partner'].search([])
        _logger.info("LEN PARTNERS::::::::::::::::::::::::::: - %s", len(partners))
        for rec in partners:
            partner_obj = self.env['res.partner'].search([('original_id', '=', rec.original_id)],limit=1)
            country_id,location_id = False,False
            if not partner_obj:
                country_obj = self.env['res.country'].search([('code', '=', rec.country_code)],limit=1)
                if country_obj:
                    country_id = country_obj.id
                location_obj = self.env['cv.location'].search([('code', '=', rec.location_code)],limit=1)
                if location_obj:
                    if location_obj.level == 6:
                        location_ine_obj = self.env['cv.ine.location'].search([('place_code', '=', location_obj.place_code)],limit=1)
                        if location_ine_obj:
                            location_id = location_ine_obj.id
                    
                values = {
                    'name':rec.name,
                    'original_id':rec.original_id,
                    'ref':rec.ref,
                    'lang':rec.lang,
                    'vat':rec.vat,
                    #'nif':rec.nif,
                    'website':rec.website,
                    'employee':rec.employee,
                    'function':rec.function,
                    'type':rec.type,
                    'street':rec.street,
                    'street2':rec.street2,
                    'zip':rec.zip,
                    'city':rec.city,
                    'email':rec.email,
                    'phone':rec.phone,
                    #'mobile':rec.mobile,
                    'is_company':rec.is_company,
                    'company_name':rec.company_name,
                    'active':rec.partner_active,
                    #'country_id':country_id,
                    'location_id':location_id,
                }
                self.env['res.partner'].create(values)
                count += 1
                _logger.info("COUNT::::::::::::::::::::::::::: - %s", count)

    def action_update_partners(self):
        url = 'https://www.prime.cv'
        db = 'prime14_prod'
        username = 'teste'
        password = 'teste'
    
        common = xmlrpc.client.ServerProxy('{}/xmlrpc/2/common'.format(url),verbose=False, use_datetime=True,context=ssl._create_unverified_context())
        common.version()
        
        uid = common.authenticate(db, username, password, {})
        
        print("UID:::::::::::::::::::::::::::: ",uid)

        models = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(url),verbose=False, use_datetime=True,context=ssl._create_unverified_context())
        partners = models.execute_kw(db, uid, password,'res.partner', 'search',[[]])
        print("LEN PARTNERS:::::::::::::::::::::::::::: ",len(partners))
            
        partners_recs = models.execute_kw(db, uid, password,'res.partner', 'read',[partners])

        print("AFTER READ:::::::::::::::::::::::::::: ")
        
        count = 0
        for res in partners_recs:            

            partner = self.env['res.partner'].search([('original_id', '=', res['id'])],limit=1)
                
            if partner:
            
                #print("WILL CREATE::::::::::::::::::::::::::::::::::: ")
                self.env["res.partner"].sudo().write({
                    'image_1920': res['image_1920'],
                })
                count += 1
                print("COUNT UPDATED:::::::::::::::::::::::::: ",count)
