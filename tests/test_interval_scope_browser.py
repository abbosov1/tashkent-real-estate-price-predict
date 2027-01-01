"""Paired offline native Chromium regression for model-specific nominal price range labels.
Uses the existing pinned app assets, fictional inputs and the synthetic Leaflet event boundary.
No new model inference benchmark, data collection, or change to model calculation.
"""
import hashlib
import json
import subprocess
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, expect

from test_location_browser import ROOT, WEB, ORIGIN, IDS, LEAFLET

BASELINE = "84d9b21a09acf39085dbeb668ef4061bf21902d1"
OLD_BLOB = "de8195b7e12b424e187958526bd076322ae00381"
LABEL = "Local CatBoost historical mixed-property test · nominal 90% coverage"
NOTE = ("The selected model estimates these ranges from historical asking prices. "
        "The percentages are target coverage levels, not probabilities for this apartment "
        "or guarantees of current coverage.")


def run(browser, html, candidate, mobile=False, available=True):
    page = browser.new_page(viewport={"width": 390, "height": 844} if mobile else None)
    errors, blocked = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    bundle = (WEB / "tashkent_bundle.json").read_bytes()
    if not available:
        missing = json.loads(bundle)
        missing.pop("browser_catboost")
        bundle = json.dumps(missing).encode()
    assets = {
        "index.html": (html, "text/html; charset=utf-8"),
        "tashkent_bundle.json": (bundle, "application/json"),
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
        content, mime = assets[path]
        return r.fulfill(status=200, content_type=mime, body=content)

    page.route("**/*", route)
    interval = page.locator("#valuation-interval")
    note = page.locator("#interval-scope-note")
    metric = page.locator("#stats-row .stat").nth(2)
    model_picker = page.locator("#estimate-model")
    records = {}

    def record():
        return {
            "outputs": [page.locator("#" + i).text_content() for i in IDS],
            "factors": page.locator("#factors").inner_html(),
            "fx": page.locator("#fx-provenance").text_content(),
            "fx_hidden": page.locator("#fx-provenance").is_hidden(),
            "location": page.locator("#location-provenance").text_content(),
            "distance": page.locator("#dist-km-label").text_content(),
            "interval_visible": interval.is_visible(),
            "scope_visible": page.locator("#property-scope-status").is_visible(),
        }

    def check_labels(model):
        expect(interval).to_be_visible()
        expect(metric.locator(".v")).to_have_text("88.98%")
        foot = page.locator("#model-footnote")
        expect(foot).to_contain_text("CatBoost v1.1.0" if model == "catboost" else "separate log-price Ridge")
        if candidate:
            expect(interval.locator("b")).to_have_text(["Nominal 80% range:", "Nominal 90% range:"])
            expect(metric.locator(".k")).to_have_text(LABEL)
            expect(note).to_have_text(NOTE)
            expect(note).to_be_visible()
            expect(interval).to_have_accessible_name("Estimated price ranges")
            expect(interval).to_have_accessible_description(NOTE)
            expect(interval.locator(".int-bar")).to_have_attribute("aria-hidden", "true")
            if mobile:
                for loc in (note, metric, interval):
                    box = loc.bounding_box()
                    assert box and box["x"] >= 0 and box["x"] + box["width"] <= 390, box
        else:
            expect(interval.locator("b")).to_have_text(["80% Conformal Interval:", "90% Conformal Interval:"])
            expect(metric.locator(".k")).to_have_text("Local 90% Conformal Cov.")
            expect(note).to_have_count(0)
            # Actual baseline defect: the caveat disappears on default Ridge or switching back.
            if model == "ridge":
                expect(foot).not_to_contain_text("Current coverage is not guaranteed")
            else:
                expect(foot).to_contain_text("Current coverage is not guaranteed")

    def check_invalid():
        assert record()["outputs"] == ["—"] * len(IDS)
        assert record()["factors"] == "" and record()["fx"] == ""
        expect(interval).to_be_hidden()
        expect(page.locator("#property-scope-status")).to_be_visible()
        if candidate:
            expect(note).to_be_hidden()

    try:
        page.goto(ORIGIN, wait_until="networkidle")
        expect(model_picker).to_have_value("ridge")
        expect(page.locator("#model-availability")).to_contain_text(
            "Optional CatBoost is available" if available else "Optional CatBoost is unavailable")
        # The native option has a disabled DOM property; Playwright's generic
        # enabled/disabled assertion does not recognize OPTION in this browser.
        assert page.locator("#catboost-option").evaluate("(option) => option.disabled") == (not available)
        assert page.evaluate("BUNDLE.champion_metrics.uncertainty.test_coverage_90_pct") == 88.98
        if candidate and available and not mobile:
            print("CHAMPION_METRIC_KEYS", page.evaluate("Object.keys(BUNDLE.champion_metrics)"),
                  "UNCERTAINTY_KEYS", page.evaluate("Object.keys(BUNDLE.champion_metrics.uncertainty)"))
        check_labels("ridge")
        page.locator("#area").fill("63")
        page.locator("#rooms").fill("3")
        page.locator("#floor").fill("3")
        page.locator("#total_floors").fill("9")
        page.locator("#building_type").select_option("Secondary")
        page.locator("#condition").select_option("Cosmetic / Good")
        for district in sorted(page.evaluate("Object.keys(BUNDLE.districts)")):
            page.locator("#district").select_option(district)
            model_picker.select_option("ridge")
            check_labels("ridge")
            ridge = record()
            assert ridge["factors"] and ridge["outputs"][0].startswith("$")
            records[district] = {"ridge": ridge}
            if available:
                model_picker.select_option("catboost")
                check_labels("catboost")
                cat = record()
                assert not cat["factors"] and cat["outputs"][0].startswith("$")
                records[district]["catboost"] = cat
                model_picker.select_option("ridge")
                check_labels("ridge")
                assert record() == ridge
                records[district]["ridge_again"] = record()
        page.locator("#district").select_option("Chilonzor")
        for model in (("ridge", "catboost") if available else ("ridge",)):
            model_picker.select_option(model)
            check_labels(model)
            valid = record()
            for prop in ("House", "Townhouse"):
                page.locator("#property_type").select_option(prop)
                check_invalid()
                page.locator("#property_type").select_option("Apartment")
                check_labels(model)
                assert record() == valid
            page.locator("#rooms").fill("0")
            check_invalid()
            page.locator("#rooms").fill("3")
            check_labels(model)
            assert record() == valid
        if not available:
            # A forced programmatic selection is not a silent Ridge result.
            page.evaluate("document.getElementById('estimate-model').value='catboost'; predict()")
            check_invalid()
            expect(page.locator("#property-scope-status")).to_contain_text("Select Ridge")
            model_picker.select_option("ridge")
            check_labels("ridge")
            assert record() == records["Chilonzor"]["ridge"]
        assert not errors, errors
        assert all(urlparse(u).hostname == "unpkg.com" for u in blocked), blocked
        return records
    finally:
        page.close()


if __name__ == "__main__":
    old = subprocess.check_output(["git", "show", BASELINE + ":webapp/index.html"], cwd=ROOT)
    assert hashlib.sha1(b"blob " + str(len(old)).encode() + b"\0" + old).hexdigest() == OLD_BLOB
    new = (WEB / "index.html").read_bytes()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        old_records = run(browser, old, False)
        new_records = run(browser, new, True)
        assert old_records == new_records
        assert run(browser, new, True, mobile=True) == old_records
        assert run(browser, old, False, available=False) == run(browser, new, True, available=False)
        assert len(new_records) == 12 and sum(map(len, new_records.values())) == 36
        browser.close()
    print(json.dumps({"baseline_label_and_disappearing_ridge_caveat_reproduced": True,
                      "paired_valid_model_selections_per_arm": 36,
                      "identical_estimates_ranges_factors_fx_location": True,
                      "both_models_nominal_accessible_caveat": True,
                      "historical_catboost_metric_distinct_from_ridge": True,
                      "house_townhouse_invalid_controls": True,
                      "unavailable_catboost_no_silent_fallback": True,
                      "mobile_390px": True, "external_requests_blocked": True}))
