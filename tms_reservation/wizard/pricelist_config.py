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

class TMSPricelistConfig(models.TransientModel):
    _name = 'tms.pricelist.config.wizard'
    _description = 'Pricelist Config Wizard'

    pricelist_date = fields.Datetime(string='Date Start')
    property_id = fields.Many2one('tms.property', 'Property', index=True)

    def action_config_pricelist(self):
        for rec in self:
            property_has_pricelist_config = self.env['product.pricelist'].sudo().search([('property_id', '=', rec.property_id.id), ('pricelist_config', '=', 1)],limit=1)
            if property_has_pricelist_config:
                pricelist = property_has_pricelist_config.id
            else:
                pricelist_vals = {
                    'name': 'PRICELIST_CONFIG_' + rec.property_id.name,
                    'property_id': rec.property_id.id,
                    'start_date': rec.pricelist_date,
                    'end_date': rec.pricelist_date + relativedelta(years=100),
                    'pricelist_config': 1,
                }
                new_pricelist = self.env['product.pricelist'].sudo().create(pricelist_vals)
                pricelist = new_pricelist.id
            product_categories = self.env['product.category'].sudo().search([('isroomtype', '=', True)])
            for category in product_categories:
                category_exists = self.env['product.pricelist.item'].sudo().search([('pricelist_id', '=', pricelist), ('categ_id', '=', category.id)])
                if not category_exists:
                    pricelist_item_vals = {
                        'pricelist_id': pricelist,
                        'categ_id': category.id,
                        'max_occupancy': 5,
                        'max_adults': 5,
                        'pricelist_config': 1,
                    }
                    self.env['product.pricelist.item'].sudo().create(pricelist_item_vals)