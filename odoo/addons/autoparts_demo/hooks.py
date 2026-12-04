import base64
from datetime import timedelta

from odoo.exceptions import UserError
from odoo.tools.misc import file_open

from odoo import Command, fields

MANUFACTURERS = [
    'Bosch',
    'Mann-Filter',
    'Mahle',
    'TRW',
    'Brembo',
    'Sachs',
    'KYB',
    'NGK',
    'Gates',
    'Castrol',
    'Toyota',
    'VAG',
    'Hyundai/Kia',
    'Mitsubishi',
    'GSP',
    'ContiTech',
    'LPR',
    'Delphi',
    'CTR',
    'Aisin',
    'NTY',
    'Jakoparts',
    'QT-Oil',
    'Febi',
]

VEHICLES = {
    'golf': ('Volkswagen', 'Golf VII', '1.4 TSI', 2012, 2020),
    'octavia': ('Skoda', 'Octavia A7', '1.4 TSI', 2013, 2020),
    'camry': ('Toyota', 'Camry XV70', '2.5', 2017, 2024),
    'rav4': ('Toyota', 'RAV4 XA40', '2.0', 2013, 2018),
    'logan': ('Renault', 'Logan II', '1.6', 2012, 2022),
    'tucson': ('Hyundai', 'Tucson TL', '2.0', 2015, 2020),
    'focus': ('Ford', 'Focus III', '1.6 Ti-VCT', 2011, 2018),
    'lancer': ('Mitsubishi', 'Lancer IX', '1.6', 2003, 2010),
}

CATEGORIES = [
    'Filters',
    'Brakes',
    'Suspension',
    'Ignition',
    'Timing & Belts',
    'Oils & Fluids',
    'Engine',
    'Transmission',
    'Steering',
    'Electrical',
]

PARTNERS = {
    'euro': {
        'name': 'EuroLine Parts Distribution',
        'is_company': True,
        'supplier_rank': 1,
        'city': 'Newark',
        'street': '45 Warehouse Rd',
        'phone': '+1 555 0111',
        'email': 'orders@euroline-parts.example',
    },
    'japan': {
        'name': 'Pacific Auto Wholesale',
        'is_company': True,
        'supplier_rank': 1,
        'city': 'Long Beach',
        'street': '900 Harbor Blvd',
        'phone': '+1 555 0112',
        'email': 'sales@pacific-auto.example',
    },
    'local': {
        'name': 'Miller Parts Supply',
        'is_company': True,
        'supplier_rank': 1,
        'city': 'Springfield',
        'phone': '+1 555 0113',
        'email': 'miller.parts@example.com',
    },
    'motor': {
        'name': 'Motorworks Service Center',
        'is_company': True,
        'customer_rank': 1,
        'city': 'Springfield',
        'street': '310 Garage St',
        'phone': '+1 555 0121',
        'email': 'service@motorworks.example',
    },
    'garage': {
        'name': 'Garage 24 Repair',
        'is_company': True,
        'customer_rank': 1,
        'city': 'Springfield',
        'street': '24 Victory Ave',
        'phone': '+1 555 0122',
        'email': 'hello@garage24.example',
    },
    'taxi': {
        'name': 'CityLine Taxi',
        'is_company': True,
        'customer_rank': 1,
        'city': 'Springfield',
        'street': '15 Transit Way',
        'phone': '+1 555 0123',
        'email': 'fleet@cityline-taxi.example',
    },
    'james': {'name': 'James Carter', 'customer_rank': 1, 'phone': '+1 555 0141'},
    'emily': {'name': 'Emily Brooks', 'customer_rank': 1, 'phone': '+1 555 0143'},
    'michael': {'name': 'Michael Turner', 'customer_rank': 1, 'phone': '+1 555 0144'},
    'diego': {'name': 'Diego Hernández', 'customer_rank': 1, 'phone': '+1 555 0145', 'lang': 'es_ES'},
}

CONTACT_PERSONS = [
    ('motor', 'Andrew Price', 'Service Advisor', '+1 555 0131'),
    ('taxi', 'Victor Shaw', 'Fleet Manager', '+1 555 0132'),
    ('euro', 'Maria Stevens', 'Account Manager', '+1 555 0133'),
]

WHOLESALE = ('motor', 'garage', 'taxi')

IMMEDIATE = 'account.account_payment_term_immediate'
# partner -> (customer payment term, vendor payment term)
PAYMENT_TERMS = {
    'euro': (IMMEDIATE, 'account.account_payment_term_15days'),
    'japan': (IMMEDIATE, 'account.account_payment_term_15days'),
    'local': (IMMEDIATE, IMMEDIATE),
    'motor': ('account.account_payment_term_30days', None),
    'garage': ('account.account_payment_term_30days', None),
    'taxi': ('account.account_payment_term_30days', None),
    'james': (IMMEDIATE, None),
    'emily': (IMMEDIATE, None),
    'michael': (IMMEDIATE, None),
    'diego': (IMMEDIATE, None),
}

# Numbers look realistic but were not checked against manufacturer catalogs: demo only.
PRODUCTS = {
    'oil_filter_mann': {
        'name': 'Oil filter',
        'name_es': 'Filtro de aceite',
        'code': 'W 712/95',
        'brand': 'Mann-Filter',
        'categ': 'Filters',
        'oem': '03C 115 561 H',
        'cross': [('Bosch', '0 451 103 336'), ('Mahle', 'OC 593/4')],
        'vehicles': ['golf', 'octavia'],
        'cost': 5.25,
        'price': 8.0,
        'vendors': ['euro', 'local'],
    },
    'oil_filter_bosch': {
        'name': 'Oil filter',
        'name_es': 'Filtro de aceite',
        'code': '0 451 103 336',
        'brand': 'Bosch',
        'categ': 'Filters',
        'oem': '03C 115 561 H',
        'vehicles': ['golf', 'octavia'],
        'cost': 4.75,
        'price': 7.25,
        'vendors': ['euro'],
    },
    'oil_filter_toyota': {
        'name': 'Oil filter, genuine',
        'name_es': 'Filtro de aceite original',
        'code': '04152-YZZA1',
        'brand': 'Toyota',
        'categ': 'Filters',
        'oem': '04152-YZZA1',
        'cross': [('Mann-Filter', 'HU 7019 z'), ('Bosch', 'F 026 407 091')],
        'vehicles': ['camry', 'rav4'],
        'cost': 6.5,
        'price': 9.75,
        'vendors': ['japan'],
    },
    'oil_filter_mann_hu': {
        'name': 'Oil filter cartridge',
        'name_es': 'Cartucho de filtro de aceite',
        'code': 'HU 7019 z',
        'brand': 'Mann-Filter',
        'categ': 'Filters',
        'oem': '04152-YZZA1',
        'vehicles': ['camry', 'rav4'],
        'cost': 5.75,
        'price': 8.75,
        'vendors': ['euro'],
        'mto': True,
    },
    'oil_filter_hyundai': {
        'name': 'Oil filter, genuine',
        'name_es': 'Filtro de aceite original',
        'code': '26300-35505',
        'brand': 'Hyundai/Kia',
        'categ': 'Filters',
        'oem': '26300-35505',
        'vehicles': ['tucson'],
        'cost': 3.75,
        'price': 6.0,
        'vendors': ['japan'],
    },
    'air_filter_mann': {
        'name': 'Air filter',
        'name_es': 'Filtro de aire',
        'code': 'C 27 009',
        'brand': 'Mann-Filter',
        'categ': 'Filters',
        'oem': '5Q0 129 620 B',
        'cross': [('Bosch', 'F 026 400 287')],
        'vehicles': ['golf', 'octavia'],
        'cost': 8.5,
        'price': 13.0,
        'vendors': ['euro'],
    },
    'cabin_filter_bosch': {
        'name': 'Cabin air filter, activated carbon',
        'name_es': 'Filtro de habitáculo de carbón activo',
        'code': '1 987 432 397',
        'brand': 'Bosch',
        'categ': 'Filters',
        'oem': '5Q0 819 653',
        'cross': [('Mann-Filter', 'CUK 26 009')],
        'vehicles': ['golf', 'octavia'],
        'cost': 9.5,
        'price': 14.75,
        'vendors': ['euro'],
    },
    'pads_trw_vag': {
        'name': 'Front brake pads',
        'name_es': 'Pastillas de freno delanteras',
        'code': 'GDB1550',
        'brand': 'TRW',
        'categ': 'Brakes',
        'oem': '5K0 698 151',
        'cross': [('Brembo', 'P 85 075'), ('Bosch', '0 986 494 525')],
        'vehicles': ['golf', 'octavia'],
        'cost': 24.5,
        'price': 36.25,
        'vendors': ['euro', 'local'],
    },
    'pads_brembo_vag': {
        'name': 'Front brake pads',
        'name_es': 'Pastillas de freno delanteras',
        'code': 'P 85 075',
        'brand': 'Brembo',
        'categ': 'Brakes',
        'oem': '5K0 698 151',
        'vehicles': ['golf', 'octavia'],
        'cost': 31.25,
        'price': 46.25,
        'vendors': ['euro'],
    },
    'disc_brembo_vag': {
        'name': 'Front brake disc',
        'name_es': 'Disco de freno delantero',
        'code': '09.A407.11',
        'brand': 'Brembo',
        'categ': 'Brakes',
        'oem': '5Q0 615 301 F',
        'vehicles': ['golf', 'octavia'],
        'cost': 41.25,
        'price': 60.0,
        'vendors': ['euro'],
    },
    'pads_toyota': {
        'name': 'Front brake pads, genuine',
        'name_es': 'Pastillas de freno delanteras originales',
        'code': '04465-33480',
        'brand': 'Toyota',
        'categ': 'Brakes',
        'oem': '04465-33480',
        'cross': [('TRW', 'GDB3637')],
        'vehicles': ['camry'],
        'cost': 52.5,
        'price': 73.75,
        'vendors': ['japan'],
        'mto': True,
    },
    'pads_bosch_focus': {
        'name': 'Front brake pads',
        'name_es': 'Pastillas de freno delanteras',
        'code': '0 986 494 160',
        'brand': 'Bosch',
        'categ': 'Brakes',
        'oem': '1 360 300',
        'vehicles': ['focus'],
        'cost': 19.0,
        'price': 28.75,
        'vendors': ['euro'],
    },
    'shock_kyb_logan': {
        'name': 'Front shock absorber, gas',
        'name_es': 'Amortiguador delantero de gas',
        'code': '333916',
        'brand': 'KYB',
        'categ': 'Suspension',
        'oem': '54 30 205 39R',
        'vehicles': ['logan'],
        'cost': 36.25,
        'price': 52.5,
        'vendors': ['euro'],
    },
    'shock_sachs_focus': {
        'name': 'Rear shock absorber',
        'name_es': 'Amortiguador trasero',
        'code': '312 278',
        'brand': 'Sachs',
        'categ': 'Suspension',
        'oem': '1 703 386',
        'vehicles': ['focus'],
        'cost': 28.75,
        'price': 42.25,
        'vendors': ['euro'],
        'mto': True,
    },
    'spark_ngk': {
        'name': 'Iridium spark plug',
        'name_es': 'Bujía de iridio',
        'code': 'ILKAR7B11',
        'brand': 'NGK',
        'categ': 'Ignition',
        'oem': '90919-01253',
        'cross': [('Denso', 'FK20HBR11')],
        'vehicles': ['camry', 'rav4'],
        'cost': 10.5,
        'price': 15.5,
        'vendors': ['japan'],
    },
    'spark_bosch_vag': {
        'name': 'Spark plug',
        'name_es': 'Bujía',
        'code': '0 242 236 562',
        'brand': 'Bosch',
        'categ': 'Ignition',
        'oem': '04E 905 601 B',
        'vehicles': ['golf', 'octavia'],
        'cost': 5.25,
        'price': 8.0,
        'vendors': ['euro'],
    },
    'timing_kit_logan': {
        'name': 'Timing belt kit',
        'name_es': 'Kit de distribución',
        'code': 'K015578XS',
        'brand': 'Gates',
        'categ': 'Timing & Belts',
        'oem': '13 0C 110 77R',
        'vehicles': ['logan'],
        'cost': 65.0,
        'price': 92.5,
        'vendors': ['euro'],
    },
    'timing_kit_focus': {
        'name': 'Timing belt kit with water pump',
        'name_es': 'Kit de distribución con bomba de agua',
        'code': 'KP15598XS',
        'brand': 'Gates',
        'categ': 'Timing & Belts',
        'oem': '1 672 144',
        'vehicles': ['focus'],
        'cost': 130.0,
        'price': 185.0,
        'vendors': ['euro'],
        'mto': True,
    },
    'oil_castrol': {
        'name': 'Engine oil EDGE 5W-30 LL, 4 L',
        'name_es': 'Aceite de motor EDGE 5W-30 LL, 4 L',
        'code': '15669E',
        'brand': 'Castrol',
        'categ': 'Oils & Fluids',
        'cost': 36.25,
        'price': 48.75,
        'vendors': ['euro'],
    },
    'oil_toyota': {
        'name': 'Engine oil 0W-20, 4 L',
        'name_es': 'Aceite de motor 0W-20, 4 L',
        'code': '08880-83885',
        'brand': 'Toyota',
        'categ': 'Oils & Fluids',
        'vehicles': ['camry', 'rav4'],
        'cost': 33.75,
        'price': 46.25,
        'vendors': ['japan'],
    },
    'antifreeze_vag': {
        'name': 'Coolant G13 concentrate, 1.5 L',
        'name_es': 'Anticongelante G13 concentrado, 1,5 L',
        'code': 'G 013 A8J M1',
        'brand': 'VAG',
        'categ': 'Oils & Fluids',
        'vehicles': ['golf', 'octavia'],
        'cost': 10.5,
        'price': 15.5,
        'vendors': ['euro'],
    },
}

# Sourced on request for one customer's car, so ordered from a supplier, never kept in stock.
# key: (English name, Spanish name, code, brand, category, price, vendor)
ON_REQUEST_PARTS = {
    'crank_seal_rear': (
        'Crankshaft rear oil seal',
        'Retén trasero del cigüeñal',
        'MD372536',
        'Mitsubishi',
        'Engine',
        15.38,
        'japan',
    ),
    'atf_seal': (
        'Automatic transmission oil seal',
        'Retén de la transmisión automática',
        'MD754712',
        'Mitsubishi',
        'Transmission',
        5.62,
        'japan',
    ),
    'ps_hose': (
        'Power steering pressure hose',
        'Manguera de presión de la dirección asistida',
        '4410A114',
        'Mitsubishi',
        'Steering',
        152.5,
        'japan',
    ),
    'steering_rack': ('Steering rack', 'Cremallera de dirección', 'SR800403', 'GSP', 'Steering', 161.25, 'euro'),
    'belt_6pk': (
        'Accessory drive belt',
        'Correa de accesorios',
        '6PK1100',
        'ContiTech',
        'Timing & Belts',
        11.0,
        'euro',
    ),
    'belt_7pk': (
        'Accessory drive belt',
        'Correa de accesorios',
        '7PK1515',
        'ContiTech',
        'Timing & Belts',
        14.75,
        'euro',
    ),
    'brake_hose_front': ('Front brake hose', 'Latiguillo de freno delantero', '6T48132', 'LPR', 'Brakes', 9.12, 'euro'),
    'brake_hose_rear_trw': ('Rear brake hose', 'Latiguillo de freno trasero', 'PHB485', 'TRW', 'Brakes', 12.5, 'euro'),
    'brake_hose_rear_delphi': (
        'Rear brake hose',
        'Latiguillo de freno trasero',
        'LH6720',
        'Delphi',
        'Brakes',
        11.62,
        'euro',
    ),
    'rear_lateral_bush': (
        'Rear lateral arm bushing',
        'Silentblock del brazo transversal trasero',
        'CVKM-11',
        'CTR',
        'Suspension',
        5.0,
        'euro',
    ),
    'rear_stab_bush': (
        'Rear stabilizer bar bushing',
        'Casquillo de la barra estabilizadora trasera',
        'MR491618',
        'Mitsubishi',
        'Suspension',
        6.88,
        'japan',
    ),
    'rear_trailing_bush': (
        'Rear trailing arm bushing',
        'Silentblock del brazo longitudinal trasero',
        'MR594431',
        'Mitsubishi',
        'Suspension',
        27.12,
        'japan',
    ),
    'engine_mount_right': (
        'Engine mount, right',
        'Soporte de motor derecho',
        'MN100406',
        'Mitsubishi',
        'Engine',
        91.75,
        'japan',
    ),
    'engine_mount_left': (
        'Engine mount, left',
        'Soporte de motor izquierdo',
        '3514401',
        'GSP',
        'Engine',
        22.12,
        'euro',
    ),
    'clutch_kit': ('Clutch kit', 'Kit de embrague', 'CKM-115', 'Aisin', 'Transmission', 115.0, 'japan'),
    'brake_fluid': (
        'Brake fluid DOT 4, 1 L',
        'Líquido de frenos DOT 4, 1 L',
        'L 04 010',
        'Brembo',
        'Oils & Fluids',
        7.5,
        'euro',
    ),
    'caliper_bracket': (
        'Rear caliper bracket',
        'Soporte de pinza de freno trasera',
        'HZT-MS-004',
        'NTY',
        'Brakes',
        15.88,
        'euro',
    ),
    'caliper_guides': (
        'Caliper guide pin kit',
        'Juego de guías de pinza de freno',
        'J4285001',
        'Jakoparts',
        'Brakes',
        5.75,
        'euro',
    ),
    'caliper_grease': (
        'Caliper guide grease, 5 ml',
        'Grasa para guías de pinza, 5 ml',
        '5 000 000 150',
        'Bosch',
        'Oils & Fluids',
        1.62,
        'euro',
    ),
    'brake_cleaner': (
        'Brake cleaner, 500 ml',
        'Limpiador de frenos, 500 ml',
        'QT1205',
        'QT-Oil',
        'Oils & Fluids',
        3.75,
        'euro',
    ),
    'engine_mount_front': (
        'Engine mount, front',
        'Soporte de motor delantero',
        '32074',
        'Febi',
        'Engine',
        16.88,
        'euro',
    ),
    'strut_mount_kit': (
        'Strut mount kit with bearing',
        'Kit de copela de amortiguador con rodamiento',
        '802 418',
        'Sachs',
        'Suspension',
        29.38,
        'euro',
    ),
    'clock_spring': (
        'Clock spring (steering wheel)',
        'Cable espiral del volante',
        '8619A018',
        'Mitsubishi',
        'Electrical',
        120.0,
        'japan',
    ),
}

# Lancer quote for the Spanish-speaking customer: prints in Spanish.
LANCER_VIN = 'JMBDEM00A1U000001'
QUOTE_DIEGO = [
    ('clutch_kit', 1),
    ('belt_6pk', 1),
    ('belt_7pk', 1),
    ('brake_hose_front', 2),
    ('rear_stab_bush', 2),
    ('engine_mount_right', 1),
    ('strut_mount_kit', 2),
    ('brake_fluid', 1),
    ('brake_cleaner', 1),
]
CAMRY_VIN = 'JTDDEM00A1U000002'
QUOTE_JAMES = [('oil_filter_toyota', 1), ('spark_ngk', 4), ('oil_toyota', 2), ('pads_toyota', 1)]
SUPPLIER_MARGIN = 0.78

QUOTE_FOOTER = {
    'en_US': 'Orders placed before 2:30 pm are delivered within the days shown in the "Lead Time" column; '
    'after 2:30 pm, add one day.',
    'es_ES': 'Los pedidos realizados antes de las 14:30 se entregan en los días indicados en la columna «Plazo»; '
    'después de las 14:30, un día más.',
}

VENDOR_LEAD_DAYS = {'euro': 2, 'japan': 3, 'local': 5}
# A cheaper alternative supplier, but slower: shows supplier price comparison on the product.
LOCAL_DISCOUNT = 0.92

# (product, min, max): below-minimum stock shows up in Inventory > Replenishment.
REORDERING_RULES = [
    ('oil_filter_toyota', 25, 50),
    ('spark_ngk', 30, 60),
    ('cabin_filter_bosch', 8, 16),
    ('pads_brembo_vag', 5, 8),
    ('oil_filter_mann', 10, 40),
]


def _logo():
    with file_open('autoparts_demo/static/img/northgate_logo.png', 'rb') as image:
        return base64.b64encode(image.read())


def post_init_hook(env):
    # The seeder renames the company and posts invoices and payments: never mix that into real data.
    if env['sale.order'].search_count([], limit=1) or env['account.move'].search_count(
        [('state', '=', 'posted')], limit=1
    ):
        raise UserError(
            env._(
                "Auto Parts Demo Data installs only on an empty database: this one already has sales orders "
                "or posted journal entries, and the demo would rename the company and add made-up documents."
            )
        )
    admin = env.ref('base.user_admin')
    DemoSeeder(env(user=admin, su=True)).run()


class DemoSeeder:
    def __init__(self, env):
        self.env = env
        self.company = env.company
        self.admin = env.user
        self.partners = {}
        self.products = {}
        self.bank = env['account.journal'].search(
            [('type', '=', 'bank'), ('company_id', '=', self.company.id)], limit=1
        )
        self.cash = env['account.journal'].search(
            [('type', '=', 'cash'), ('company_id', '=', self.company.id)], limit=1
        )

    def run(self):
        self._setup_company()
        self._enable_features()
        self._create_partners()
        self._create_pricelists()
        self._create_catalog()
        self._create_documents()
        self._create_reordering_rules()
        self._create_crm()

    # --- helpers -------------------------------------------------------------------------------

    def _days_ago(self, days):
        return fields.Date.today() - timedelta(days=days)

    def _datetime_days_ago(self, days):
        return fields.Datetime.now() - timedelta(days=days)

    def _validate_picking(self, pickings, days_ago):
        for picking in pickings.filtered(lambda p: p.state not in ('done', 'cancel')):
            picking.action_assign()
            for move in picking.move_ids:
                move.quantity = move.product_uom_qty
            picking.move_ids.picked = True
            result = picking.button_validate()
            if picking.state != 'done':
                raise UserError(f"Demo data: picking {picking.name} could not be validated: {result}")
            picking.date_done = self._datetime_days_ago(days_ago)

    def _pay(self, moves, days_ago, journal):
        self.env['account.payment.register'].with_context(
            active_model='account.move',
            active_ids=moves.ids,
        ).create(
            {
                'payment_date': self._days_ago(days_ago),
                'journal_id': journal.id,
            }
        )._create_payments()

    # --- setup ---------------------------------------------------------------------------------

    def _setup_company(self):
        self.company.write(
            {
                'name': 'Northgate Auto Parts',
                'street': '1200 Industrial Ave',
                'city': 'Springfield',
                'zip': '62701',
                'phone': '+1 555 0100',
                'email': 'info@northgate-parts.example',
                'website': 'northgate-parts.example',
                'logo': _logo(),
                # No SMS provider in the demo: skip the "send SMS to customer" popup on every delivery.
                'stock_text_confirmation': False,
            }
        )
        for lang, footer in QUOTE_FOOTER.items():
            self.company.with_context(lang=lang).quote_footer = footer
        # The warehouse was named after the company before it got renamed; operations show it ("My Company: Receipts").
        self.env.ref('stock.warehouse0').name = 'Main Warehouse'
        # wkhtmltopdf runs inside the Odoo container, where the server listens on 8069, not on the host port.
        self.env['ir.config_parameter'].set_param('report.url', 'http://localhost:8069')

    def _enable_features(self):
        self.env['res.config.settings'].create({'group_product_pricelist': True}).execute()
        self.env.ref('stock.route_warehouse0_mto').active = True

    def _create_partners(self):
        for key, values in PARTNERS.items():
            customer_term, vendor_term = PAYMENT_TERMS[key]
            values = dict(values, property_payment_term_id=self.env.ref(customer_term).id)
            if vendor_term:
                values['property_supplier_payment_term_id'] = self.env.ref(vendor_term).id
            self.partners[key] = self.env['res.partner'].create(values)
        for parent_key, name, function, phone in CONTACT_PERSONS:
            self.env['res.partner'].create(
                {
                    'name': name,
                    'function': function,
                    'phone': phone,
                    'parent_id': self.partners[parent_key].id,
                }
            )

    def _create_pricelists(self):
        Pricelist = self.env['product.pricelist']
        currency = self.company.currency_id
        retail = Pricelist.search([('currency_id', '=', currency.id)], limit=1) or Pricelist.create(
            {
                'currency_id': currency.id,
            }
        )
        retail.name = 'Retail'
        wholesale = Pricelist.create(
            {
                'name': 'Repair shops & fleets (−10%)',
                'currency_id': currency.id,
                'item_ids': [
                    Command.create(
                        {
                            'applied_on': '3_global',
                            'compute_price': 'percentage',
                            'percent_price': 10,
                        }
                    )
                ],
            }
        )
        for key in WHOLESALE:
            self.partners[key].property_product_pricelist = wholesale

    def _create_catalog(self):
        manufacturers = {name: self.env['autoparts.manufacturer'].create({'name': name}) for name in MANUFACTURERS}
        vehicles = {
            key: self.env['autoparts.vehicle'].create(
                {
                    'make': make,
                    'model': model,
                    'engine': engine,
                    'year_from': year_from,
                    'year_to': year_to,
                }
            )
            for key, (make, model, engine, year_from, year_to) in VEHICLES.items()
        }
        goods = self.env.ref('product.product_category_goods')
        categories = {
            name: self.env['product.category'].create({'name': name, 'parent_id': goods.id}) for name in CATEGORIES
        }
        mto_routes = self.env.ref('stock.route_warehouse0_mto') + self.env.ref('purchase_stock.route_warehouse0_buy')

        for key, spec in PRODUCTS.items():
            sellers = []
            for vendor in spec['vendors']:
                price = spec['cost'] * (LOCAL_DISCOUNT if vendor == 'local' else 1)
                sellers.append(
                    Command.create(
                        {
                            'partner_id': self.partners[vendor].id,
                            'price': round(price, 2),
                            'product_code': spec['code'],
                            'delay': VENDOR_LEAD_DAYS[vendor],
                        }
                    )
                )
            template = self.env['product.template'].create(
                {
                    'name': spec['name'],
                    'default_code': spec['code'],
                    'type': 'consu',
                    'is_storable': True,
                    'categ_id': categories[spec['categ']].id,
                    'manufacturer_id': manufacturers.get(spec['brand'], self.env['autoparts.manufacturer']).id,
                    'oem_number': spec.get('oem', False),
                    'cross_number_ids': [
                        Command.create({'brand': brand, 'number': number}) for brand, number in spec.get('cross', [])
                    ],
                    'vehicle_ids': [Command.set([vehicles[v].id for v in spec.get('vehicles', [])])],
                    'standard_price': spec['cost'],
                    'list_price': spec['price'],
                    'seller_ids': sellers,
                    'route_ids': [Command.set(mto_routes.ids)] if spec.get('mto') else [],
                    'sale_delay': VENDOR_LEAD_DAYS[spec['vendors'][0]] if spec.get('mto') else 0,
                }
            )
            template.update_field_translations('name', {'en_US': spec['name'], 'es_ES': spec['name_es']})
            self.products[key] = template.product_variant_id

        for key, (name_en, name_es, code, brand, categ, price, vendor) in ON_REQUEST_PARTS.items():
            template = self.env['product.template'].create(
                {
                    'name': name_en,
                    'default_code': code,
                    'type': 'consu',
                    'is_storable': True,
                    'categ_id': categories[categ].id,
                    'manufacturer_id': manufacturers[brand].id,
                    'vehicle_ids': [Command.set(vehicles['lancer'].ids)],
                    'standard_price': round(price * SUPPLIER_MARGIN, 2),
                    'list_price': price,
                    'seller_ids': [
                        Command.create(
                            {
                                'partner_id': self.partners[vendor].id,
                                'price': round(price * SUPPLIER_MARGIN, 2),
                                'product_code': code,
                                'delay': 1,
                            }
                        )
                    ],
                    'route_ids': [Command.set(mto_routes.ids)],
                    'sale_delay': 1,
                }
            )
            template.update_field_translations('name', {'en_US': name_en, 'es_ES': name_es})
            self.products[key] = template.product_variant_id
        self.lancer = vehicles['lancer']
        self.camry = vehicles['camry']

        self.products['delivery'] = self.env['product.product'].create(
            {
                'name': 'Local delivery',
                'type': 'service',
                'categ_id': self.env.ref('product.product_category_services').id,
                'list_price': 3.75,
                'purchase_ok': False,
            }
        )

    # --- documents -----------------------------------------------------------------------------

    def _purchase(self, vendor, lines, days_ago, confirm=True, receive=True, bill=None):
        partner = self.partners[vendor]
        order = self.env['purchase.order'].create(
            {
                'partner_id': partner.id,
                'payment_term_id': partner.property_supplier_payment_term_id.id,
                'user_id': self.admin.id,
                'date_order': self._datetime_days_ago(days_ago),
                'order_line': [
                    Command.create({'product_id': self.products[key].id, 'product_qty': qty}) for key, qty in lines
                ],
            }
        )
        if not confirm:
            return order
        order.button_confirm()
        order.date_approve = self._datetime_days_ago(days_ago)
        if receive:
            self._validate_picking(order.picking_ids, days_ago - 1)
        if bill:
            order.action_create_invoice()
            vendor_bill = order.invoice_ids
            vendor_bill.invoice_date = self._days_ago(days_ago - 1)
            vendor_bill.ref = f"BILL-{order.id:05d}"
            vendor_bill.action_post()
            if bill == 'paid':
                self._pay(vendor_bill, days_ago - 10, self.bank)
        return order

    def _sale(self, customer, lines, days_ago, confirm=True, deliver=True, invoice=None, journal=None, **values):
        order = self.env['sale.order'].create(
            {
                **values,
                'partner_id': self.partners[customer].id,
                'user_id': self.admin.id,
                'date_order': self._datetime_days_ago(days_ago),
                'order_line': [
                    Command.create({'product_id': self.products[key].id, 'product_uom_qty': qty}) for key, qty in lines
                ],
            }
        )
        if not confirm:
            return order
        order.action_confirm()
        order.date_order = self._datetime_days_ago(days_ago)
        if deliver:
            self._validate_picking(order.picking_ids, days_ago)
        if invoice:
            customer_invoice = order._create_invoices()
            customer_invoice.invoice_date = self._days_ago(days_ago)
            customer_invoice.action_post()
            if invoice[0] == 'paid':
                self._pay(customer_invoice, invoice[1], journal or self.bank)
        return order

    def _create_documents(self):
        # Executed in chronological order, so stock is available when deliveries are validated.
        self._purchase(
            'euro',
            [
                ('oil_filter_mann', 30),
                ('oil_filter_bosch', 10),
                ('air_filter_mann', 12),
                ('cabin_filter_bosch', 10),
                ('pads_trw_vag', 12),
                ('pads_brembo_vag', 4),
                ('disc_brembo_vag', 6),
                ('pads_bosch_focus', 6),
                ('shock_kyb_logan', 4),
                ('timing_kit_logan', 3),
                ('spark_bosch_vag', 16),
                ('oil_castrol', 30),
                ('antifreeze_vag', 20),
            ],
            days_ago=60,
            bill='paid',
        )
        self._purchase(
            'japan',
            [
                ('oil_filter_toyota', 30),
                ('spark_ngk', 40),
                ('oil_toyota', 20),
                ('oil_filter_hyundai', 20),
            ],
            days_ago=55,
            bill='paid',
        )

        overdue = self._sale(
            'taxi', [('oil_filter_toyota', 10), ('spark_ngk', 16), ('oil_toyota', 10)], days_ago=45, invoice=('posted',)
        )
        self._sale(
            'motor',
            [('pads_trw_vag', 4), ('oil_filter_mann', 6), ('air_filter_mann', 2), ('disc_brembo_vag', 2)],
            days_ago=20,
            invoice=('paid', 8),
        )
        self._sale(
            'james',
            [('shock_kyb_logan', 2), ('timing_kit_logan', 1)],
            days_ago=10,
            invoice=('paid', 10),
            journal=self.cash,
        )

        self._purchase('euro', [('pads_trw_vag', 8), ('oil_filter_mann', 10)], days_ago=12, bill='posted')

        self._sale(
            'garage',
            [('oil_castrol', 8), ('oil_filter_mann', 8), ('cabin_filter_bosch', 4)],
            days_ago=6,
            invoice=('posted',),
        )
        self._sale(
            'emily',
            [('oil_castrol', 1), ('oil_filter_bosch', 1), ('delivery', 1)],
            days_ago=1,
            invoice=('paid', 1),
            journal=self.cash,
        )

        # Make-to-order: confirming the sale creates a request for quotation to the supplier by itself.
        self._sale('michael', [('pads_toyota', 1), ('oil_filter_mann_hu', 1)], days_ago=2, deliver=False)

        self._purchase('local', [('oil_filter_mann', 20), ('pads_trw_vag', 10)], days_ago=3, receive=False)
        self._purchase('euro', [('disc_brembo_vag', 4), ('pads_brembo_vag', 4)], days_ago=0, confirm=False)

        self.garage_quote = self._sale(
            'garage', [('disc_brembo_vag', 2), ('pads_brembo_vag', 1)], days_ago=0, confirm=False
        )
        self._sale(
            'taxi', [('oil_filter_toyota', 20), ('spark_ngk', 24), ('oil_toyota', 20)], days_ago=1, confirm=False
        )

        self._sale(
            'diego', QUOTE_DIEGO, days_ago=3, confirm=False, vehicle_id=self.lancer.id, vin=LANCER_VIN
        ).action_quotation_sent()
        self._sale('james', QUOTE_JAMES, days_ago=1, confirm=False, vehicle_id=self.camry.id, vin=CAMRY_VIN)

        overdue.invoice_ids.activity_schedule(
            'mail.mail_activity_data_call',
            date_deadline=fields.Date.today(),
            summary='Remind CityLine Taxi about the overdue invoice',
            user_id=self.admin.id,
        )

    def _create_reordering_rules(self):
        warehouse = self.env['stock.warehouse'].search([('company_id', '=', self.company.id)], limit=1)
        for key, min_qty, max_qty in REORDERING_RULES:
            self.env['stock.warehouse.orderpoint'].create(
                {
                    'product_id': self.products[key].id,
                    'warehouse_id': warehouse.id,
                    'location_id': warehouse.lot_stock_id.id,
                    'product_min_qty': min_qty,
                    'product_max_qty': max_qty,
                    'trigger': 'manual',
                }
            )

    def _create_crm(self):
        Lead = self.env['crm.lead']
        taxi_deal = Lead.create(
            {
                'name': 'Annual fleet maintenance contract (40 cars)',
                'type': 'opportunity',
                'partner_id': self.partners['taxi'].id,
                'user_id': self.admin.id,
                'expected_revenue': 12000,
                'stage_id': self.env.ref('crm.stage_lead3').id,
                'date_deadline': self._days_ago(-14),
            }
        )
        taxi_deal.activity_schedule(
            'mail.mail_activity_data_call',
            date_deadline=self._days_ago(-1),
            summary='Agree on yearly prices for filters and spark plugs',
            user_id=self.admin.id,
        )
        garage_deal = Lead.create(
            {
                'name': 'Wholesale supply of VAG brakes',
                'type': 'opportunity',
                'partner_id': self.partners['garage'].id,
                'user_id': self.admin.id,
                'expected_revenue': 1500,
                'stage_id': self.env.ref('crm.stage_lead2').id,
            }
        )
        self.garage_quote.opportunity_id = garage_deal
        Lead.create(
            {
                'name': 'Fixit Garage: first contact',
                'type': 'opportunity',
                'contact_name': 'Daniel Cole',
                'phone': '+1 555 0151',
                'user_id': self.admin.id,
                'expected_revenue': 625,
                'stage_id': self.env.ref('crm.stage_lead1').id,
            }
        )
        Lead.create(
            {
                'name': 'Timing kit for Renault Logan',
                'type': 'opportunity',
                'partner_id': self.partners['emily'].id,
                'user_id': self.admin.id,
                'expected_revenue': 113,
                'stage_id': self.env.ref('crm.stage_lead1').id,
            }
        )
