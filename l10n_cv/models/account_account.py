from odoo import models, fields


class AccountAccount(models.Model):
    _inherit = "account.account"

    l10n_cv_taxonomy_code = fields.Integer(string="Taxonomy code")
