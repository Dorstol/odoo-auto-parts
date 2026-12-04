{
    'name': 'Auto Parts',
    'version': '19.0.1.0.0',
    'category': 'Inventory/Inventory',
    'summary': 'OEM and cross numbers, vehicle fitment and analog lookup for auto parts',
    'depends': ['stock'],
    'data': [
        'security/ir.model.access.csv',
        'views/autoparts_manufacturer_views.xml',
        'views/autoparts_vehicle_views.xml',
        'views/product_template_views.xml',
        'views/autoparts_menus.xml',
    ],
    'author': 'Oleh Sofronov',
    'website': 'https://github.com/Dorstol/odoo-auto-parts',
    'images': ['static/description/icon.png'],
    'license': 'LGPL-3',
}
