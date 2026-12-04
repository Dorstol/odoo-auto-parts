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

    @api.model
    def name_search(self, name='', domain=None, operator='ilike', limit=100):
        # Variant pickers (purchase, stock, invoices) go through name_search, which never calls
        # _search_display_name once a search term is given.
        result = super().name_search(name, domain, operator, limit)
        if not name or operator in Domain.NEGATIVE_OPERATORS or (limit and len(result) >= limit):
            return result
        part_number_domain = self.env['product.template']._search_part_number_search(operator, name)
        if part_number_domain is NotImplemented:
            return result
        found_ids = [product_id for product_id, _name in result]
        extra = self.search_fetch(
            Domain(domain or Domain.TRUE)
            & Domain('product_tmpl_id', 'any', part_number_domain)
            & Domain('id', 'not in', found_ids),
            ['display_name'],
            limit=limit and limit - len(result),
        )
        return result + [(product.id, product.display_name) for product in extra.sudo()]
