# Part of Odoo. See LICENSE file for full copyright and licensing details.
from odoo import models
from odoo.addons.account.models.chart_template import template


class AccountChartTemplate(models.AbstractModel):
    _inherit = 'account.chart.template'

    @template('cv')
    def _get_cv_template_data(self):
        return {
            'property_account_receivable_id': 'chart_2111101',
            'property_account_payable_id': 'chart_2211101',
            'property_account_income_categ_id': 'chart_71101',
            'property_account_expense_categ_id': 'chart_611101',
        }



    @template('cv', 'res.company')
    def _get_cv_res_company(self):
        return {
            self.env.company.id: {
                'account_fiscal_country_id': 'base.cv',

                'bank_account_code_prefix': '12',
                'cash_account_code_prefix': '11',
                'transfer_account_code_prefix': '153',

                # Diários bancários
                'account_journal_suspense_account_id': 'chart_120101',
                'account_journal_payment_debit_account_id': 'chart_120102',
                'account_journal_payment_credit_account_id': 'chart_120103',

                # Transferências internas
                'transfer_account_id': 'chart_120104',

                # Diferenças de caixa
                'default_cash_difference_income_account_id': 'chart_788801',
                'default_cash_difference_expense_account_id': 'chart_688801',

                # Restantes configurações
                'account_default_pos_receivable_account_id': 'chart_2111102',
                'income_currency_exchange_account_id': 'chart_786301',
                'expense_currency_exchange_account_id': 'chart_692801',
                'account_journal_early_pay_discount_loss_account_id': 'chart_682001',
                'account_journal_early_pay_discount_gain_account_id': 'chart_782001',

                'account_sale_tax_id': 'iva_cv_sale_normal',
                'account_purchase_tax_id': 'iva_cv_purchase_normal',
            },
        }

    @template('cv', 'account.journal')
    def _get_cv_account_journal(self):
        return {
            'bank': {
                'default_account_id': 'chart_120001',
            },
        }
        

    def _create_outstanding_accounts(self, company, bank_prefix, code_digits):
        chart_template = self.with_company(company)

        accounts = {
            'account_journal_payment_debit_account_id':
                chart_template.ref('chart_120102'),

            'account_journal_payment_credit_account_id':
                chart_template.ref('chart_120103'),
        }

        self.env['ir.model.data']._update_xmlids([
            {
                'xml_id': self.company_xmlid(xmlid, company),
                'record': account,
                'noupdate': True,
            }
            for xmlid, account in accounts.items()
        ])
        