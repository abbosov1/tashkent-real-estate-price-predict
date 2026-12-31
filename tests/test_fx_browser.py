"""Paired Chromium check of the existing USD models and bundled FX presentation.
Fictional apartment only; no live currency feed, network map or price-accuracy claim.
"""
import hashlib
import json
import subprocess
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, expect

from test_location_browser import ROOT, WEB, ORIGIN, IDS, LEAFLET

BASELINE = "34c81de60a82784a45ae477dd62b5a08a87921a7"
OLD_BLOB = "e97c60fa327bd0825a87fdcc886ac6b298292269"
RATE = {"usd_to_uzs": 12084.47, "official_date": "05.12.2026",
        "source": "Central Bank of Uzbekistan"}
NOTE = ("Approximate UZS conversion using a bundled reference dated 2026-12-05. "
        "Recorded source: Central Bank of Uzbekistan. Not a live exchange rate.")
INVALID = [
    None, {}, {**RATE, "usd_to_uzs": "12084.47"}, {**RATE, "usd_to_uzs": 0},
    {**RATE, "usd_to_uzs": -1}, {**RATE, "usd_to_uzs": 1.7976931348623157e308},
    {**RATE, "official_date": None}, {**RATE, "official_date": "31.04.2026"},
    {**RATE, "official_date": "29.02.2026"},
    {**RATE, "source": None}, {**RATE, "source": ""},
]


def run(browser, html, candidate, mobile=False):
    page = browser.new_page(viewport={"width": 390, "height": 844} if mobile else None)
    errors = []
    local_loaded = []
    blocked = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    assets = {
        "index.html": (html, "text/html; charset=utf-8"),
        "tashkent_bundle.json": ((WEB / "tashkent_bundle.json").read_bytes(), "application/json"),
        "estimate.mjs": ((WEB / "estimate.mjs").read_bytes(), "text/javascript"),
    }

    def route(r):
        url = r.request.url
        if url == "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js":
            return r.fulfill(status=200, content_type="text/javascript", body=LEAFLET)
        if not url.startswith(ORIGIN):
            blocked.append(url)
            return r.abort()
        path = urlparse(url).path.lstrip("/") or "index.html"
        if path == "favicon.ico":
            return r.fulfill(status=204, body="")
        assert path in assets, path
        local_loaded.append(path)
        contents, mime = assets[path]
        return r.fulfill(status=200, content_type=mime, body=contents)

    page.route("**/*", route)
    page.goto(ORIGIN, wait_until="networkidle")
    expect(page.locator("#model-availability")).to_contain_text("Optional CatBoost is available")
    assert page.evaluate("BUNDLE.exchange_rate") == RATE
    page.locator("#district").select_option("Chilonzor")
    page.locator("#area").fill("63")
    page.locator("#rooms").fill("3")
    page.locator("#floor").fill("3")
    page.locator("#total_floors").fill("9")
    page.locator("#building_type").select_option("Secondary")
    page.locator("#condition").select_option("Cosmetic / Good")
    note = page.locator("#fx-provenance")
    results = {}

    def record():
        return [page.locator("#" + i).text_content() for i in IDS]

    def usd_values(record):
        return [v for i, v in enumerate(record) if IDS[i] != "pred-uzs"]

    def refresh_fx(value):
        page.evaluate("value=>{BUNDLE.exchange_rate=value}", value)
        page.locator("#estimate-model").dispatch_event("change")

    def check_missing(base):
        result = record()
        assert usd_values(result) == usd_values(base), (result, base)
        assert result[1] == "— UZS"
        expect(note).to_be_visible()
        expect(note).to_contain_text("UZS conversion unavailable")
        expect(note).to_contain_text("USD estimate is independent")
        expect(page.locator("#valuation-interval")).to_be_visible()
        expect(page.locator("#property-scope-status")).to_be_hidden()

    try:
        for model in ("ridge", "catboost"):
            page.locator("#estimate-model").select_option(model)
            baseline = record()
            expect(page.locator("#valuation-interval")).to_be_visible()
            assert baseline[0].startswith("$") and "12,084.47 UZS" in baseline[1]
            if candidate:
                expect(note).to_have_text(NOTE)
                expect(note).to_be_visible()
                if mobile:
                    box = note.bounding_box()
                    assert box and box["x"] >= 0 and box["x"] + box["width"] <= 390
            else:
                assert note.count() == 0

            refresh_fx({**RATE, "usd_to_uzs": 12500})
            alternate = record()
            assert usd_values(alternate) == usd_values(baseline)
            assert alternate[1] != baseline[1] and "12,500 UZS" in alternate[1]
            if candidate:
                expect(note).to_have_text(NOTE)
                refresh_fx({**RATE, "official_date": "29.02.2024", "source": "Synthetic reference"})
                assert record() == baseline
                expect(note).to_contain_text("2024-02-29. Recorded source: Synthetic reference.")
                for bad in INVALID:
                    refresh_fx(bad)
                    check_missing(baseline)
                for expr in ("undefined", "NaN", "Infinity"):
                    page.evaluate("([ref,expr])=>{BUNDLE.exchange_rate={...ref,"
                                  "usd_to_uzs:expr==='undefined'?undefined:expr==='NaN'?NaN:Infinity}}", [RATE, expr])
                    page.locator("#estimate-model").dispatch_event("change")
                    check_missing(baseline)
                page.evaluate("delete BUNDLE.exchange_rate")
                page.locator("#estimate-model").dispatch_event("change")
                check_missing(baseline)
            refresh_fx(RATE)
            assert record() == baseline
            if candidate:
                expect(note).to_have_text(NOTE)

            page.evaluate("window.__map.fire('click',{latlng:{lat:41.43,lng:69.44}})")
            custom = record()
            assert custom[0] != baseline[0]
            expect(page.locator("#location-provenance")).to_contain_text("District membership is not verified")
            if candidate:
                expect(note).to_have_text(NOTE)
            page.locator("#reset-location").click()
            assert record() == baseline
            page.locator("#property_type").select_option("House")
            assert record() == ["—"] * len(IDS)
            if candidate:
                expect(note).to_be_hidden()
                assert note.text_content() == ""
            page.locator("#property_type").select_option("Apartment")
            assert record() == baseline
            if candidate:
                expect(note).to_have_text(NOTE)
            results[model] = {"base": baseline, "alternate": alternate, "custom": custom}

        assert not errors, errors
        assert {"index.html", "tashkent_bundle.json", "estimate.mjs"} <= set(local_loaded)
        assert all(urlparse(u).hostname == "unpkg.com" for u in blocked), blocked
        return results
    finally:
        page.close()


if __name__ == "__main__":
    old = subprocess.check_output(["git", "show", BASELINE + ":webapp/index.html"], cwd=ROOT)
    assert hashlib.sha1(b"blob " + str(len(old)).encode() + b"\0" + old).hexdigest() == OLD_BLOB
    new = (WEB / "index.html").read_bytes()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        before = run(browser, old, False)
        after = run(browser, new, True)
        assert before == after
        assert run(browser, new, True, mobile=True) == after
        browser.close()
    print(json.dumps({"paired_actual_models": after, "invalid_fx_cases_per_model": len(INVALID)+4,
                      "old_new_price_and_interval_text_identical": True,
                      "map_reset_and_house_gate_preserved": True, "mobile_390px_provenance": True,
                      "external_requests_blocked": True}, ensure_ascii=False))
