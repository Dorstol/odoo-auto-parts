from odoo import api, fields, models


class AutopartsCrossNumber(models.Model):
    _name = 'autoparts.cross.number'
    _description = 'Auto Part Cross Number'
    _order = 'brand, number'

    product_tmpl_id = fields.Many2one('product.template', 'Product', required=True, index=True, ondelete='cascade')
    brand = fields.Char()
    number = fields.Char(required=True)

    @api.depends('brand', 'number')
    def _compute_display_name(self):
        for cross in self:
            cross.display_name = ' '.join(filter(None, [cross.brand, cross.number]))
