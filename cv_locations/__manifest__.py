# -*- coding: utf-8 -*-
#############################################################################
#
#    Prime Consulting, SA
#
#############################################################################

{
    'name': 'CV Locations',
    'version': '1.0.0',
    'author': 'Prime Consulting',
    'category': 'Base',
    'license' : 'LGPL-3', 
    'description': """
        CV Locations
    """,
    
    'website': 'http://www.prime.cv',
    'depends': ['base','contacts'],
    'data': [
        'security/ir.model.access.csv',
        'views/location_view.xml',
        'views/ine_location_view.xml',
        'views/partner_view.xml',
        'views/company_view.xml',
        'menu/prime_menu.xml',
    ],  
    'installable': True,
    'auto_install': False,
    
}
