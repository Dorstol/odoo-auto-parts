from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    quote_footer = fields.Text(
        'Quote Footer',
        translate=True,
        help="Printed in red under the customer quote, e.g. delivery cut-off time.",
    )
