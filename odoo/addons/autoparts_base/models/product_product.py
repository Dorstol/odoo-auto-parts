from odoo.fields import Domain

from odoo import api, models


class ProductProduct(models.Model):
    _inherit = 'product.product'

    @api.depends('product_tmpl_id.manufacturer_id.name')
    def _compute_display_name(self):
        super()._compute_display_name()
        for product in self.filtered('manufacturer_id'):
            product.display_name = f"{product.display_name} ({product.manufacturer_id.name})"

    @api.model
    def _search_display_name(self, operator, value):
        domain = super()._search_display_name(operator, value)
        if operator in Domain.NEGATIVE_OPERATORS or not isinstance(value, str):
            return domain
        part_number_domain = self.env['product.template']._search_part_number_search(operator, value)
        if part_number_domain is NotImplemented:
            return domain
        return Domain.OR([domain, [('product_tmpl_id', 'any', part_number_domain)]])
