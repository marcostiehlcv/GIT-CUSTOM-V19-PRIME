# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import time
import datetime
from dateutil.relativedelta import relativedelta
import math

from odoo.tools.float_utils import float_round as round
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT
from odoo.exceptions import UserError, ValidationError
from odoo import api, fields, models, _
from odoo.tools.misc import formatLang

from datetime import date
import logging
_logger = logging.getLogger(__name__)

class TMSCreateCompanyPropertyWizard(models.TransientModel):
    _name = 'tms.create.company.property.wizard'
    _description = 'Create Company for Property Wizard'

    ebusiness_id = fields.Many2one('tms.ebusiness', string='Ebusiness')
    partner_id = fields.Many2one('res.partner', string='Related Partner')
    company_mode = fields.Selection([('create', 'Create Company'),('select', 'Select Company')], 'Create Company?')
    company_id = fields.Many2one('res.company', string='Company')
    company_name = fields.Char(string='Company Name')
    company_vat = fields.Char(string='Company VAT')
    company_location_id = fields.Many2one('cv.location', string='Company Location',domain=[('selectable', '=', True)],index=True)
    property_type_id = fields.Many2one('tms.entity.type', 'Entity type',domain=[('parent_code', '=', 'ALO')],index=True)
    company_nif = fields.Char(string='Company NIF')

    @api.onchange('company_vat')
    def _onchange_company_vat(self):
        _logger.info("ONCHANGE VAT:::::::::::::::::::::::::::")
        for rec in self:
            if rec.company_vat:
                print("ANTES LOWER::::::::::::::::::::::::::")
                vat_country, vat_number = rec.company_vat[:2].lower(), rec.company_vat[2:].replace(' ', '')
                print("DEPOIS LOWER::::::::::::::::::::::::::")
                rec.company_nif = vat_number

    def action_create(self):
        for rec in self:
            if rec.company_mode == 'create':
                company_name=rec.company_name
                company_vat=rec.company_vat
                company_nif=rec.company_nif
                company_location_id=rec.company_location_id.id
                ebusiness=rec.ebusiness_id
                res_company_obj = self.env['res.company']
                property_obj = self.env['tms.property']
                sequence_obj = self.env['ir.sequence']
                values_company = {'name':company_name,'vat':company_vat,'location_id':company_location_id,'nif':company_nif}
                print("VALUES COMPANY:::::::::::::::::::::::::: ")
                print(values_company)
                new_company = res_company_obj.create(values_company)
                #new_entity = property_obj.create({'name':ebusiness.name,'property_type_id':rec.property_type_id.id,'ebusiness_id':ebusiness.id,'image_1920':ebusiness.photo,'vat':company_vat,'nif':company_nif,'company_id':new_company.id,'partner_id':new_company.partner_id.id})
                values_entity = {'name':ebusiness.name,'property_type_id':rec.property_type_id.id,'ebusiness_id':ebusiness.id,'image_1920':ebusiness.photo,'vat':company_vat,'nif':company_nif,'company_id':new_company.id}
                print("VALUES ENTITY:::::::::::::::::::::::::: ")
                print(values_entity)
                new_entity = property_obj.create(values_entity)
                values_sequence = {'name':'Booking','code':'tms.booking','company_id':new_company.id,'prefix':'R/','padding':6}
                print("VALUES SEQUENCE:::::::::::::::::::::::::: ")
                print(values_sequence)
                new_booking_sequence = sequence_obj.sudo().create(values_sequence)
                new_company.partner_id.sudo().write({'company_id':new_company.id})
                new_entity.partner_id.sudo().write({'company_id':new_company.id})
            else:
                property_obj = self.env['tms.property']
                ebusiness=rec.ebusiness_id
                related_partner_id=False
                if rec.partner_id:
                    related_partner_id=rec.partner_id.id
                    new_entity = property_obj.create({'name':rec.partner_id.name,'property_type_id':rec.property_type_id.id,'ebusiness_id':ebusiness.id,'image_1920':ebusiness.photo,'vat':rec.company_id.vat,'nif':rec.company_id.nif,'company_id':rec.company_id.id,'partner_id':related_partner_id})
                else:
                    #new_entity = property_obj.create({'name':ebusiness.name,'property_type_id':rec.property_type_id.id,'ebusiness_id':ebusiness.id,'image_1920':ebusiness.photo,'vat':rec.company_id.vat,'nif':rec.company_id.nif,'company_id':rec.company_id.id,'partner_id':rec.company_id.partner_id.id})
                    new_entity = property_obj.create({'name':ebusiness.name,'property_type_id':rec.property_type_id.id,'ebusiness_id':ebusiness.id,'image_1920':ebusiness.photo,'vat':rec.company_id.vat,'nif':rec.company_id.nif,'company_id':rec.company_id.id})
                    new_entity.partner_id.sudo().write({'company_id':rec.company_id.id})
            
