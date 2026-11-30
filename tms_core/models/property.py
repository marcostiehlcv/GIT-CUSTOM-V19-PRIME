# -*- coding: utf-8 -*-
###############################################################################
#
###############################################################################
import math
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from datetime import datetime
import uuid

class TMSProperty(models.Model):
    _name = 'tms.property'
    _description = "Properties"
    _inherits = {'res.partner': 'partner_id'}
    _inherit = 'mail.thread'

    partner_id = fields.Many2one('res.partner', required=True, ondelete='restrict', auto_join=True,
        string='Related Partner', help='Partner-related data of the property')
    ebusiness_id = fields.Many2one('tms.ebusiness', required=True, ondelete='restrict', string='Related Ebusiness')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
    active = fields.Boolean('Is Active?', default=True)
    type_id = fields.Many2one('tms.entity.type', related="ebusiness_id.type_id", string='Ebusiness Type', store=True,index=True)
    property_type_id = fields.Many2one('tms.entity.type', 'Property type',index=True)
    country_id = fields.Many2one('cv.location', related="ebusiness_id.country_id", string='Country', store=True,index=True)
    island_id = fields.Many2one('cv.location', related="ebusiness_id.island_id", string='Island', store=True,index=True)
    county_id = fields.Many2one('cv.location', related="ebusiness_id.county_id", string='County', store=True,index=True)
    parish_id = fields.Many2one('cv.location', related="ebusiness_id.parish_id", string='Parish', store=True,index=True)
    zone_id = fields.Many2one('cv.location', related="ebusiness_id.zone_id", string='Zone', store=True,index=True)
    place_id = fields.Many2one('cv.location', related="ebusiness_id.place_id", string='Place', store=True,index=True)
    #Extra tab
    number_stars = fields.Integer('Number of stars')
    number_beds = fields.Integer('Number of beds')
    number_rooms = fields.Integer('Number of rooms')
    extra_bed = fields.Boolean('Provide extra bed?', default=False)
    #Description tab
    description = fields.Text(string='Description', translate=True)
    #Geo-referencing tab
    latitude = fields.Float('Latitude')
    longitude = fields.Float('Longitude')
    altitude = fields.Float('Altitude')
    google_map_url = fields.Char('Google Map URL', size=2000)
    #Amenities
    amenities_ids = fields.Many2many('tms.amenity', string='Amenities')
    #Policies
    policies = fields.Text(string='Policies PT', translate=False)
    policies_en = fields.Text(string='Policies EN')
    room_line = fields.One2many('tms.room', 'property_id', string="Rooms")
    pricelist_line = fields.One2many('product.pricelist', 'property_id', string="Pricelists")
    sequence_code = fields.Char('Sequence Code')
    api_key = fields.Char(string='API Key',index=True)

    def action_generate_api_key(self):
        for rec in self:
            rec.api_key = uuid.uuid4().hex

