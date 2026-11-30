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

class res_company(models.Model):
    _inherit = "res.company"
    
    location_id = fields.Many2one('cv.ine.location',related='partner_id.location_id', store=True, readonly=False)
