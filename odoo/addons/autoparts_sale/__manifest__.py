{
    'name': 'Auto Parts Sales',
    'version': '19.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': 'Vehicle and VIN on quotations, compact customer quote in the document language',
    'depends': ['autoparts_base', 'sale_stock'],
    'data': [
        'report/sale_quote_report.xml',
        'views/sale_order_views.xml',
        'views/res_company_views.xml',
    ],
    'author': 'Oleh Sofronov',
    'website': 'https://github.com/Dorstol/odoo-auto-parts',
    'images': ['static/description/icon.png'],
    'license': 'LGPL-3',
}
