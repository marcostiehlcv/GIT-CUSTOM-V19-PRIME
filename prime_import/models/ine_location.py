# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _

import logging
_logger = logging.getLogger(__name__)

class cv_location(models.Model):
    _inherit = 'cv.location'

    original_id = fields.Integer(string='Original ID')

class flat_cv_location(models.Model):
    _name = "flat.cv.location"
    _description = "Flat CV Locations"
    
    name = fields.Char(string='Name')
    creation_date = fields.Datetime(string='Creation Date', index=True)
    original_id = fields.Integer(string='Original ID')
    code = fields.Char(string='Code', required=True)
    level = fields.Integer(string='Level', required=True)
    country_code = fields.Char(string='Country Code', required=True)
    island_code = fields.Char(string='Island Code')
    county_code = fields.Char(string='County Code')
    parish_code = fields.Char(string='Parish Code')
    zone_code = fields.Char(string='Zone Code')
    place_code = fields.Char(string='Place Code')
    original_parent_id = fields.Integer(string='Parent ID', index=True)
    parent = fields.Char(string='Parent',index=True)
    selectable = fields.Boolean(string='Selectable', default=False, index=True)

    def action_create_location(self):
        count = 0
        locations = self.env['flat.cv.location'].search([])
        _logger.info("LEN LOCATIONS::::::::::::::::::::::::::: - %s", len(locations))
        for rec in locations:
            location_obj = self.env['cv.location'].search([('original_id', '=', rec.original_id)],limit=1)
            country_id,location_id = False,False
            if not location_obj:
                values = {
                    'name':rec.name,
                    'original_id':rec.original_id,
                    'code':rec.code,
                    'level':rec.level,
                    'country_code':rec.country_code,
                    'island_code':rec.island_code,
                    'county_code':rec.county_code,
                    'parish_code':rec.parish_code,
                    'zone_code':rec.zone_code,
                    'place_code':rec.place_code,
                    'parent':rec.parent,
                    'selectable':rec.selectable
                }
                self.env['cv.location'].create(values)
                count += 1
                _logger.info("COUNT::::::::::::::::::::::::::: - %s", count)

class cv_ine_location(models.Model):
    _inherit = 'cv.ine.location'

    original_id = fields.Integer(string='Original ID')

class flat_cv_ine_location(models.Model):
    _name = "flat.cv.ine.location"
    _description = "INE Locations"
    _order = 'sequence,source_id'
    #_parent_store = True
    
    name = fields.Char(string='Name')
    original_id = fields.Integer(string='Original ID')
    source_id = fields.Char(string='Source ID',index=True)
    code_ine = fields.Char(string='Code INE',index=True)
    level = fields.Integer(string='Level')
    country_code = fields.Char(string='Country Code',index=True)
    island_code = fields.Char(string='Island Code',index=True)
    county_code = fields.Char(string='County Code',index=True)
    parish_code = fields.Char(string='Parish Code',index=True)
    zone_code = fields.Char(string='Zone Code',index=True)
    place_code = fields.Char(string='Place Code',index=True)
    citizenship = fields.Char(string='Citizenship')
    oficial_name = fields.Char(string='Oficial Name')
    normalized_name = fields.Char(string='Normalized Name',index=True)
    type = fields.Selection([('P', 'Country'), ('I', 'Island'), ('CON', 'County'), ('C', 'External County'), ('F', 'Parish'), ('Z', 'Zone'), ('L', 'Place'), ('R', 'Other')],'Type',index=True)
    original_parent_id = fields.Integer(string='Parent ID', index=True)
    rp_id = fields.Char(string='Property Records ID',index=True)
    sequence = fields.Integer(string='Sequence', index=True)

