# -*- coding: utf-8 -*-
###############################################################################
#
#
###############################################################################

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

import logging

_logger = logging.getLogger(__name__)

class TMSAmenity(models.Model):
    _name = "tms.amenity"
    _description = "Amenity"

    name = fields.Char(string='Name', required=True)
    amenity_type = fields.Selection([('room', 'Room'),
                              ('property', 'Property')], 'Type', default='room', translate=False)
    code = fields.Char(string='Code')
    image = fields.Binary('Image')
    image_url = fields.Char('Image URL')

