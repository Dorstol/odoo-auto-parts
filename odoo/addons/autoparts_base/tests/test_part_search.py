from lxml import etree
from odoo.tests import TransactionCase, new_test_user, tagged

from odoo import Command
from odoo.addons.autoparts_base.utils import normalize_part_number


@tagged('post_install', '-at_install')
class TestNormalizePartNumber(TransactionCase):
    def test_normalize_strips_separators_and_uppercases(self):
        self.assertEqual(normalize_part_number(' w 712/75 '), 'W71275')
        self.assertEqual(normalize_part_number('03c-115.561_h'), '03C115561H')

    def test_normalize_maps_cyrillic_lookalikes_to_latin(self):
        # "С" and "Н" below are Cyrillic: a common typo on a Ukrainian/Russian keyboard layout
        self.assertEqual(normalize_part_number('03С 115 561 Н'), '03C115561H')

    def test_normalize_empty_values(self):
        self.assertEqual(normalize_part_number(''), '')
        self.assertEqual(normalize_part_number(' -/ '), '')
        self.assertEqual(normalize_part_number(False), '')


@tagged('post_install', '-at_install')
class TestPartSearch(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Manufacturer = cls.env['autoparts.manufacturer']
        Template = cls.env['product.template']
        cls.mann = Manufacturer.create({'name': 'Mann-Filter'})
        cls.bosch = Manufacturer.create({'name': 'Bosch'})
        cls.oil_filter = Template.create(
            {
                'name': 'Oil filter',
                'default_code': 'W 712/75',
                'manufacturer_id': cls.mann.id,
                'oem_number': '03C 115 561 H',
                'cross_number_ids': [Command.create({'brand': 'Bosch', 'number': '0 451 103 336'})],
            }
        )
        cls.analog_filter = Template.create(
            {
                'name': 'Oil filter Bosch',
                'default_code': '0451103336',
                'manufacturer_id': cls.bosch.id,
                'oem_number': '03C115561H',
            }
        )
        cls.brake_pads = Template.create(
            {
                'name': 'Brake pads',
                'default_code': 'GDB1550',
                'oem_number': '5K0 698 151',
            }
        )

    def _found_template_ids(self, model, term):
        records = self.env[model].search([('display_name', 'ilike', term)])
        return set(records.mapped('product_tmpl_id').ids if model == 'product.product' else records.ids)

    def _name_search_template_ids(self, model, term, domain=None):
        records = self.env[model].browse([record_id for record_id, _name in self.env[model].name_search(term, domain)])
        return set(records.mapped('product_tmpl_id').ids if model == 'product.product' else records.ids)

    def test_variant_name_search_by_unformatted_oem(self):
        self.assertEqual(self._name_search_template_ids('product.product', '5k0698151'), {self.brake_pads.id})

    def test_variant_name_search_adds_cross_number_matches_to_internal_reference_match(self):
        self.assertEqual(
            self._name_search_template_ids('product.product', '0451103336'),
            {self.oil_filter.id, self.analog_filter.id},
        )

    def test_variant_name_search_by_part_number_respects_domain(self):
        domain = [('product_tmpl_id', '!=', self.brake_pads.id)]
        self.assertFalse(self._name_search_template_ids('product.product', '5k0698151', domain))

    def test_template_name_search_by_part_number(self):
        self.assertEqual(
            self._name_search_template_ids('product.template', '03c-115-561h'),
            {self.oil_filter.id, self.analog_filter.id},
        )

    def test_variant_search_view_product_field_searches_part_numbers(self):
        view = self.env.ref('product.product_search_form_view')
        arch = etree.fromstring(self.env['product.product'].get_view(view.id, 'search')['arch'])
        self.assertIn('part_number_search', arch.xpath('//field[@name="name"]')[0].get('filter_domain'))

    def test_variant_search_by_oem_ignores_formatting(self):
        found = self._found_template_ids('product.product', '03c-115-561h')
        self.assertIn(self.oil_filter.id, found)
        self.assertIn(self.analog_filter.id, found)
        self.assertNotIn(self.brake_pads.id, found)

    def test_variant_search_by_cross_number(self):
        found = self._found_template_ids('product.product', '0451-103-336')
        self.assertIn(self.oil_filter.id, found)

    def test_variant_search_by_unformatted_internal_reference(self):
        found = self._found_template_ids('product.product', 'w71275')
        self.assertEqual(found, {self.oil_filter.id})

    def test_variant_search_by_name_still_works(self):
        found = self._found_template_ids('product.product', 'Brake')
        self.assertEqual(found, {self.brake_pads.id})

    def test_variant_search_by_part_number_field(self):
        variants = self.env['product.product'].search([('part_number_search', 'ilike', '0451-103-336')])
        self.assertEqual(variants.product_tmpl_id, self.oil_filter + self.analog_filter)

    def test_template_search_by_part_number(self):
        templates = self.env['product.template'].search([('part_number_search', 'ilike', '5k0698151')])
        self.assertEqual(templates, self.brake_pads)

    def test_template_search_by_part_number_ignores_blank_term(self):
        templates = self.env['product.template'].search([('part_number_search', 'ilike', ' - ')])
        self.assertFalse(templates)

    def test_variant_display_name_shows_manufacturer(self):
        self.assertEqual(self.oil_filter.product_variant_id.display_name, '[W 712/75] Oil filter (Mann-Filter)')

    def test_template_display_name_shows_manufacturer(self):
        self.assertEqual(self.oil_filter.display_name, '[W 712/75] Oil filter (Mann-Filter)')

    def test_display_name_without_manufacturer_is_unchanged(self):
        self.assertEqual(self.brake_pads.display_name, '[GDB1550] Brake pads')

    def test_analogs_share_oem_or_cross_number(self):
        self.assertEqual(self.oil_filter.analog_product_ids, self.analog_filter)
        self.assertEqual(self.analog_filter.analog_product_ids, self.oil_filter)
        self.assertFalse(self.brake_pads.analog_product_ids)

    def test_analogs_require_whole_number_match(self):
        partial = self.env['product.template'].create({'name': 'Gasket', 'oem_number': '03C115'})
        self.assertFalse(partial.analog_product_ids)


@tagged('post_install', '-at_install')
class TestVehicle(TransactionCase):
    def test_vehicle_display_name_includes_engine_and_years(self):
        vehicle = self.env['autoparts.vehicle'].create(
            {
                'make': 'Toyota',
                'model': 'Camry XV70',
                'engine': '2.5',
                'year_from': 2017,
                'year_to': 2024,
            }
        )
        self.assertEqual(vehicle.display_name, 'Toyota Camry XV70 2.5 (2017–2024)')

    def test_vehicle_display_name_open_ended_years(self):
        vehicle = self.env['autoparts.vehicle'].create({'make': 'Renault', 'model': 'Duster', 'year_from': 2018})
        self.assertEqual(vehicle.display_name, 'Renault Duster (2018–)')

    def test_vehicle_search_by_model(self):
        vehicle = self.env['autoparts.vehicle'].create({'make': 'Skoda', 'model': 'Octavia A7'})
        self.assertEqual(self.env['autoparts.vehicle'].search([('display_name', 'ilike', 'octavia')]), vehicle)

    def test_vehicle_years_shown_without_thousands_separator(self):
        for view_type in ('list', 'form'):
            arch = etree.fromstring(self.env['autoparts.vehicle'].get_view(view_type=view_type)['arch'])
            for name in ('year_from', 'year_to'):
                options = arch.xpath(f'//field[@name="{name}"]')[0].get('options') or ''
                self.assertRegex(options, r"'enable_formatting':\s*false", f'{view_type} view, {name}')


@tagged('post_install', '-at_install')
class TestFieldTranslations(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for lang in ('es_ES', 'pt_BR'):
            cls.env['res.lang']._activate_lang(lang)
        cls.env['ir.module.module']._load_module_terms(['autoparts_base'], ['es_ES', 'pt_BR'])

    def test_field_labels_translated(self):
        for lang, label in [('es_ES', 'Número OEM'), ('pt_BR', 'Número OEM')]:
            fields = self.env['product.template'].with_context(lang=lang).fields_get(['oem_number'])
            self.assertEqual(fields['oem_number']['string'], label)


@tagged('post_install', '-at_install')
class TestAccessRights(TransactionCase):
    CATALOG_MODELS = ('autoparts.manufacturer', 'autoparts.vehicle', 'autoparts.cross.number')

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.employee = new_test_user(cls.env, login='autoparts_employee', groups='base.group_user')
        cls.product_manager = new_test_user(
            cls.env, login='autoparts_product_manager', groups='base.group_user,product.group_product_manager'
        )

    def _allowed(self, user, model, mode):
        return self.env['ir.model.access'].with_user(user).check(model, mode, raise_exception=False)

    def test_employee_reads_catalog_data(self):
        for model in self.CATALOG_MODELS:
            with self.subTest(model=model):
                self.assertTrue(self._allowed(self.employee, model, 'read'))

    def test_employee_cannot_change_catalog_data(self):
        for model in self.CATALOG_MODELS:
            for mode in ('write', 'create', 'unlink'):
                with self.subTest(model=model, mode=mode):
                    self.assertFalse(self._allowed(self.employee, model, mode))

    def test_product_manager_changes_catalog_data(self):
        for model in self.CATALOG_MODELS:
            for mode in ('read', 'write', 'create', 'unlink'):
                with self.subTest(model=model, mode=mode):
                    self.assertTrue(self._allowed(self.product_manager, model, mode))
