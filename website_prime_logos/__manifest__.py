{
    'name': 'Prime · Carrossel de Logos',
    'version': '19.0.1.2.0',
    'category': 'Website/Website',
    'summary': 'Bloco reutilizável de logos em movimento contínuo',
    'author': 'Prime Consulting',
    'depends': ['website'],
    'data': ['views/snippets.xml'],
    'assets': {
        'web.assets_frontend': [
            'website_prime_logos/static/src/scss/prime_logos.scss',
            'website_prime_logos/static/src/js/prime_logos.js',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
}
