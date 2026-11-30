# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Cabo Verde - Accounting',
    'website': 'https://www.prime.cv',
    'icon': '/account/static/description/l10n.png',
    'countries': ['cv'],
    'version': '1.0',
    'author': 'Odoo',
    'category': 'Accounting/Localizations/Account Charts',
    'description': 'Cabo Verde - Accounting',
    'depends': [
        'base',
        'account',
        'base_vat',
        'account_parent_primeerp',
    ],
    'data': [
        'data/account_tax_report.xml',
    ],
    'demo': [
        'demo/demo_company.xml',
    ],
    'license': 'LGPL-3',
}
