from odoo import api, fields, models


class AutopartsVehicle(models.Model):
    _name = 'autoparts.vehicle'
    _description = 'Vehicle'
    _order = 'make, model, year_from'
    _rec_names_search = ['make', 'model', 'engine']

    make = fields.Char(required=True)
    model = fields.Char(required=True)
    engine = fields.Char()
    year_from = fields.Integer()
    year_to = fields.Integer()
    product_tmpl_ids = fields.Many2many(
        'product.template',
        'autoparts_vehicle_product_template_rel',
        'vehicle_id',
        'product_tmpl_id',
        string='Fitting Parts',
    )

    @api.depends('make', 'model', 'engine', 'year_from', 'year_to')
    def _compute_display_name(self):
        for vehicle in self:
            name = ' '.join(filter(None, [vehicle.make, vehicle.model, vehicle.engine]))
            if vehicle.year_from or vehicle.year_to:
                name += f" ({vehicle.year_from or ''}–{vehicle.year_to or ''})"
            vehicle.display_name = name
