# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

class ResCompany(models.Model):
    _inherit = 'res.company'

    partner_default_receivable_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Partner Default Receivable Parent Account',
        tracking=True,
        ondelete='restrict',
    )

    partner_default_payable_account_id = fields.Many2one(
        comodel_name='account.account',
        string='Partner Default Payable Parent Account',
        tracking=True,
        ondelete='restrict',
    )
    
    can_delete_view_account = fields.Boolean(string='Can delete view accounts',default=False)
    