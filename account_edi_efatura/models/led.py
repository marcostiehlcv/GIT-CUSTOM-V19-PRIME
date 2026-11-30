# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
#import base64
import logging

from odoo import fields, models, api, _

_logger = logging.getLogger(__name__)

class EfaturaLed(models.Model):
    _name = 'efatura.led'
    _description = "LEDs"

    name = fields.Char(string='Name', required=True)
    code = fields.Char(string='Code', required=True)
    serie = fields.Char(string='Serie', required=True)
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company)
