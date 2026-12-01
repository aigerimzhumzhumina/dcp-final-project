"""Scraper for flip.kz books catalog (Playwright). Output: data/raw.json"""
import argparse
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

BASE_URL = "https://www.flip.kz/catalog?subsection=1&page={page}"
RAW_PATH = Path(__file__).resolve().parent.parent / "data" / "raw.json"

log = logging.getLogger("scraper")

EXTRACT_JS = """
() => [...document.querySelectorAll('.new-product')].map(c => {
    const t = s => c.querySelector(s)?.innerText?.trim() ?? null;
    const a = c.querySelector('a.product');
    const prices = c.querySelectorAll('.price > span:not(.old)');
    const desc = [...c.querySelectorAll('.description span')].map(s => s.innerText.trim());
    return {
        url: a ? a.getAttribute('href') : null,
        title: t('.title'),
        price_raw: prices.length ? prices[0].innerText.trim() : null,
        old_price_raw: t('.price .old'),
        rating_raw: t('.reviews-short .round'),
        reviews_raw: t('.go-to-reviews'),
        labels: [...c.querySelectorAll('.produce-label')].map(l => l.innerText.trim()),
        binding_year_raw: desc[0] ?? null,
        publisher_raw: desc[1] ?? null,
        available_raw: c.querySelector('.product-data')?.dataset.available ?? null,
    };
})
"""


def scrape_page(page, page_no: int) -> list[dict]:
    url = BASE_URL.format(page=page_no)
    page.goto(url, wait_until="domcontentloaded", timeout=60_000)
    page.wait_for_selector(".new-product", timeout=30_000)

    prev = -1
    for _ in range(10):
        count = page.locator(".new-product").count()
        if count == prev:
            break
        prev = count
        page.mouse.wheel(0, 20_000)
        page.wait_for_timeout(800)

    items = page.evaluate(EXTRACT_JS)
    now = datetime.now(timezone.utc).isoformat()
    for it in items:
        it["page"] = page_no
        it["scraped_at"] = now
    log.info("page %s: %s cards", page_no, len(items))
    return items


def run(pages: int = 6, headless: bool = True, out: Path = RAW_PATH) -> int:
    out.parent.mkdir(parents=True, exist_ok=True)
    all_items: list[dict] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        ctx = browser.new_context(locale="ru-RU", viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        for n in range(1, pages + 1):
            try:
                all_items += scrape_page(page, n)
            except PWTimeout:
                log.warning("page %s: timeout, stopping", n)
                break
        browser.close()

    out.write_text(json.dumps(all_items, ensure_ascii=False, indent=2), encoding="utf-8")
    log.info("saved %s raw records to %s", len(all_items), out)
    return len(all_items)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=6)
    ap.add_argument("--headed", action="store_true", help="show the browser window")
    args = ap.parse_args()
    run(pages=args.pages, headless=not args.headed)