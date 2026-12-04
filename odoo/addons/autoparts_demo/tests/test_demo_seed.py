import re

from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged

from odoo.addons.autoparts_demo.hooks import post_init_hook

CYRILLIC = re.compile('[Ѐ-ӿ]')


@tagged('post_install', '-at_install')
class TestDemoSeed(TransactionCase):
    def test_company_is_fictitious_and_uses_usd(self):
        self.assertEqual(self.env.company.name, 'Northgate Auto Parts')
        self.assertEqual(self.env.company.currency_id.name, 'USD')

    def test_company_has_its_own_logo(self):
        company = self.env.company
        self.assertTrue(company.logo)
        self.assertNotEqual(company.logo, company._get_logo(), "still Odoo's \"Your logo\" placeholder")

    def test_demo_refuses_database_with_business_data(self):
        company_name = self.env.company.name
        with self.assertRaisesRegex(UserError, 'empty database'):
            post_init_hook(self.env)
        self.assertEqual(self.env.company.name, company_name)

    def test_demo_names_have_no_cyrillic(self):
        for model in (
            'res.partner',
            'product.template',
            'product.category',
            'product.pricelist',
            'crm.lead',
            'stock.warehouse',
            'mail.activity',
        ):
            field = 'summary' if model == 'mail.activity' else 'name'
            names = self.env[model].with_context(lang='en_US', active_test=False).search([]).mapped(field)
            self.assertFalse([name for name in names if name and CYRILLIC.search(name)], model)

    def test_vehicle_quotes_use_demo_vins(self):
        vins = set(self.env['sale.order'].search([('vin', '!=', False)]).mapped('vin'))
        self.assertEqual(vins, {'JMBDEM00A1U000001', 'JTDDEM00A1U000002'})

    def test_spanish_quote_prints_in_spanish(self):
        order = self.env['sale.order'].search([('partner_id.name', '=', 'Diego Hernández')], limit=1)
        self.assertEqual(order.report_lang, 'es_ES')
        html, _ = self.env['ir.actions.report']._render_qweb_html(
            'autoparts_sale.action_report_quote_compact', order.ids
        )
        html = html.decode()
        self.assertIn('Fabricante', html)
        self.assertIn('Kit de embrague', html)
        self.assertIn('Los pedidos realizados antes de las 14:30', html)
