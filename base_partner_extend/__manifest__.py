# -*- coding: utf-8 -*-
#############################################################################
#
#    Prime Consulting, SA
#
#############################################################################

{
    'name': 'Partner Extended',
    'version': '1.0.0',
    'author': 'Prime Consulting',
    'category': 'Base',
    'license' : 'LGPL-3', 
    'description': """
        This module extends the partner base module
    """,
    
    'website': 'http://www.prime.cv',
    'depends': ['base','base_vat'],
    'data': [
        'views/partner_view.xml',
        'views/res_users_view.xml',
        'views/company_view.xml',
    ],  
    'license': 'AGPL-3',
    'installable': True,
    'auto_install ': False,
    'application': False
}
