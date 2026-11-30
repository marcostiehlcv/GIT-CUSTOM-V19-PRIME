{
    'name': 'Prime · Hero Snippet',
    'version': '19.0.1.0.0',
    'category': 'Website/Website',
    'summary': 'Bloco "Hero Prime" para o editor do website',
    'author': 'Prime Consulting',
    'depends': ['website'],
    'data': [
        'views/snippets.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'website_prime_hero/static/src/scss/prime_hero.scss',
            'website_prime_hero/static/src/js/prime_hero.js',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
}
