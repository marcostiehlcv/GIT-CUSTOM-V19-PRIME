# -*- coding: utf-8 -*-

{
    'name': 'TMS Reservation',
    'version': '19.0.0.1',
    'license' : 'LGPL-3', 
    'category': 'Tourism',
    "sequence": 3,
    'summary': 'Manage reservations',
    'complexity': "easy",
    'description': """
        This module provide feature of room reservations

    """,
    'author': 'Prime Consulting, SA',
    'website': 'http://www.prime.cv',
    'depends': ['account','sale','tms_core','web_timeline'],
    'data': [
        'security/tms_security.xml',
        'security/ir.model.access.csv',
        'views/config_view.xml',
        'views/booking_sequence.xml',
        'views/product_view.xml',
        'views/booking_view.xml',
        'views/folio_view.xml',
        'views/account_move_view.xml',
        'views/stop_sales_view.xml',
        'views/survey_templates.xml',
        'wizard/checkin.xml',
        'wizard/cancel.xml',
        'wizard/no_show.xml',
        'wizard/invoice.xml',
        'wizard/checkout.xml',
        'wizard/create_room_from_product.xml',
        'wizard/reservation_planning_config.xml',
        'wizard/pricelist_config.xml',
        'wizard/calculate_occupancy_rate.xml',
        'wizard/booking_api.xml',
        'menu/tms_manager_menu.xml',
        'menu/tms_property_menu.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'tms_reservation/static/src/css/main.css',
        ],
    },    
    'demo': [
    ],
    'images': [
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}


# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
