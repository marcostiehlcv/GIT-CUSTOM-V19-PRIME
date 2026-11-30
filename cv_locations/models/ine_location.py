# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _

import logging
_logger = logging.getLogger(__name__)

class cv_ine_location(models.Model):
    _name = "cv.ine.location"
    _description = "INE Locations"
    _order = 'sequence,source_id'
    #_parent_store = True
    
    name = fields.Char(string='Name', required=True, translate=True, help='The full name of the location.')
    source_id = fields.Char(string='Source ID',index=True)
    code_ine = fields.Char(string='Code INE',index=True)
    level = fields.Integer(string='Level', required=True)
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
    parent_id = fields.Many2one('cv.ine.location', string='Parent ID', index=True, ondelete="restrict")
    #parent_path = fields.Char(index=True)
    child_ids = fields.One2many('cv.ine.location','parent_id', 'Child Locations')
    rp_id = fields.Char(string='Property Records ID',index=True)
    sequence = fields.Integer(string='Sequence', index=True)
    efatura_code = fields.Char(string='Efatura Code',index=True)
    municipality_name = fields.Char(string="Municipality Name", compute="_compute_municipality_name", store="True")

    @api.depends('level','parent_id')
    def _compute_municipality_name(self):
        for rec in self:
            if rec.level == 6:
                rec.municipality_name = rec.parent_id.parent_id.parent_id.name

    def name_get(self):
        result = []
        for rec in self:
            if rec.level == 6:
                name = ' - '.join(filter(bool, [rec.parent_id.parent_id.parent_id.name, rec.name]))
            else:
                name = rec.name
            result.append((rec.id, name))
        return result

    def update_parent_id(self):
        count = 0
        location = self.env['cv.ine.location'].search([('parent_id', '=', False),('level', 'in', [2, 3, 4, 5, 6])], order='level')
        _logger.info("LEN LOCATION::::::::::::::::::::::::::: - %s", len(location))
        for rec in location:
            parent_location = False
            if rec.level == 2 and rec.country_code:
                parent_location = self.env['cv.ine.location'].search([('source_id', '=', rec.country_code)], limit=1)
            elif rec.level == 3 and rec.island_code:
                parent_location = self.env['cv.ine.location'].search([('source_id', '=', rec.island_code)], limit=1)
            elif rec.level == 4 and rec.county_code:
                parent_location = self.env['cv.ine.location'].search([('source_id', '=', rec.county_code)], limit=1)
            elif rec.level == 5 and rec.parish_code:
                parent_location = self.env['cv.ine.location'].search([('source_id', '=', rec.parish_code)], limit=1)
            elif rec.level == 6 and rec.zone_code:
                parent_location = self.env['cv.ine.location'].search([('source_id', '=', rec.zone_code)], limit=1)

            if parent_location:
                rec.sudo().with_context(bypass_parent_update=True).write({'parent_id': parent_location.id})
                count += 1
            _logger.info("ID::::::::::::::::::::::::::: - %s", rec.id)
            self.env.cr.commit()
            _logger.info("COUNT::::::::::::::::::::::::::: - %s", count)

    def get_location_childs(self,location_id,childs_ids=[]):
        self.env.cr.execute("""select id from cv_ine_location where parent_id=%s order by source_id"""%(location_id))
        result = self.env.cr.fetchall()
        if not result:
            return childs_ids
        else:
            for res in result:
                childs_ids.append(res[0])
                self.get_location_childs(res[0],childs_ids)
        return childs_ids

    def action_update_locations_order(self):    
        for res in self:
        
            locations = self.env['cv.ine.location'].search([('source_id','=','238')],order='source_id',limit=1)

            for rec in locations:
                print("LOCATION ID:::::::::::::::::::::::::::::::::::: ",rec.id)
                location_childs_ids,empty_childs=[],[]
                location_childs_ids = self.get_location_childs(rec.id,empty_childs)
                print("LOCATION CHILDS::::::::::::::::::::::::::::::::::::")
                print(location_childs_ids)
                rec.write({'sequence':ordering})
                ordering += 1
                
                if location_childs_ids:
                    for child in location_childs_ids:
                        location = self.env['cv.ine.location'].browse(child)
                        location.write({'sequence':ordering})
                        ordering += 1

            other_locations = self.env['cv.ine.location'].search([('source_id','!=','238'),('level','=',1)],order='source_id')
            for rec in other_locations:
                ordering += 1
                rec.write({'sequence':ordering})
                
                        
        return True

    def action_update_locations_efatura_code(self):    
        for res in self:
        
            locations = self.env['cv.ine.location'].search([('level','=',6)],order='source_id')
            count = 0
            for rec in locations:

                correspondent_location = self.env['cv.location'].search([('level','=',6),('municipality_name','=',rec.municipality_name),('name','=',rec.name)],limit=1)
                if correspondent_location:
                    rec.write({'efatura_code':correspondent_location.code})
                    count += 1
                    _logger.info("COUNT::::::::::::::::::::::::::: - %s", count)
                      
        return True
