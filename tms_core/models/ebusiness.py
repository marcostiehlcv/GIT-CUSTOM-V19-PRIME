# -*- coding: utf-8 -*-
###############################################################################
#
###############################################################################
import math
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from datetime import datetime
import base64
from odoo.tools import file_open
_DEFAULT_IMAGE_CACHE = None

class TMSEntityType(models.Model):
    _name = 'tms.entity.type'
    _description = "Entity type"

    name = fields.Char(string='Name', required=True, translate=True)
    parent_id = fields.Many2one('tms.entity.type', string='Parent', index=True)
    sequence = fields.Integer(string='Order')
    code = fields.Char(string='Code', size=16)
    parent_code = fields.Char(string='Parent Code',related="parent_id.code",store=True,index=True)

    def name_get(self):
        result = []
        for rec in self:
            name = rec.name
            result.append((rec.id, name))
        return result

class TMSEbusiness(models.Model):
    _name = 'tms.ebusiness'
    _description = "Ebusiness"
    _inherit = 'mail.thread'

    @api.model
    def _default_image(self):
        global _DEFAULT_IMAGE_CACHE
        if _DEFAULT_IMAGE_CACHE is None:
            with file_open('tms_core/static/src/img/default_image.png', 'rb') as f:
                _DEFAULT_IMAGE_CACHE = base64.b64encode(f.read())
        return _DEFAULT_IMAGE_CACHE

    name = fields.Char('Name', required=True)
    active = fields.Boolean('Is Active?', default=True)
    type_id = fields.Many2one('tms.entity.type', 'Ebusiness type',index=True,domain=[('parent_id', '=', False)])
    country_id = fields.Many2one('cv.location', 'Country', index=True)
    island_id = fields.Many2one('cv.location', 'Island', index=True)
    county_id = fields.Many2one('cv.location', 'County', index=True)
    parish_id = fields.Many2one('cv.location', 'Parish', index=True)
    zone_id = fields.Many2one('cv.location', 'Zone', index=True)
    place_id = fields.Many2one('cv.location', 'Place', index=True)
    state = fields.Selection([('draft', 'New'),
                              ('conceived', 'Conceived'),
                              ('approved', 'Approved'),
                              ('mounted', 'Mounted'),
                              ('inserted', 'Inserted'),('online', 'Online'),('cancel', 'Cancelled')], 'State', default='draft', index=True)
    photo = fields.Binary(String="Photo",default=_default_image)
    has_related_entity = fields.Boolean("Has related Entity",compute='_get_related_entity')
    #Services tab
    has_site = fields.Boolean('Has site', default=False)
    site = fields.Char(string='Site')
    domain_registered = fields.Boolean('Has a registered domain?', default=False)
    domain = fields.Char(string='Domain')
    date_online = fields.Date(string='Date Online')
    contract_line = fields.One2many('tms.ebusiness.contract', 'ebusiness_id', string='Contracts', copy=False)
    contacts_line = fields.One2many('tms.ebusiness.contact', 'ebusiness_id', 'Contacts', copy=False)

    def _get_related_entity(self):
        for rec in self:
            has_related_entity = False
            if rec:  
                related_entity = self.env['tms.property'].search([('ebusiness_id', '=', rec.id)])
                if len(related_entity) > 0:
                    has_related_entity = True
                rec.update({'has_related_entity':has_related_entity})

    def action_create_company_property(self):
        print("ACTION CREATE COMPANY:::::::::::::::::::::::")
        for rec in self:
            ctx = dict(
                default_ebusiness_id=rec.id
            )
            return {
            'name': _('Create Company and Property'),
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'tms.create.company.property.wizard',
            'view_id': False,
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': ctx,
            }

        return True


class TMSEbusinessContract(models.Model):
    _name = 'tms.ebusiness.contract'
    _description = "Ebusiness Contract"

    name = fields.Char(string='Name of the contract', required=True)
    ebusiness_id = fields.Many2one('tms.ebusiness', string='Ebusiness', index=True)
    start_date = fields.Date(string='Start Date')
    end_date = fields.Date(string='End Date')
    contract_date = fields.Date(string='Contract Date')
    contract_number = fields.Char(string='Contract Number')
    adherence = fields.Selection( [('1','1 Year Minimum'),('2','2 Years Minimum'),('3','3 Years Minimum')],'Adherence',)
    percentage = fields.Integer(string='Percentage')

class TMSEbusinessContact(models.Model):
    _name = 'tms.ebusiness.contact'
    _rec_name = 'ebusiness_id'
    _order = "ebusiness_id"
		

    name = fields.Char(string='Name')
    ebusiness_id = fields.Many2one('tms.ebusiness', 'Ebusiness')
    default_contact = fields.Boolean(string='Default contact', default=False)
    send_email = fields.Boolean(string='Send email', default=False)
    nif = fields.Integer(string='NIF')
    id_number = fields.Char(string='ID Number')
    email = fields.Char(string='Email')
    phone = fields.Char(string='Phone')
    mobile = fields.Char(string='Mobile')
    address = fields.Char(string='Address')
