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

class res_partner(models.Model):
    _inherit = "res.partner"
    
    location_id = fields.Many2one('cv.ine.location', string='Location', index=True, ondelete="restrict")

    @api.onchange('location_id')
    def _onchange_location_id(self):
        for rec in self:
            if rec.location_id:
                location_country = self.env['res.country'].search([('code', '=', rec.location_id.country_code)],limit=1)
                for res in location_country:
                    rec.country_id = res.id

    def write(self, vals):
        if 'location_id' in vals:
            loc = self.env['cv.ine.location'].browse(vals['location_id'])
            location_country = self.env['res.country'].search([('code', '=', loc.country_code)],limit=1)
            for rec in location_country:
                vals['country_id'] = rec.id
        res = super(res_partner, self).write(vals)
        return res
