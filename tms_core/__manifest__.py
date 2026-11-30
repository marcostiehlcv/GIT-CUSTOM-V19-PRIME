# -*- coding: utf-8 -*-

{
    'name': 'TMS CORE',
    'version': '19.0.0.1',
    'license' : 'LGPL-3', 
    'category': 'Tourism',
    "sequence": 3,
    'summary': 'Manage ebusinesses,properties, rooms, pricelists',
    'complexity': "easy",
    'description': """
        This module provide feature of ebusinesses,properties, rooms and pricelists

    """,
    'author': 'Prime Consulting, SA',
    'website': 'http://www.prime.cv',
    'depends': ['base','product','website','account','cv_locations'],
    'data': [
        'data/tms_data.xml',
        'data/ir_cron_data.xml',
        'security/tms_security.xml',
        'security/ir.model.access.csv',
        'views/amenity_view.xml',
        'views/ebusiness_view.xml',
        'views/property_view.xml',
        'views/product_view.xml',
        'views/room_view.xml',
        'views/res_users_view.xml',
        'wizard/create_company.xml',
        'menu/tms_manager_menu.xml',
        'menu/tms_property_menu.xml',
    ],
    'demo': [
    ],
    'images': [
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}

