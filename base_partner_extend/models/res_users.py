# -*- coding: utf-8 -*-
#############################################################################
#
#    Prime Consulting, SA
#
#############################################################################

from odoo import models, fields
from odoo.tools.translate import _


class res_users(models.Model):
    _inherit = "res.users"
    
    user_alias = fields.Char('User Alias', index=True, help='User Alias used in reports, etc.')

