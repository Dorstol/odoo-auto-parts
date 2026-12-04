import re

from odoo.addons.base.models.res_partner import _lang_get
from odoo.exceptions import ValidationError

from odoo import api, fields, models
from odoo.addons.autoparts_base.utils import normalize_part_number

# VINs never use I, O and Q, so that they can't be mistaken for 1 and 0.
VIN_PATTERN = re.compile(r'[A-HJ-NPR-Z0-9]{17}')


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    vehicle_id = fields.Many2one('autoparts.vehicle', index='btree_not_null')
    vin = fields.Char('VIN', index='trigram')
    report_lang = fields.Selection(
        _lang_get,
        string='Document Language',
        compute='_compute_report_lang',
        store=True,
        readonly=False,
        precompute=True,
    )

    @api.depends('partner_id')
    def _compute_report_lang(self):
        for order in self:
            order.report_lang = order.partner_id.lang or self.env.lang

    @api.constrains('vin')
    def _check_vin(self):
        for order in self:
            if order.vin and not VIN_PATTERN.fullmatch(order.vin):
                raise ValidationError(
                    self.env._(
                        "VIN %s must be 17 Latin letters and digits, without I, O and Q.",
                        order.vin,
                    )
                )

    def _get_action_add_from_catalog_extra_context(self):
        context = super()._get_action_add_from_catalog_extra_context()
        if self.vehicle_id:
            context['search_default_vehicle_ids'] = self.vehicle_id.ids
        return context

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('vin'):
                vals['vin'] = normalize_part_number(vals['vin'])
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('vin'):
            vals = dict(vals, vin=normalize_part_number(vals['vin']))
        return super().write(vals)
