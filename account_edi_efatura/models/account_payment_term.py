# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, _

import logging

_logger = logging.getLogger(__name__)

class AccountPaymentTerm(models.Model):
    _inherit = 'account.payment.term'

    code = fields.Char(string='Code')

