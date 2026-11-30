# -*- coding: utf-8 -*-
###############################################################################
#
#    Prime Consulting, SA.
#
#
###############################################################################
{
    'name': "Account Parent",
    'sequence': 20,
    'summary': 'Adds parent to accounts',
    'description': """
        * Adds parent account in account
        * Adds new type 'view' in account type
    """,
    'author': 'Jerson Figueiredo, Prime Consulting',
    'website': 'http://www.prime.cv',
    'category': 'Accounting/Accounting',
    'version': '1.0',
    'depends': ['account'],
    'data': [
        'security/ir.model.access.csv',
        'views/account_view.xml',
        'views/res_config_settings_views.xml',
        'wizard/update_accounts_order.xml',
        'menu/menu.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'account_parent_primeerp/static/src/components/account_type_selection/account_type_selection.js',
        ],
    },
    
    'demo': [
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}