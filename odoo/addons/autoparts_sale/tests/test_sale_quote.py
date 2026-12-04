import re

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged

from odoo import Command

VIN = 'JMBDEM00A1U000001'


@tagged('post_install', '-at_install')
class TestSaleQuote(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env['res.lang']._activate_lang('ru_RU')
        cls.env['res.lang']._activate_lang('uk_UA')
        for lang in ('es_ES', 'pt_BR'):
            cls.env['res.lang']._activate_lang(lang)
        cls.env['ir.module.module']._load_module_terms(['autoparts_base', 'autoparts_sale'], ['es_ES', 'pt_BR'])
        cls.customer = cls.env['res.partner'].create({'name': 'Lancer owner', 'lang': 'ru_RU'})
        cls.vehicle = cls.env['autoparts.vehicle'].create(
            {
                'make': 'Mitsubishi',
                'model': 'Lancer IX',
                'engine': '1.6',
                'year_from': 2003,
                'year_to': 2010,
            }
        )
        mitsubishi = cls.env['autoparts.manufacturer'].create({'name': 'Mitsubishi'})
        cls.seal = (
            cls.env['product.product']
            .with_context(lang='ru_RU')
            .create(
                {
                    'name': 'Сальник АКПП',
                    'default_code': 'MD-SEAL-1',
                    'manufacturer_id': mitsubishi.id,
                    'list_price': 225,
                    'sale_delay': 1,
                    'taxes_id': [Command.clear()],
                }
            )
        )
        cls.seal.with_context(lang='uk_UA').name = 'Сальник АКПП (укр)'
        cls.clutch = cls.env['product.product'].create(
            {
                'name': 'Clutch kit',
                'list_price': 4600,
                'sale_delay': 2,
                'taxes_id': [Command.clear()],
            }
        )

    def _order(self, **values):
        return self.env['sale.order'].create(
            {
                'partner_id': self.customer.id,
                'vehicle_id': self.vehicle.id,
                'vin': VIN,
                'order_line': [
                    Command.create({'display_type': 'line_section', 'name': 'Engine'}),
                    Command.create({'product_id': self.seal.id, 'product_uom_qty': 2}),
                    Command.create({'product_id': self.clutch.id, 'product_uom_qty': 1}),
                ],
                **values,
            }
        )

    def _render(self, order):
        html, _ = self.env['ir.actions.report']._render_qweb_html(
            'autoparts_sale.action_report_quote_compact',
            order.ids,
        )
        return html.decode()

    def test_vin_is_normalized(self):
        # "М", "В" and "А" are Cyrillic look-alikes typed on a Cyrillic keyboard layout
        order = self._order(vin=' jМВdem00А1u-000001 ')
        self.assertEqual(order.vin, VIN)

    def test_vin_is_normalized_on_write(self):
        order = self._order(vin=False)
        order.vin = 'jmbdem00a1u000001'
        self.assertEqual(order.vin, VIN)

    def test_vin_rejects_wrong_length(self):
        with self.assertRaises(ValidationError):
            self._order(vin='JMBDEM00A1U00000')

    def test_vin_rejects_letters_not_used_in_vins(self):
        with self.assertRaises(ValidationError):
            self._order(vin='JMBDEM00A1U0000O1')

    def test_catalog_opens_filtered_by_vehicle(self):
        action = self._order().action_add_from_catalog()
        # The web client resolves a list of ids for a many2many field into an "in" filter labeled
        # with the vehicle name; a bare id would be searched as text.
        self.assertEqual(action['context']['search_default_vehicle_ids'], [self.vehicle.id])

    def test_catalog_without_vehicle_is_not_filtered(self):
        action = self._order(vehicle_id=False).action_add_from_catalog()
        self.assertNotIn('search_default_vehicle_ids', action['context'])

    def test_report_lang_defaults_to_customer_lang(self):
        self.assertEqual(self._order().report_lang, 'ru_RU')

    def test_report_lang_follows_customer_change(self):
        order = self._order()
        order.partner_id = self.env['res.partner'].create({'name': 'Ukrainian customer', 'lang': 'uk_UA'})
        self.assertEqual(order.report_lang, 'uk_UA')

    def test_quote_report_shows_vehicle_and_vin(self):
        html = self._render(self._order())
        self.assertIn(VIN, html)
        self.assertIn('MITSUBISHI LANCER IX', html)

    def test_quote_report_numbers_product_lines_sequentially(self):
        html = self._render(self._order())
        numbers = re.findall(r'<td class="o_autoparts_line_number[^"]*">(\d+)</td>', html)
        self.assertEqual(numbers, ['1', '2'])

    def _numbers(self, html):
        return re.findall(r'<td class="o_autoparts_line_number[^"]*">(\d+)</td>', html)

    def _sectioned_order(self, **section):
        return self._order(
            order_line=[
                Command.create({'display_type': 'line_section', 'name': 'Engine', **section}),
                Command.create({'display_type': 'line_subsection', 'name': 'Seals and clutch'}),
                Command.create({'product_id': self.seal.id, 'product_uom_qty': 2}),
                Command.create({'product_id': self.clutch.id, 'product_uom_qty': 1}),
            ]
        )

    def test_quote_report_prints_subsection_without_number(self):
        html = self._render(self._sectioned_order())
        self.assertIn('Seals and clutch', html)
        self.assertEqual(self._numbers(html), ['1', '2'])

    def test_quote_report_collapsed_section_prints_one_line_with_its_total(self):
        html = self._render(self._sectioned_order(collapse_composition=True))
        self.assertNotIn('Clutch kit', html)
        self.assertNotIn('Seals and clutch', html)
        self.assertEqual(self._numbers(html), ['1'])
        self.assertRegex(html, r'(?s)o_autoparts_line_number[^>]*>1</td>.*?Engine.*?5\D?050[,.]00')

    def test_quote_report_hides_line_prices_under_collapse_prices_section(self):
        html = self._render(self._sectioned_order(collapse_prices=True))
        self.assertIn('Clutch kit', html)
        self.assertNotRegex(html, r'4\D?600[,.]00')

    def test_quote_report_shows_lead_time_and_total(self):
        html = self._render(self._order())
        lead_times = re.findall(r'<td class="o_autoparts_lead_time[^"]*">(\d+)</td>', html)
        self.assertEqual(lead_times, ['1', '2'])
        self.assertRegex(html, r'5\D?050[,.]00')

    def test_quote_report_hides_internal_reference(self):
        html = self._render(self._order())
        self.assertNotIn('MD-SEAL-1', html)

    def test_quote_report_uses_report_language(self):
        html = self._render(self._order(report_lang='uk_UA'))
        self.assertIn('Сальник АКПП (укр)', html)

    def test_quote_report_prints_company_footer_in_report_language(self):
        company = self.env.company
        company.with_context(lang='ru_RU').quote_footer = 'Заказ до 14:30'
        company.with_context(lang='uk_UA').quote_footer = 'Замовлення до 14:30'
        self.assertIn('Замовлення до 14:30', self._render(self._order(report_lang='uk_UA')))
        self.assertIn('Заказ до 14:30', self._render(self._order(report_lang='ru_RU')))

    def test_quote_report_shows_order_currency_in_headers(self):
        eur = self.env.ref('base.EUR')
        eur.active = True
        pricelist = self.env['product.pricelist'].create({'name': 'EUR', 'currency_id': eur.id})
        html = self._render(self._order(pricelist_id=pricelist.id))
        self.assertRegex(html, r'Price<br/?>\s*<small[^>]*>EUR</small>')
        self.assertRegex(html, r'Amount<br/?>\s*<small[^>]*>EUR</small>')
        self.assertNotIn('UAH', html)

    def test_quote_report_without_vehicle_has_no_vehicle_row(self):
        html = self._render(self._order(vehicle_id=False, vin=False))
        self.assertNotIn('LANCER', html)
        self.assertEqual(html.count('<tr class="fs-5"'), 0)

    def test_quote_report_headers_in_spanish(self):
        html = self._render(self._order(report_lang='es_ES'))
        self.assertIn('Fabricante', html)
        self.assertIn('Plazo (días)', html)

    def test_quote_report_headers_in_portuguese(self):
        html = self._render(self._order(report_lang='pt_BR'))
        self.assertIn('Prazo (dias)', html)
