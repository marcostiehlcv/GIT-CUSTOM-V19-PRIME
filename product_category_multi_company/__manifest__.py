{
    "name": "Product Category Multi Company",
    "summary": "Product categories as company dependent",
    'version': '1.0.0',
    'author': 'Prime Consulting',
    "category": "Product",
    "website": "https://github.com/OCA/multi-company",
    "license": "AGPL-3",
    "application": False,
    "installable": True,
    "depends": [
        "product",
    ],
    "data": [
        "views/product_category.xml",
        "views/product_template_view.xml",
        "security/ir_rule.xml",
    ],
}
