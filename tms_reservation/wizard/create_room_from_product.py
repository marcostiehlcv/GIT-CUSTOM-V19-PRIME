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
import uuid

from datetime import date

class TMSCreateRoomFromProductWizard(models.TransientModel):
    _name = 'tms.create.room.from.product.wizard'
    _description = 'Create Room From Product Wizard'

    @api.model
    def default_get(self, fields):
        res = super(TMSCreateRoomFromProductWizard, self).default_get(fields)
        if self.env.uid:
            property_id = self.env['res.users'].browse([self.env.uid])[0].property_id
            if property_id:
                res.update({'property_id': property_id.id})
        return res

    property_id = fields.Many2one(
        "tms.property", "Property"
    )
    products_ids = fields.Many2many('product.product', 'property_product_room_wizard_rel')

    def action_create(self):
        print("LET'S CREATE ROOMS::::::::::::")
        for rec in self:
            room_obj = self.env['tms.room']
            for prd in rec.products_ids:
                print("PRODUCT::::::::::::: ",prd.id)
                room = room_obj.sudo().search([('product_id', '=', prd.id)])
                if len(room) == 0:
                    room_vals = {
                        'property_id':rec.property_id.id,
                        'room_type_id':prd.categ_id.id,
                        'product_id':prd.id,
                        'capacity':1,
                    }
                    self.env['tms.room'].sudo().create(room_vals)