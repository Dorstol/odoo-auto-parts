# Upwork portfolio entry

Draft for the Upwork portfolio form. Check the field limits in the form before pasting: they change, and
the title and description below were written to fit the limits at the time (70 and about 600 characters).

## Project title

Odoo 19 Auto Parts Modules: Part-Number Search and Quotes by Vehicle

## Your role

Odoo Developer

## Project description

An auto parts reseller ran sales on spreadsheets: stock Odoo searches products by name, while their
customers ask by OEM or cross number and expect a quote with their car and VIN. I built three Odoo 19
modules: search by any part number from every product picker (spaces, dashes and case ignored, trigram
indexed), analogs by shared numbers, a vehicle catalog, and a one-page customer quote with vehicle, VIN and
lead times, printed in the customer's language. Result: quote, supplier order, stock and payment in one
system, shown end to end in a 2-minute video. Demo data, tests and GitHub Actions CI included.

## Skills and deliverables

Odoo, Odoo Development, Python, PostgreSQL, ERP Software

## Images (in this order)

1. `docs/images/demo.gif`: parts picked by vehicle and by part number, then the printed quote
2. `docs/images/product-search.png`: a part number typed without spaces finds both matching brake pads
3. `docs/images/product-auto-part-tab.png`: cross numbers, fitting vehicles and analogs with stock
4. `docs/images/vehicle-fitment.png`: a vehicle and every part that fits it
5. `docs/images/quote-form.png`: quotation with vehicle, VIN and document language
6. `docs/images/quote-print-en.png`: the printed customer quote
7. `docs/images/quote-print-es.png`: the same quote for a Spanish-speaking customer

## Links

- Code: https://github.com/Dorstol/odoo-auto-parts (private until published)
- Video: `video/odoo-auto-parts-demo.mp4` (`make video`), add the link once it is uploaded
