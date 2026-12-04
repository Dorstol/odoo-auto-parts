# Auto Parts for Odoo 19

Three Odoo 19 Community modules for an auto parts reseller: find any part by OEM, cross or internal
number, pick parts by vehicle, and send customers a clean one-page quote with the car and its VIN.

[![CI](https://github.com/Dorstol/odoo-auto-parts/actions/workflows/ci.yml/badge.svg)](https://github.com/Dorstol/odoo-auto-parts/actions/workflows/ci.yml)
![Odoo 19.0](https://img.shields.io/badge/Odoo-19.0%20Community-714B67)
![License: LGPL-3](https://img.shields.io/badge/license-LGPL--3-blue)

![A quote for a Ford Focus: parts picked by vehicle and by part number, then printed](docs/images/demo.gif)

The problem: parts are identified by numbers, not names. The same brake pads exist as an OEM number, a
dozen cross numbers from other brands and the shop's own reference, typed with or without spaces and
dashes. Customers ask for "pads for my 2015 Octavia" and expect a quote with their car and VIN on it.
Stock Odoo searches products by name and internal reference only, and its quotation is built for
generic goods.

## What it does

**`autoparts_base`**: the catalog features stock Odoo lacks.

- Product fields: manufacturer, OEM number, cross numbers (brand + number), fitting vehicles.
- Search by any part number from the product search box and from every product picker (sales, purchase,
  inventory lines): OEM, cross or internal reference, ignoring spaces, dashes, dots and case.
  Letters typed on a Cyrillic keyboard layout by mistake are read as their Latin look-alikes.
- Analogs on the product form: other products sharing an OEM or cross number, with their stock.
- Vehicle catalog (make, model, engine, years) with the list of fitting parts.
- The manufacturer is shown next to the product wherever it is picked: `[GDB1550] Front brake pads (TRW)`.

**`autoparts_sale`**: quotes the way parts shops send them.

- Vehicle and VIN on the quotation. The VIN is normalized and validated (17 characters, no I, O or Q)
  and searchable.
- The product catalog opened from a quotation is filtered to the quotation's vehicle.
- A "Customer Quote (by vehicle)" print: car and VIN header, line numbers, manufacturer, quantity,
  price, amount and lead time in days, totals, and a footer note set per company. No internal references.
- The document language is chosen per quote and defaults to the customer's language: product names,
  column titles and the footer follow it.

**`autoparts_demo`**: a believable business to click through, installed on a demo database only.

- Northgate Auto Parts (USD), 3 suppliers, 3 repair shops and fleets on a −10% pricelist with 30-day
  terms, 4 retail customers (one prefers Spanish).
- 44 parts from 24 manufacturers in 10 categories, 8 vehicles, reordering rules.
- Purchase history: paid orders, an unpaid vendor bill, an order in transit, a draft request for quotation.
- Sales history: paid orders, an overdue invoice with a reminder, a make-to-order sale that created its
  own supplier order, and two quotes by vehicle (one in English, one in Spanish).
- A CRM pipeline with four opportunities.

`samples/supplier_pricelist.xlsx` is a supplier price list whose columns match Odoo field names, for
showing the Excel import.

## Screenshots

| | |
|---|---|
| ![Search by part number](docs/images/product-search.png) | ![Auto Part tab](docs/images/product-auto-part-tab.png) |
| `5k0698151` typed without spaces finds both pads with OEM 5K0 698 151 | Cross numbers, fitting vehicles and analogs with stock |
| ![Vehicle with fitting parts](docs/images/vehicle-fitment.png) | ![Quotation with vehicle and VIN](docs/images/quote-form.png) |
| A vehicle and every part that fits it | Quotation with vehicle, VIN and document language |
| ![Printed quote in English](docs/images/quote-print-en.png) | ![Printed quote in Spanish](docs/images/quote-print-es.png) |
| The printed quote | The same layout for a Spanish-speaking customer |

## Quick start

Requires Docker and `make`.

```bash
cp .env.example .env   # set POSTGRES_PASSWORD
make init              # create the demo database (about a minute)
make up                # start Odoo
```

Open http://localhost:8072 and log in as `admin` / `admin`.

| Command            | What it does                                                                       |
|--------------------|------------------------------------------------------------------------------------|
| `make init`        | Recreate the `autoparts` database with demo data (drops existing data)             |
| `make up`          | Start Odoo on http://localhost:8072                                                |
| `make down`        | Stop Odoo                                                                          |
| `make logs`        | Follow the Odoo log                                                                |
| `make test`        | Run all module tests in throwaway databases                                        |
| `make lint`        | Ruff, plus the English-only check                                                  |
| `make pot`         | Regenerate the `.pot` translation templates (after `make test`)                    |
| `make screenshots` | Save the README screenshots into `docs/images/`                                    |
| `make video`       | Record the walkthrough into `video/odoo-auto-parts-demo.mp4`                       |
| `make gif`         | Cut `docs/images/demo.gif` from the video                                          |
| `make shell`       | Odoo Python shell on the demo database                                             |
| `make reset`       | Stop Odoo and delete all volumes                                                   |

## Demo walkthrough (about 15 minutes)

1. **The customer quote.** Sales › Quotations › S00010 (James Carter, Toyota Camry) › Print ›
   Customer Quote (by vehicle). Delete a line or change a price and print again: numbering and totals
   follow.
2. **The same quote in Spanish.** S00009 (Diego Hernández, Mitsubishi Lancer) has Document Language set
   to Spanish because the customer's is. Print it, then switch the language to English and print again.
3. **Find a part by number.** Inventory › Products, type `5k0698151` and choose "Search Part Number":
   TRW and Brembo pads with the same OEM number. Open the TRW pads › Auto Part tab: cross numbers,
   fitting vehicles, analogs with stock.
4. **Parts for a car.** Inventory › Configuration › Auto Parts › Vehicles › Skoda Octavia A7 lists every
   fitting part. In the product search, `Octavia` › "Search Fits Vehicles" does the same.
5. **Quote a repair shop.** Sales › New, customer Motorworks Service Center: the wholesale pricelist
   applies. Add a line by typing an OEM or cross number, or set a vehicle and open Catalog: it shows only
   parts that fit. Confirm.
6. **Ship and invoice.** Delivery smart button › Validate; back on the order › Create Invoice › Confirm › Print.
7. **Make-to-order.** Michael Turner's order › Purchase smart button: confirming the sale created the
   request for quotation to the supplier.
8. **What to buy.** Inventory › Operations › Replenishment: products below minimum with suggested quantities.
9. **Who owes money.** Invoicing › Customers › Invoices, filter Overdue: CityLine Taxi, with a reminder
   activity. Register the payment.
10. **What we owe suppliers.** Invoicing › Vendors › Bills: the unpaid bill from EuroLine Parts Distribution.
11. **Pipeline.** CRM: four opportunities by stage; the fleet contract has a call scheduled.
12. **Bring your Excel.** Inventory › Products › gear menu › Import records › `samples/supplier_pricelist.xlsx`:
    the columns map by themselves and 10 products are created.

The video (`make video`) covers a new customer with a Ford Focus from first contact to paid invoice in about
two minutes. `video/record_demo.py` drives the real UI with Playwright, so run it on a fresh database
(`make init && make up`); it needs macOS (Quick Look renders the printed PDF into the frame), Google Chrome,
ffmpeg and `uv`.

## How it works

- **One normalized, indexed field for all numbers.** `normalize_part_number()` strips everything but
  letters and digits, uppercases, and maps Cyrillic letters that look like Latin ones to Latin. A stored
  computed field, `part_numbers_index`, holds a product's internal reference, OEM and cross numbers in that
  form, space-padded (` GDB1550 5K0698151 0986494525 P85075 `). It has a PostgreSQL trigram index
  (`index='trigram'`), so substring search stays fast on large catalogs.
- **Search everywhere, not only in one view.** A searchable `Part Number` field on `product.template`
  turns a query into an `ilike` on that index. `product.product._search_display_name` is overridden to OR
  that domain into the default name search, so every many2one product picker in sales, purchase and
  inventory finds parts by number without touching their views.
- **Analogs by whole numbers.** Each normalized number is a token; products sharing any token are analogs.
  The space padding makes `' W712 '` match only that number, never `W71295`.
- **VIN on the quotation.** Normalized on create and write, validated against `[A-HJ-NPR-Z0-9]{17}`, and
  trigram-indexed for search.
- **Document language per quote.** `report_lang` defaults to the customer's language and can be changed on
  the order; the report renders with `t-lang`, so product names, headers and the translatable footer
  (`res.company.quote_footer`) follow it. Price and amount headers show the order's currency.

## Tests and CI

`make test` installs the modules into throwaway databases and runs their tests:

- `autoparts_base`: normalization, search by OEM, cross and unformatted internal numbers, display names,
  analogs, vehicles, translated field labels.
- `autoparts_sale`: VIN normalization and validation, the catalog filtered by vehicle, document language,
  report content (vehicle row, line numbering, lead time, hidden internal references, footer, currency in
  headers), the report in Spanish and Portuguese.
- `autoparts_demo`, in its own database: the company and currency, no Cyrillic in names, the demo VINs,
  the Spanish quote.

[GitHub Actions](.github/workflows/ci.yml) runs Ruff, the English-only check and both test runs in the
`odoo:19.0` image on every push and pull request.

## Translations

The modules are written in English and ship Spanish, Portuguese, Russian and Ukrainian translations
(`i18n/*.po`). The demo loads Spanish for its Spanish-speaking customer. `scripts/check_clean.sh` keeps
non-Latin text out of everything except translations and tests.

## Project layout

```
odoo/
  addons/
    autoparts_base/     catalog: part numbers, cross numbers, vehicles, search, analogs
    autoparts_sale/     vehicle and VIN on quotes, the customer quote report
    autoparts_demo/     demo company and history (post-init hook)
  config/odoo.conf
samples/                supplier price list for the Excel import
scripts/check_clean.sh  English-only check
video/                  walkthrough recorder and screenshot script (Playwright)
docs/images/            screenshots and GIF used here
```

## Not included

- Real parts catalogs (TecDoc and similar) and VIN decoding.
- Country-specific e-invoicing, fiscal receipts and bank statement import.
- Website or e-commerce.

Originally built for a small auto parts reseller that ran on spreadsheets; generalized for this portfolio.

## License

[LGPL-3](LICENSE).
