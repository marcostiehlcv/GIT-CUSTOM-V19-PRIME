# -*- coding: utf-8 -*-
#from datetime import datetime
#from dateutil.relativedelta import relativedelta

from odoo import fields, models, _

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    partner_default_receivable_account_id = fields.Many2one(
        comodel_name='account.account',
        related='company_id.partner_default_receivable_account_id',
        string='Partner Default Receivable Account',
        readonly=False,
    )

    partner_default_payable_account_id = fields.Many2one(
        comodel_name='account.account',
        related='company_id.partner_default_payable_account_id',
        string='Partner Default Payable Account',
        readonly=False,
    )

    can_delete_view_account = fields.Boolean(string='Can delete view accounts',related='company_id.can_delete_view_account',readonly=False)
    