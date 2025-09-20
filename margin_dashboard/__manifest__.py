{
    'name': 'Real-Time Margin Dashboard',
    'version': '18.0.1.0.0',
    'category': 'Sales',
    'summary': 'Real-time margin analysis with cost breakdown',
    'description': """
        Smart Margin Card with real-time updates
        Interactive breakdown with cost composition
        Configurable overhead parameters
    """,
    'author': 'S. M. Mursalin',
    'depends': ['sale', 'stock', 'purchase'],
    'data': [
        'security/ir.model.access.csv',
        'views/sale_order_views.xml',
        'views/margin_config_views.xml',
        'data/margin_config_data.xml',
        'views/portal_template.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'margin_dashboard/static/src/js/simple_margin.js',
            'margin_dashboard/static/src/css/margin_dashboard.css',
            'margin_dashboard/static/src/xml/margin_templates.xml',
        ],
    },
    'installable': True,
    'auto_install': False,
    'application': False,
}