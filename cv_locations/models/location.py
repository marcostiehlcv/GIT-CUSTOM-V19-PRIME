# -*- coding: utf-8 -*-
##############################################################################
#
#    Odoo, Open Source Management Solution
#    Copyright (C) 2016 Prime Consulting SA, Cape Verde (<http://prime.cv>).
#
##############################################################################

from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _

import logging
_logger = logging.getLogger(__name__)

class cv_location(models.Model):
    _name = "cv.location"
    _description = "CV Locations"
    _parent_store = True
    
    name = fields.Char(string='Name', required=True, translate=True, help='The full name of the location.')
    code = fields.Char(string='Code', required=True)
    level = fields.Integer(string='Level', required=True)
    country_code = fields.Char(string='Country Code', required=True)
    island_code = fields.Char(string='Island Code')
    county_code = fields.Char(string='County Code')
    parish_code = fields.Char(string='Parish Code')
    zone_code = fields.Char(string='Zone Code')
    place_code = fields.Char(string='Place Code')
    parent_id = fields.Many2one('cv.location', string='Parent ID', index=True, ondelete="restrict")
    parent_path = fields.Char(index=True)
    child_ids = fields.One2many('cv.location','parent_id', 'Child Locations')
    parent = fields.Char(string='Parent',index=True)
    selectable = fields.Boolean(string='Selectable', default=False, index=True)
    municipality_name = fields.Char(string="Municipality Name", compute="_compute_municipality_name", store="True")

    @api.depends('level','parent_id')
    def _compute_municipality_name(self):
        for rec in self:
            if rec.level == 6:
                rec.municipality_name = rec.parent_id.parent_id.parent_id.name

    '''def name_get(self):
        result = []
        for rec in self:
            if rec.level == 6:
                name = ' - '.join(filter(bool, [rec.parent_id.parent_id.parent_id.name, rec.name]))
            else:
                name = rec.name
            result.append((rec.id, name))
        return result'''

    def update_parent_id(self):
        count = 0
        location = self.env['cv.location'].search([('parent_id', '=', False)])
        _logger.info("LEN LOCATION::::::::::::::::::::::::::: - %s", len(location))
        for rec in location:
            parent_location = self.env['cv.location'].search([('name', '=', rec.parent)],limit=1)
            for res in parent_location:
                rec.write({'parent_id':res.id})
            self.env.cr.commit()
            count += 1
            _logger.info("COUNT::::::::::::::::::::::::::: - %s", count)
