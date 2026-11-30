from odoo import _, api, models
from odoo.exceptions import UserError

import logging
_logger = logging.getLogger(__name__)


class ResPartner(models.Model):
    _inherit = "res.partner"

    ACCOUNT_CODE_SUFFIX_LENGTH = 6

    @api.model_create_multi
    def create(self, vals_list):
        partners = super().create(vals_list)

        for partner in partners:
            company = partner.company_id or self.env.company
            if self.env.company.partner_default_receivable_account_id and self.env.company.partner_default_payable_account_id:
                self._create_partner_accounts(partner, company)

        return partners

    def _create_partner_accounts(self, partner, company):
        Account = self.env["account.account"].sudo().with_company(company)

        if "parent_id" not in Account._fields:
            raise UserError(_(
                "The account hierarchy field 'parent_id' was not found on "
                "account.account. Install the account hierarchy module first."
            ))

        if not self.env.company.partner_default_receivable_account_id:
            raise UserError(_(
                "Receivable parent account was not found for company %s."
            ) % (company.display_name))

        if not self.env.company.partner_default_payable_account_id:
            raise UserError(_(
                "Payable parent account was not found for company %s."
            ) % (company.display_name))

        receivable_account = self._create_child_account(
            Account, self.env.company.partner_default_receivable_account_id, company,
            _("%s - Receivable") % partner.display_name,
            "asset_receivable",
        )
        payable_account = self._create_child_account(
            Account, self.env.company.partner_default_payable_account_id, company,
            _("%s - Payable") % partner.display_name,
            "liability_payable",
        )

        partner.sudo().with_company(company).write({
            "property_account_receivable_id": receivable_account.id,
            "property_account_payable_id": payable_account.id,
        })

        _logger.info(
            "Created partner accounts for %s (ID %s), company %s: "
            "receivable=%s, payable=%s",
            partner.display_name, partner.id, company.display_name,
            receivable_account.code, payable_account.code,
        )

    def _create_child_account(self, Account, parent, company, name, account_type):
        # Lock the parent row so concurrent partner creations cannot allocate
        # the same next account code under this parent.
        self.env.cr.execute(
            "SELECT id FROM account_account WHERE id = %s FOR UPDATE",
            [parent.id],
        )

        children = Account.search([
            ("parent_id", "=", parent.id),
            ("company_ids", "in", company.id),
            ("code", "=like", parent.code + "%"),
        ])

        prefix = parent.code
        suffixes = []
        for account in children:
            suffix = (account.code or "")[len(prefix):]
            if suffix.isdigit():
                suffixes.append(int(suffix))

        next_number = max(suffixes, default=0) + 1
        code = prefix + str(next_number).zfill(self.ACCOUNT_CODE_SUFFIX_LENGTH)

        duplicate = Account.search([
            ("code", "=", code),
            ("company_ids", "in", company.id),
        ], limit=1)
        if duplicate:
            raise UserError(_(
                "Account code %(code)s is already used by %(account)s "
                "in company %(company)s. Please review the account numbering."
            ) % {
                "code": code,
                "account": duplicate.display_name,
                "company": company.display_name,
            })

        return Account.create({
            "name": name,
            "code": code,
            "account_type": account_type,
            "reconcile": True,
            "company_ids": [(6, 0, [company.id])],
            "parent_id": parent.id,
        })
