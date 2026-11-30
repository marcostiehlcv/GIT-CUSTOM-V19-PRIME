# -*- coding: utf-8 -*-

{
    'name': 'Prime ERP Account Reports',
    'version': '1.0.0',
    'category': 'Tools',
    "sequence": 1,
    'summary': 'Prime ERP Account Reports',
    'complexity': "easy",
    'description': """
Prime ERP Account Reports
    """,
    'author': 'Prime Consulting',
    'website': 'http://www.prime.cv',
    'depends': ['base','base_partner_extend','account','sale','report_xlsx'],
    'data': [
        'security/ir.model.access.csv',
        'report/report_prime_trial_balance.xml',
        'report/report_prime_income_statement.xml',
        'report/report_prime_balance_sheet.xml',
        'report/report_prime_account_statement.xml',
        'report/report_prime_journal_statement.xml',
        'report/report_menu.xml',
        'views/res_company_view.xml',
        'views/account_move_view.xml',
        'views/report_footer.xml',
        'views/report_header.xml',
        'views/report_sale_order.xml',
        'views/report_invoice.xml',
        'views/report_payment_receipt.xml',
        'wizard/trial_balance_report.xml',
        'wizard/income_statement_report.xml',
        'wizard/balance_sheet_report.xml',
        'wizard/accounts_statement.xml',
        'wizard/journals_statements.xml',
        'menu/menu.xml',
    ],
    'demo': [
    ],
    'js': [],
    'images': [
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}


# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
