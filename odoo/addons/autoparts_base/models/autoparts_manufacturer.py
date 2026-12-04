from odoo import fields, models


class AutopartsManufacturer(models.Model):
    _name = 'autoparts.manufacturer'
    _description = 'Auto Parts Manufacturer'
    _order = 'name'

    name = fields.Char(required=True)
    product_tmpl_ids = fields.One2many('product.template', 'manufacturer_id', string='Products')
    product_count = fields.Integer(compute='_compute_product_count')

    _name_uniq = models.Constraint('unique (name)', 'Manufacturer already exists!')

    def _compute_product_count(self):
        counts = dict(
            self.env['product.template']._read_group(
                [('manufacturer_id', 'in', self.ids)],
                ['manufacturer_id'],
                ['__count'],
            )
        )
        for manufacturer in self:
            manufacturer.product_count = counts.get(manufacturer, 0)
