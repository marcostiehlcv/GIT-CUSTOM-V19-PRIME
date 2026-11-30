# -*- coding: utf-8 -*-
{
    'name': "Prime Import",

    'summary': """Prime Import""",

    'description': """
        Import Prime data
    """,
    'license' : 'LGPL-3', 

    'author': "Prime Consulting",
    'website': "http://www.prime.cv",
    'category': 'Services/Prime',
    'version': '1.0.0',
    'sequence': 10,

    "depends": ['base','cv_locations'],

    'data': [
        'security/ir.model.access.csv',
        'views/partner_view.xml',
        'views/user_view.xml',
        'views/ine_location_view.xml',
        'views/location_view.xml',
        'menu/menu.xml'
    ],
    'application': True,
}