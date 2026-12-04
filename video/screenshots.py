# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright"]
# ///
"""Save the README screenshots from the demo database. Run on fresh demo data (`make init && make up`)."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from playwright.async_api import Page, async_playwright

BASE_URL = "http://localhost:8072"
LOGIN = "admin"
PASSWORD = "admin"
VIEWPORT = {"width": 1440, "height": 900}
OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "images"


async def rpc(page: Page, model: str, method: str, args: list, kwargs: dict | None = None) -> object:
    return await page.evaluate(
        """async ([model, method, args, kwargs]) => {
            const response = await fetch(`/web/dataset/call_kw/${model}/${method}`, {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({jsonrpc: "2.0", method: "call", params: {model, method, args, kwargs}}),
            });
            const body = await response.json();
            if (body.error) throw new Error(JSON.stringify(body.error));
            return body.result;
        }""",
        [model, method, args, kwargs or {}],
    )


async def record_id(page: Page, model: str, domain: list) -> int:
    ids = await rpc(page, model, "search", [domain], {"limit": 1})
    assert ids, (model, domain)
    return ids[0]


async def settle(page: Page) -> None:
    # Odoo keeps a long-polling request open, so "networkidle" never comes.
    await page.wait_for_load_state("load")
    await page.wait_for_timeout(1200)


async def open_form(page: Page, path: str, res_id: int) -> None:
    await page.goto(f"{BASE_URL}/odoo/{path}/{res_id}")
    await page.locator(".o_form_view").first.wait_for()
    await settle(page)


async def product_search(page: Page, out: Path) -> None:
    await page.goto(f"{BASE_URL}/odoo/action-stock.product_template_action_product?view_type=list")
    search = page.locator(".o_searchview_input")
    await search.fill("5k0698151")
    await page.get_by_text("Search Part Number for").click()
    await page.locator(".o_data_row").first.wait_for()
    await settle(page)
    await page.screenshot(path=out / "product-search.png")


async def product_auto_part_tab(page: Page, out: Path) -> None:
    await open_form(
        page, "product.template", await record_id(page, "product.template", [("default_code", "=", "GDB1550")])
    )
    await page.locator(".o_notebook .nav-link", has_text="Auto Part").click()
    await settle(page)
    await page.screenshot(path=out / "product-auto-part-tab.png")


async def vehicle_fitment(page: Page, out: Path) -> None:
    await open_form(
        page, "autoparts.vehicle", await record_id(page, "autoparts.vehicle", [("model", "=", "Octavia A7")])
    )
    await page.screenshot(path=out / "vehicle-fitment.png")


async def quotes(page: Page, out: Path) -> None:
    james = await record_id(page, "sale.order", [("partner_id.name", "=", "James Carter"), ("vin", "!=", False)])
    diego = await record_id(page, "sale.order", [("partner_id.name", "=", "Diego Hernández"), ("vin", "!=", False)])
    await open_form(page, "action-sale.action_quotations_with_onboarding", james)
    await page.screenshot(path=out / "quote-form.png")
    for res_id, name in ((james, "quote-print-en.png"), (diego, "quote-print-es.png")):
        await page.goto(f"{BASE_URL}/report/html/autoparts_sale.report_quote_compact/{res_id}")
        await settle(page)
        await page.screenshot(path=out / name, full_page=True)


async def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(channel="chrome", headless=True)
        context = await browser.new_context(viewport=VIEWPORT, device_scale_factor=2, locale="en-US")
        page = await context.new_page()
        await page.goto(f"{BASE_URL}/web/login")
        await page.fill("input[name=login]", LOGIN)
        await page.fill("input[name=password]", PASSWORD)
        await page.click("button[type=submit]")
        await page.wait_for_url("**/odoo**")
        for shot in (product_search, product_auto_part_tab, vehicle_fitment, quotes):
            await shot(page, out)
        await browser.close()
    print("\n".join(sorted(str(p) for p in out.glob("*.png"))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    asyncio.run(main(parser.parse_args().output))
