from odoo.fields import Domain

from odoo import api, fields, models
from odoo.addons.autoparts_base.utils import normalize_part_number


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    manufacturer_id = fields.Many2one('autoparts.manufacturer', index=True)
    oem_number = fields.Char('OEM Number')
    cross_number_ids = fields.One2many('autoparts.cross.number', 'product_tmpl_id', string='Cross Numbers')
    vehicle_ids = fields.Many2many(
        'autoparts.vehicle',
        'autoparts_vehicle_product_template_rel',
        'product_tmpl_id',
        'vehicle_id',
        string='Fits Vehicles',
    )
    # Space-padded normalized numbers, so that " W71275 " matches whole numbers and plain "W71275" matches substrings.
    part_numbers_index = fields.Char(compute='_compute_part_numbers_index', store=True, index='trigram')
    part_number_search = fields.Char(
        'Part Number',
        compute='_compute_part_number_search',
        search='_search_part_number_search',
    )
    analog_product_ids = fields.Many2many(
        'product.template',
        compute='_compute_analog_product_ids',
        string='Analogs',
    )

    @api.depends('manufacturer_id.name')
    def _compute_display_name(self):
        super()._compute_display_name()
        for template in self.filtered('manufacturer_id'):
            template.display_name = f"{template.display_name} ({template.manufacturer_id.name})"

    @api.depends('default_code', 'oem_number', 'cross_number_ids.number')
    def _compute_part_numbers_index(self):
        for template in self:
            numbers = [template.default_code, template.oem_number, *template.cross_number_ids.mapped('number')]
            tokens = dict.fromkeys(filter(None, map(normalize_part_number, numbers)))
            template.part_numbers_index = f" {' '.join(tokens)} " if tokens else False

    def _compute_part_number_search(self):
        self.part_number_search = False

    def _search_part_number_search(self, operator, value):
        if operator not in ('ilike', 'like', '=', '=ilike', '=like') or not isinstance(value, str):
            return NotImplemented
        key = normalize_part_number(value)
        if not key:
            return Domain.FALSE
        return [('part_numbers_index', 'ilike', key)]

    @api.depends('part_numbers_index')
    def _compute_analog_product_ids(self):
        for template in self:
            tokens = (template.part_numbers_index or '').split()
            if not tokens:
                template.analog_product_ids = False
                continue
            same_number = Domain.OR([[('part_numbers_index', 'ilike', f' {token} ')] for token in tokens])
            template.analog_product_ids = self.search(same_number & Domain('id', '!=', template._origin.id))
