"""Offline Chromium regression: real page/model assets, synthetic Leaflet event boundary.
No tile requests, geocoding, uploaded addresses, or price accuracy claims.
"""
import hashlib
import json
from pathlib import Path
import subprocess
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "webapp"
BASELINE = "56d693a25353750d12c24989b49ff9a6fd0c049d"
OLD_SHA = "49a95b25a737760afea1b52245f1e9454f22a4a5"
IDS = ["pred-usd","pred-uzs","pred-ppsqm","dist-median","int-80","int-90"]
ORIGIN = "http://127.0.0.1:8768/"
LEAFLET = """(() => {
  const map={setView(){return this},on(kind,fn){this[kind]=fn;return this},
    panTo(p){this.center=p;return this},fire(kind,p){this[kind](p);return this}};
  const marker={setLatLng(p){this.point=p;return this},addTo(){this.visible=true;return this},
    remove(){this.visible=false;return this}};
  window.__map=map;window.__marker=marker;
  window.L={map:()=>map,tileLayer:()=>({on(){return this},addTo(){return this}}),
    circleMarker:()=>({bindPopup(){return this},addTo(){return this}}),
    marker:p=>marker.setLatLng(p)};
})();"""

def run(browser, html, candidate, with_map, mobile=False):
    page = browser.new_page(viewport={"width":390,"height":844} if mobile else None)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    assets = {
        "index.html": (html, "text/html; charset=utf-8"),
        "tashkent_bundle.json": ((WEB / "tashkent_bundle.json").read_bytes(), "application/json"),
        "estimate.mjs": ((WEB / "estimate.mjs").read_bytes(), "text/javascript"),
    }

    def route(r):
        url = r.request.url
        if url == "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" and with_map:
            return r.fulfill(status=200, content_type="text/javascript", body=LEAFLET)
        if not url.startswith(ORIGIN):
            return r.abort()
        path = urlparse(url).path.lstrip("/") or "index.html"
        if path == "favicon.ico": return r.fulfill(status=204, body="")
        assert path in assets, path
        contents, mime = assets[path]
        r.fulfill(status=200, content_type=mime, body=contents)

    page.route("**/*", route)
    try:
        page.goto(ORIGIN, wait_until="networkidle")
        expect(page.locator("#model-availability")).to_contain_text("Optional CatBoost is available")
        expect(page.locator("#district")).to_have_value("Yakkasaroy")
        expect(page.locator("#estimate-model")).to_have_value("ridge")
        if not with_map:
            expect(page.locator("#map")).to_contain_text("District estimates are still available")
        else:
            assert page.evaluate("window.__marker.point") == page.evaluate("[BUNDLE.districts.Yakkasaroy.lat,BUNDLE.districts.Yakkasaroy.lon]")
        if candidate:
            center = page.evaluate("[BUNDLE.districts.Yakkasaroy.lat,BUNDLE.districts.Yakkasaroy.lon].map(x=>x.toFixed(5)).join(', ')")
            expect(page.locator("#location-provenance")).to_contain_text(center)
            if mobile:
                for selector in ("#district","#location-provenance","#reset-location"):
                    loc=page.locator(selector)
                    expect(loc).to_be_visible()
                    box=loc.bounding_box()
                    assert box and box["x"]>=0 and box["x"]+box["width"]<=390,(selector,box)
        def result():
            return {
                "outputs": [page.locator("#"+x).inner_text() for x in IDS],
                "distance": page.locator("#dist-km-label").inner_text(),
                "district": page.locator("#district").input_value(),
                "model": page.locator("#estimate-model").input_value(),
                "factors": page.locator("#factors").inner_html(),
                "interval_visible": page.locator("#valuation-interval").is_visible(),
                "scope_visible": page.locator("#property-scope-status").is_visible(),
            }
        def location(custom=False, district="Yakkasaroy", invalid=False):
            if candidate:
                status = page.locator("#location-provenance")
                expect(status).to_contain_text("Selected district: "+district+".")
                expect(status).to_contain_text("Custom map pin" if custom else "Using selected district center")
                if custom:
                    expect(status).to_contain_text("District membership is not verified")
                if invalid:
                    expect(status).to_contain_text("estimate withheld")
                else:
                    expect(status).not_to_contain_text("estimate withheld")
                if custom:
                    expect(page.locator("#reset-location")).to_be_enabled()
                else:
                    expect(page.locator("#reset-location")).to_be_disabled()
        def click(lat, lon):
            # Exercise exact app listener through a deterministic map boundary;
            # seeded coordinates are fictional and not a polygon lookup.
            page.evaluate("([lat,lng])=>window.__map.fire('click',{latlng:{lat,lng}})", [lat,lon])
        def reset():
            if candidate:
                page.locator("#reset-location").click()
            else:
                page.locator("#district").dispatch_event("change")
        def check_invalid():
            assert result()["outputs"] == ["—"]*6
            assert not result()["interval_visible"] and result()["scope_visible"]
            assert not result()["factors"] and not result()["distance"]
        records = {}
        for model in ("ridge","catboost"):
            page.locator("#estimate-model").select_option(model)
            page.locator("#district").select_option("Yakkasaroy")
            location()
            center = result()
            assert center["outputs"][0].startswith("$") and center["interval_visible"]
            assert bool(center["factors"]) == (model == "ridge")
            values = {"center": center}
            if with_map:
                click(41.43,69.44)
                location(True)
                custom = result()
                assert custom["district"]=="Yakkasaroy"
                assert custom["outputs"][0] != center["outputs"][0]
                assert custom["outputs"][3] == center["outputs"][3]
                assert page.evaluate("window.__marker.point") == [41.43,69.44]
                if candidate:
                    expect(page.locator("#location-provenance")).to_contain_text("41.43000, 69.44000")
                else:
                    assert page.locator("#location-provenance").count()==0
                values["custom"] = custom
                reset();location()
                assert result() == center
                click(41.43,69.44)
                page.locator("#district").select_option("Chilonzor")
                location(district="Chilonzor")
                values["district"] = result()
                assert values["district"]["outputs"][3] != center["outputs"][3]
                assert page.evaluate("window.__marker.point") == page.evaluate("[BUNDLE.districts.Chilonzor.lat,BUNDLE.districts.Chilonzor.lon]")
                click(42,69.3)
                location(True,"Chilonzor",True);check_invalid()
                if candidate:assert page.evaluate("window.__marker.visible") is False
                values["invalid"] = result()
                reset();location(district="Chilonzor")
                assert result() == values["district"]
                if candidate:
                    assert page.evaluate("window.__marker.visible") is True
                page.evaluate("window.__map.fire('click',{latlng:{lat:NaN,lng:69.3}})")
                location(True,"Chilonzor",True);check_invalid()
                values["nonfinite"] = result()
                reset();assert result()==values["district"]
            else:
                page.locator("#district").select_option("Chilonzor")
                location(district="Chilonzor")
                values["district"]=result()
            page.locator("#property_type").select_option("House");check_invalid()
            page.locator("#property_type").select_option("Apartment")
            assert result()==values["district"]
            records[model] = values
        assert not errors,errors
        return records
    finally:
        page.close()

if __name__ == "__main__":
    old = subprocess.check_output(["git","show",BASELINE+":webapp/index.html"],cwd=ROOT)
    assert hashlib.sha1(b"blob "+str(len(old)).encode()+b"\0"+old).hexdigest()==OLD_SHA
    new = (WEB/"index.html").read_bytes()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        old_map = run(browser, old, False, True)
        new_map = run(browser, new, True, True)
        assert old_map == new_map, (old_map,new_map)
        old_no_map = run(browser, old, False, False)
        new_no_map = run(browser, new, True, False)
        assert old_no_map==new_no_map
        for model in ("ridge","catboost"):
            for field in ("center","district"):
                assert old_map[model][field]==old_no_map[model][field]
        mobile = run(browser, new, True, True, mobile=True)
        assert mobile == new_map
        browser.close()
    print(json.dumps({"actual_model_outputs_preserved":True,"map":new_map,"no_map":new_no_map,
      "synthetic_leaflet_event_boundary":True,"external_requests_blocked":True,"mobile_390px_controls_and_outputs":True},ensure_ascii=False))
