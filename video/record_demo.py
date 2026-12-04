# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright"]
# ///
"""Record the walkthrough: new customer → quote by vehicle → supplier order → delivery → invoice and payment.

Run against a freshly seeded database (`make init && make up`). Needs macOS (Quick Look renders the printed
PDF), Google Chrome and ffmpeg.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import math
import subprocess
import tempfile
import time
from collections.abc import Awaitable, Callable
from pathlib import Path

from playwright.async_api import CDPSession, Locator, Page, async_playwright

BASE_URL = "http://localhost:8072"
LOGIN = "admin"
PASSWORD = "admin"
VIEWPORT = {"width": 1280, "height": 720}
# 1920x1080 frames, with the UI large enough to read on a phone.
SCALE = 1.5
FPS = 30
OUTPUT = Path(__file__).with_name("odoo-auto-parts-demo.mp4")

CUSTOMER_NAME = "Ryan Mitchell"
CUSTOMER_PHONE = "+1 555 0142"
CUSTOMER_EMAIL = "ryan.mitchell@example.com"
VIN = "WF05XXGCC5HR12345"
# Ford's OEM number of the Bosch brake pads, typed the way it is read off a parts catalog.
PADS_OEM = "1360300"

OVERLAY_JS = r"""
(() => {
  if (window.demo) return;
  const CSS = `
    #demo-cursor { position: fixed; left: 0; top: 0; width: 28px; height: 28px; z-index: 2147483647;
      pointer-events: none; transform: translate(-200px, -200px); }
    #demo-cursor svg { width: 28px; height: 28px; filter: drop-shadow(0 2px 3px rgba(0, 0, 0, .4)); }
    .demo-ripple { position: fixed; width: 46px; height: 46px; margin: -23px 0 0 -23px; border-radius: 50%;
      border: 3px solid #f97316; z-index: 2147483646; pointer-events: none;
      animation: demo-ripple .55s ease-out forwards; }
    @keyframes demo-ripple { from { transform: scale(.3); opacity: 1; } to { transform: scale(1.5); opacity: 0; } }
    #demo-caption { position: fixed; left: 50%; bottom: 26px; max-width: 86vw; display: none;
      align-items: center; gap: 16px; padding: 12px 24px 12px 12px; border-radius: 16px;
      background: rgba(15, 23, 42, .93); color: #fff; box-shadow: 0 12px 32px rgba(15, 23, 42, .35);
      font: 600 21px/1.3 system-ui, -apple-system, sans-serif; z-index: 2147483645; pointer-events: none;
      transform: translateX(-50%); }
    #demo-caption.on { display: flex; animation: demo-in .4s ease-out both; }
    @keyframes demo-in { from { opacity: 0; transform: translate(-50%, 16px); } to { opacity: 1; transform: translate(-50%, 0); } }
    #demo-caption .step { flex: none; min-width: 40px; height: 40px; padding: 0 10px; border-radius: 11px;
      display: grid; place-items: center; background: #f97316; color: #0f172a; font-weight: 800; }
    #demo-caption small { display: block; margin-top: 2px; font-weight: 400; font-size: 16px; color: #cbd5e1; }
    #demo-card { position: fixed; inset: 0; z-index: 2147483646; display: none; place-content: center; gap: 26px;
      padding: 0 8vw; text-align: center; color: #fff; pointer-events: none;
      font-family: system-ui, -apple-system, sans-serif;
      background: radial-gradient(circle at 20% 15%, #1e3a5f 0, transparent 55%),
                  radial-gradient(circle at 85% 90%, #7c2d12 0, transparent 50%), #0f172a; }
    #demo-card.on { display: grid; animation: demo-fade .5s ease-out both; }
    #demo-paper { position: fixed; inset: 0; z-index: 2147483644; display: none; justify-items: center;
      align-items: start; padding-top: 26px; background: rgba(15, 23, 42, .55); pointer-events: none; }
    #demo-paper.on { display: grid; animation: demo-fade .35s ease-out both; }
    #demo-paper div { width: 860px; height: 590px; overflow: hidden; border-radius: 6px; background: #fff;
      box-shadow: 0 30px 80px rgba(0, 0, 0, .45); animation: demo-rise .55s cubic-bezier(.2, .8, .2, 1) both; }
    #demo-paper img { display: block; width: 100%; }
    @keyframes demo-rise { from { opacity: 0; transform: translateY(48px) scale(.97); } to { opacity: 1; transform: none; } }
    @keyframes demo-fade { from { opacity: 0; } to { opacity: 1; } }
    #demo-card h1 { margin: 0; color: #fff; font-size: 56px; font-weight: 800; letter-spacing: -.02em; }
    #demo-card h1 em { font-style: normal; color: #f97316; }
    #demo-card p { margin: 0; font-size: 24px; color: #cbd5e1; }
    #demo-card ol { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; margin: 8px 0 0;
      padding: 0; list-style: none; }
    #demo-card li { padding: 10px 18px; border: 1px solid rgba(255, 255, 255, .18); border-radius: 999px;
      background: rgba(255, 255, 255, .06); font-size: 19px; font-weight: 600; }
    #demo-card li::before { content: counter(list-item) "  "; color: #f97316; font-weight: 800; }
  `;
  const ARROW = '<svg viewBox="0 0 24 24"><path d="M4 2.5l15.5 10-7 1.5 4.2 7.3-2.9 1.6-4.1-7.4L4 20.5z" '
    + 'fill="#fff" stroke="#0f172a" stroke-width="1.6" stroke-linejoin="round"/></svg>';
  const make = (tag, id) => { const node = document.createElement(tag); node.id = id; return node; };
  let cursor, caption, card, paper;
  function install() {
    if (cursor) return;
    const style = document.createElement('style');
    style.textContent = CSS;
    cursor = make('div', 'demo-cursor');
    cursor.innerHTML = ARROW;
    caption = make('div', 'demo-caption');
    card = make('div', 'demo-card');
    paper = make('div', 'demo-paper');
    // Attached to <html>, so that the web client re-rendering <body> can't remove them.
    document.documentElement.append(style, cursor, caption, card, paper);
    document.addEventListener('mousemove', (e) => demo.cursor(e.clientX, e.clientY), true);
  }
  const text = (tag, value) => { const node = document.createElement(tag); node.textContent = value; return node; };
  window.demo = {
    cursor(x, y) { install(); cursor.style.transform = `translate(${x - 4}px, ${y - 3}px)`; },
    ripple(x, y) {
      install();
      const ring = document.createElement('div');
      ring.className = 'demo-ripple';
      ring.style.left = `${x}px`;
      ring.style.top = `${y}px`;
      document.documentElement.append(ring);
      setTimeout(() => ring.remove(), 700);
    },
    caption(step, title, sub) {
      install();
      caption.classList.remove('on');
      caption.replaceChildren();
      if (!title) return;
      const body = text('div', title);
      if (sub) body.append(text('small', sub));
      caption.append(text('div', step), body);
      caption.firstChild.className = 'step';
      void caption.offsetWidth;
      caption.classList.add('on');
    },
    card(title, sub, steps) {
      install();
      cursor.style.visibility = title ? 'hidden' : '';
      card.replaceChildren();
      if (!title) { card.classList.remove('on'); return; }
      const heading = document.createElement('h1');
      heading.innerHTML = title;
      card.append(heading, text('p', sub));
      if (steps.length) {
        const list = document.createElement('ol');
        list.append(...steps.map((step) => text('li', step)));
        card.append(list);
      }
      card.classList.add('on');
    },
    paper(src) {
      install();
      paper.replaceChildren();
      if (!src) { paper.classList.remove('on'); return; }
      const sheet = document.createElement('div');
      const image = new Image();
      image.src = src;
      sheet.append(image);
      paper.append(sheet);
      paper.classList.add('on');
    },
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', install);
  else install();
})();
"""


class ScreenRecorder:
    """Collects Chrome screencast frames; Chrome only sends one when the page repaints."""

    def __init__(self, page: Page, frames_dir: Path) -> None:
        self.page = page
        self.frames_dir = frames_dir
        self.frames: list[tuple[Path, float]] = []
        self.ended_at = 0.0
        self.cdp: CDPSession | None = None
        self.recording = False

    async def start(self) -> None:
        self.cdp = await self.page.context.new_cdp_session(self.page)
        self.cdp.on("Page.screencastFrame", self._on_frame)
        self.recording = True
        width, height = int(VIEWPORT["width"] * SCALE), int(VIEWPORT["height"] * SCALE)
        await self.cdp.send(
            "Page.startScreencast",
            {
                "format": "jpeg",
                "quality": 92,
                "maxWidth": width,
                "maxHeight": height,
                "everyNthFrame": 1,
            },
        )

    def _on_frame(self, params: dict[str, object]) -> None:
        assert self.cdp
        if not self.recording:
            return
        path = self.frames_dir / f"{len(self.frames):06d}.jpg"
        path.write_bytes(base64.b64decode(str(params["data"])))
        self.frames.append((path, time.time()))
        asyncio.ensure_future(self.cdp.send("Page.screencastFrameAck", {"sessionId": params["sessionId"]}))

    async def stop(self) -> None:
        assert self.cdp
        self.recording = False
        self.ended_at = time.time()
        await self.cdp.send("Page.stopScreencast")

    def encode(self, output: Path) -> None:
        ends = [ts for _, ts in self.frames[1:]] + [self.ended_at]
        lines = [f"file '{path}'\nduration {end - ts:.4f}" for (path, ts), end in zip(self.frames, ends)]
        # The concat demuxer ignores the duration of the last entry unless the file is repeated.
        lines.append(f"file '{self.frames[-1][0]}'")
        playlist = self.frames_dir / "frames.txt"
        playlist.write_text("\n".join(lines))
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(playlist),
                "-vf",
                f"fps={FPS},format=yuv420p",
                "-c:v",
                "libx264",
                "-preset",
                "slow",
                "-crf",
                "20",
                "-movflags",
                "+faststart",
                str(output),
            ],
            check=True,
        )


class Demo:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.mouse = (VIEWPORT["width"] / 2, VIEWPORT["height"] / 2)
        self.current_caption: tuple[str, str, str] = ("", "", "")
        self.order_name = ""

    async def pause(self, seconds: float) -> None:
        await self.page.wait_for_timeout(seconds * 1000)

    async def caption(self, step: str, title: str, sub: str = "", read: float = 2.5) -> None:
        self.current_caption = (step, title, sub)
        await self.page.evaluate("([s, t, u]) => demo.caption(s, t, u)", list(self.current_caption))
        await self.pause(read)

    async def card(self, title: str, sub: str = "", steps: tuple[str, ...] = ()) -> None:
        await self.page.evaluate("([t, s, l]) => demo.card(t, s, l)", [title, sub, list(steps)])

    async def show_paper(self, src: str) -> None:
        await self.page.evaluate("(src) => demo.paper(src)", src)

    async def move_to(self, target: Locator) -> None:
        await target.scroll_into_view_if_needed()
        box = await target.bounding_box()
        assert box, target
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        x0, y0 = self.mouse
        steps = max(14, int(math.dist((x0, y0), (x, y)) / 16))
        for i in range(1, steps + 1):
            t = i / steps
            eased = t * t * (3 - 2 * t)
            await self.page.mouse.move(x0 + (x - x0) * eased, y0 + (y - y0) * eased)
            await asyncio.sleep(0.012)
        self.mouse = (x, y)

    async def click(self, target: Locator, after: float = 0.8) -> None:
        await target.wait_for(state="visible")
        await self.move_to(target)
        await self.pause(0.2)
        await self.page.evaluate("([x, y]) => demo.ripple(x, y)", list(self.mouse))
        await target.click()
        await self.pause(after)

    async def type_into(self, target: Locator, value: str) -> None:
        await self.click(target, after=0.2)
        await self.page.keyboard.type(value, delay=60)
        await self.pause(0.4)

    async def pick(self, target: Locator, query: str, option: str) -> None:
        await self.type_into(target, query)
        await self.pause(0.6)
        await self.click(self.page.locator(".o-autocomplete--dropdown-item", has_text=option).first)

    def field(self, name: str) -> Locator:
        return self.page.locator(f".o_form_view .o_field_widget[name={name}] input").first

    def button(self, name: str) -> Locator:
        """Odoo buttons are named after the method or action they run."""
        return self.page.locator(f".o_form_view button[name='{name}']:visible").first

    def dialog_button(self, name: str) -> Locator:
        return self.page.locator(f".modal-dialog button[name='{name}']:visible").first

    def breadcrumb(self, label: str) -> Locator:
        return self.page.locator(".o_breadcrumb .breadcrumb-item a", has_text=label).first

    async def rest(self) -> None:
        """Park the cursor on the document title: left on a button or status, it pops up a tooltip."""
        await self.move_to(self.page.locator(".o_form_view .oe_title").first)

    async def validate_picking(self) -> None:
        await self.page.locator(".o_form_view .o_field_widget[name=move_ids]").wait_for()
        await self.rest()
        await self.pause(1.5)
        validate = self.button("button_validate")
        await self.click(validate, after=0.5)
        await validate.wait_for(state="hidden")
        await self.rest()
        await self.pause(1.5)


def render_first_page(pdf: Path) -> str:
    """Headless Chrome has no PDF viewer, so Quick Look rasterizes the page into a data URL."""
    subprocess.run(["qlmanage", "-t", "-s", "2000", "-o", str(pdf.parent), str(pdf)], check=True, capture_output=True)
    png = pdf.with_name(f"{pdf.name}.png")
    return f"data:image/png;base64,{base64.b64encode(png.read_bytes()).decode()}"


async def fit_window(page: Page) -> None:
    """--window-size includes the browser frame; grow the window until the page itself gets VIEWPORT."""
    cdp = await page.context.new_cdp_session(page)
    window = await cdp.send("Browser.getWindowForTarget")
    inner_width, inner_height = await page.evaluate("[innerWidth, innerHeight]")
    bounds = window["bounds"]
    await cdp.send(
        "Browser.setWindowBounds",
        {
            "windowId": window["windowId"],
            "bounds": {
                "width": bounds["width"] + VIEWPORT["width"] - inner_width,
                "height": bounds["height"] + VIEWPORT["height"] - inner_height,
            },
        },
    )
    await cdp.detach()


async def scene_intro(demo: Demo) -> None:
    await demo.card(
        "Northgate Auto Parts on <em>Odoo</em>",
        "One order from start to finish",
        ("New customer", "Parts lookup", "Customer quote", "Supplier order", "Warehouse", "Invoice & payment"),
    )
    await demo.pause(5)
    await demo.card("")
    await demo.pause(0.5)


async def scene_customer(demo: Demo) -> None:
    page = demo.page
    await demo.caption("1", "A new customer walks in: create the contact", "Once: after that Odoo fills it in for you")
    await demo.click(page.get_by_role("button", name="New"))
    await demo.type_into(demo.field("name"), CUSTOMER_NAME)
    await demo.type_into(demo.field("phone"), CUSTOMER_PHONE)
    await demo.type_into(demo.field("email"), CUSTOMER_EMAIL)
    await demo.click(page.locator(".o_form_button_save"), after=1.5)


async def scene_quote(demo: Demo) -> None:
    page = demo.page
    await demo.caption(
        "2", "A new quote right from the customer", "The customer is already set: add the car and its VIN"
    )
    await demo.click(demo.button("sale.act_res_partner_2_sale_order"))
    await demo.click(page.get_by_role("button", name="New"))
    await demo.pick(demo.field("vehicle_id"), "Focus", "Ford Focus III")
    await demo.type_into(demo.field("vin"), VIN)
    await demo.pause(1)


async def scene_catalog(demo: Demo) -> None:
    page = demo.page
    await demo.caption("3", "Parts by vehicle", "The catalog shows only what fits a Ford Focus III", read=1)
    await demo.click(page.get_by_role("button", name="Catalog"))
    await page.locator(".o_kanban_record").first.wait_for()
    await demo.pause(2.5)
    timing_kit = page.locator(".o_kanban_record", has_text="Timing belt kit with water pump")
    await demo.click(timing_kit.get_by_role("button", name="Add"))
    shock = page.locator(".o_kanban_record", has_text="Rear shock absorber")
    await demo.click(shock.get_by_role("button", name="Add"))
    await demo.click(shock.locator("button:has(.fa-plus)"), after=1.5)
    await demo.click(page.locator(".o-kanban-button-back"), after=1.5)


async def scene_part_number(demo: Demo) -> None:
    page = demo.page
    await demo.caption(
        "4", "Or by part number", "OEM or cross number, spaces or not: Odoo finds the part and its brand"
    )
    await demo.click(page.get_by_role("button", name="Add a product"))
    product = page.locator(
        ".o_selected_row .o_field_widget[name=product_template_id] input,"
        " .o_selected_row .o_field_widget[name=product_id] input"
    ).first
    await demo.pick(product, PADS_OEM, "0 986 494 160")
    await demo.pause(1)
    await demo.click(page.locator(".o_form_button_save"), after=1.5)
    demo.order_name = (await page.locator(".o_breadcrumb .active").inner_text()).strip()


async def scene_print(demo: Demo) -> None:
    page = demo.page
    await demo.caption(
        "5", "Print the customer quote", "Car, VIN, brands, lead times and total on one clean page", read=1.5
    )
    async with page.expect_download() as download_info:
        await demo.click(page.get_by_role("button", name="Print"), after=0)
    download = await download_info.value
    with tempfile.TemporaryDirectory() as folder:
        pdf = Path(folder) / "quote.pdf"
        await download.save_as(pdf)
        await demo.show_paper(render_first_page(pdf))
    await demo.pause(7)
    await demo.show_paper("")
    await demo.pause(0.5)


async def scene_supplier_order(demo: Demo) -> None:
    page = demo.page
    await demo.caption(
        "6",
        "The customer agrees: confirm the order",
        "Whatever is not in stock, Odoo orders from the supplier by itself",
    )
    await demo.click(demo.button("action_confirm"), after=1.5)
    await demo.click(demo.button("action_view_purchase_orders"), after=1)
    await page.locator(".o_form_view .o_field_widget[name=order_line]").wait_for()
    await demo.caption(
        "7", "The supplier order is already drafted", "Supplier, purchase prices, quantities: check and send", read=3
    )
    await demo.click(demo.button("button_confirm"), after=1.5)


async def scene_receipt(demo: Demo) -> None:
    await demo.caption("8", "The goods arrive: receive them", "One button, and stock levels update themselves")
    await demo.click(demo.button("action_view_picking"), after=1)
    await demo.validate_picking()


async def scene_delivery(demo: Demo) -> None:
    await demo.caption("9", "Hand the parts to the customer", "The pads were in stock, the rest just arrived")
    await demo.click(demo.breadcrumb(demo.order_name), after=1)
    await demo.click(demo.button("action_view_delivery"), after=1)
    await demo.validate_picking()


async def scene_invoice(demo: Demo) -> None:
    page = demo.page
    await demo.caption("10", "Invoice and payment", "The invoice is built from the order, the payment closes it")
    await demo.click(demo.breadcrumb(demo.order_name), after=1)
    await demo.click(page.locator(".o_form_view button#create_invoice:visible").first, after=1)
    await demo.click(demo.dialog_button("create_invoices"), after=1.5)
    await page.locator(".o_form_view .o_field_widget[name=invoice_line_ids]").wait_for()
    await demo.click(demo.button("action_post"), after=1.5)
    await demo.click(demo.button("action_register_payment"), after=1.5)
    await demo.click(demo.dialog_button("action_create_payments"), after=1)
    paid = page.locator(".o_form_view .ribbon", has_text="Paid")
    await paid.wait_for()
    await demo.move_to(paid)
    await demo.pause(3)


async def scene_outro(demo: Demo) -> None:
    await demo.caption("", "")
    await demo.card(
        "Everything in <em>one</em> system",
        "Customers and their cars, lookup by vehicle and part number, supplier orders, stock, invoices and payments",
    )
    await demo.pause(5)


SCENES: list[Callable[[Demo], Awaitable[None]]] = [
    scene_intro,
    scene_customer,
    scene_quote,
    scene_catalog,
    scene_part_number,
    scene_print,
    scene_supplier_order,
    scene_receipt,
    scene_delivery,
    scene_invoice,
    scene_outro,
]


async def record(output: Path, until: int, shots: Path | None) -> None:
    async with async_playwright() as playwright:
        # Emulated scale factors don't reach the screencast, which then captures at 1x; a real one does.
        browser = await playwright.chromium.launch(
            channel="chrome",
            headless=True,
            args=[
                f"--window-size={VIEWPORT['width']},{VIEWPORT['height']}",
                f"--force-device-scale-factor={SCALE}",
            ],
        )
        context = await browser.new_context(no_viewport=True, locale="en-US")
        await context.add_init_script(OVERLAY_JS)
        page = await context.new_page()
        await fit_window(page)
        await page.goto(f"{BASE_URL}/web/login")
        await page.fill("input[name=login]", LOGIN)
        await page.fill("input[name=password]", PASSWORD)
        await page.click("button[type=submit]")
        await page.wait_for_url("**/odoo**")
        await page.goto(f"{BASE_URL}/odoo/contacts")
        await page.locator(".o_view_controller").first.wait_for()
        demo = Demo(page)
        with tempfile.TemporaryDirectory() as frames_dir:
            recorder = ScreenRecorder(page, Path(frames_dir))
            await recorder.start()
            starts: list[tuple[str, float]] = []
            for number, scene in enumerate(SCENES[:until]):
                starts.append((scene.__name__, time.time()))
                try:
                    await scene(demo)
                finally:
                    if shots:
                        await page.screenshot(path=shots / f"{number:02d}_{scene.__name__}.png")
            await recorder.stop()
            await browser.close()
            recorder.encode(output)
            # Scene start times in the video, for cutting clips such as the README GIF.
            origin = recorder.frames[0][1]
            for name, started in starts:
                print(f"{max(0.0, started - origin):7.1f}s  {name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--until", type=int, default=len(SCENES), help="record only the first N scenes")
    parser.add_argument("--shots", type=Path, help="save a screenshot after each scene into this folder")
    args = parser.parse_args()
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)
    asyncio.run(record(args.output, args.until, args.shots))
    print(args.output)


if __name__ == "__main__":
    main()
