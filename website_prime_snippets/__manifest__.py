{
    'name': 'Prime · Snippets (Preços, FAQ, Parceiros, Projetos)',
    'version': '19.0.1.8.1',
    'category': 'Website/Website',
    'summary': 'Blocos reutilizáveis para as páginas de produto Prime',
    'author': 'Prime Consulting',
    'depends': ['website'],
    'data': ['views/snippets.xml'],
    'assets': {
        'web.assets_frontend': [
            'website_prime_snippets/static/src/scss/prime_snippets.scss',
            'website_prime_snippets/static/src/js/prime_faq.js',
            'website_prime_snippets/static/src/js/prime_pricing.js',
            'website_prime_snippets/static/src/js/prime_steps.js',
            'website_prime_snippets/static/src/js/prime_tags_editor.js',
            'website_prime_snippets/static/src/js/prime_projects.js',
            'website_prime_snippets/static/src/js/prime_project_grid.js',
        ],
    },
    'license': 'LGPL-3',
    'installable': True,
}
