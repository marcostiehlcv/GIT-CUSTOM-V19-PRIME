# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import datetime, date

from dateutil.relativedelta import relativedelta
import time

class ResCompany(models.Model):
    _inherit = 'res.company'

    payment_info = fields.Text(string="Bank Payment Info")

    def get_current_user(self):
        return self.env.user.name
