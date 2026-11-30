# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, _

import logging

_logger = logging.getLogger(__name__)

class AccountTaxGroup(models.Model):
    _inherit = 'account.tax.group'

    retention_tax = fields.Boolean(string='Retention Tax')
    iva_tax = fields.Boolean(string='IVA Tax')

class AccountTax(models.Model):
    _inherit = 'account.tax'

    dfe_code_type_tax_id = fields.Many2one('efatura.domain',string='Code Type Tax',domain=[('domain', '=', 'codigo_tipo_imposto_dfe')], copy=False)
    retention_tax = fields.Boolean(string='Is a Retention Tax',related='tax_group_id.retention_tax')
