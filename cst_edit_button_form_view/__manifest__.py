# -*- coding: utf-8 -*-

{
    "name": "Edit Button In Form View",
    "summary": "Improves form usability with a custom Edit button and native Save/Discard behavior.",
    "description": """
        This module enhances Odoo form usability while keeping full compatibility with Odoo’s standard behavior.

        Key Features:

        1. Adds a clean, user-friendly custom "Edit" button in the form header.  
        2. Automatically shows Odoo’s default Save and Discard buttons once Edit is clicked — no custom behavior added, it uses 
        Odoo’s native logic.  
        3. Save and Discard work exactly as Odoo intended, applying only to modified fields.  
        4. The module DOES NOT bypass Odoo’s field-level edit restrictions.  
        5. Existing records open in read-only mode to avoid accidental edits and improve user experience.
        
        This is a functional enhancement for improving clarity, safety, and ease of use in form views without altering Odoo’s 
        standard permissions or workflow rules.
    """,
    "author": "CodeSphere Tech",
    "website": "https://www.codespheretech.in/",
    "category": "Extra Tools",
    "version": "19.0.1.0.0",
    'sequence': 0,
    "currency": "USD",
    "price": "0.00",
    "depends": ['base', 'web', ],
    "data": [],
    'assets': {
        'web.assets_backend': [
            'cst_edit_button_form_view/static/src/**/*',
        ],
    },
    'images': ['static/description/Banner.png'],
    "license": "LGPL-3",
    "installable": True,
    "application": False,
    "auto_install": False,
}
