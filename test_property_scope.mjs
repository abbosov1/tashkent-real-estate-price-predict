import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

test('static Ridge abstains, clears stale price and intervals, and restores apartment parity', () => {
  const html = readFileSync(new URL('./webapp/index.html', import.meta.url), 'utf8');
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  const code = scripts.at(-1)[1].replace(/\binit\(\);\s*$/, '');
  const elements = new Map();
  const el = id => {
    if (!elements.has(id)) elements.set(id, {value: '', textContent: '', innerHTML: '', hidden: false});
    return elements.get(id);
  };
  const values = {
    area: '65', rooms: '2', floor: '4', total_floors: '9', district: 'Chilonzor',
    building_type: 'New building', property_type: 'Apartment', condition: 'Unknown',
  };
  for (const [id, value] of Object.entries(values)) el(id).value = value;
  const context = vm.createContext({document: {getElementById: el}});
  vm.runInContext(code, context);
  // Fixture numbers exercise the actual Ridge calculation only; not a model benchmark.
  vm.runInContext(`BUNDLE = {
    browser_model: {
      intercept: Math.log1p(100000),
      num_mean: {log_area: Math.log1p(65), rooms: 2, floor_ratio: 4/9, total_floors: 9, dist_km: 0},
      num_scale: {log_area: 1, rooms: 1, floor_ratio: 1, total_floors: 1, dist_km: 1},
      num_coefs: {log_area: 1, rooms: .1, floor_ratio: .01, total_floors: .01, dist_km: -.02},
      cat_coefs: {}, q80: .1, q90: .2
    },
    exchange_rate: {usd_to_uzs: 12000},
    districts: {Chilonzor: {median_ppsqm: 1500, count: 50}}
  }; predict();`, context);
  assert.equal(el('pred-usd').textContent, '$100,000');
  const apt = ['pred-usd', 'pred-uzs', 'pred-ppsqm', 'dist-median', 'int-80', 'int-90'].map(id => el(id).textContent);
  assert.ok(el('factors').innerHTML.includes('Floorplate Area'));
  for (const property of ['House', 'Townhouse']) {
    el('property_type').value = property;
    vm.runInContext('predict()', context);
    assert.equal(el('property-scope-status').hidden, false);
    assert.match(el('property-scope-status').textContent, /No reliable house or townhouse/);
    for (const id of ['pred-usd', 'pred-uzs', 'pred-ppsqm', 'dist-median', 'int-80', 'int-90']) {
      assert.equal(el(id).textContent, '—');
    }
    assert.equal(el('valuation-interval').hidden, true);
    assert.equal(el('factors').innerHTML, '');
  }
  el('property_type').value = 'Apartment';
  vm.runInContext('predict()', context);
  assert.equal(el('property-scope-status').hidden, true);
  assert.equal(el('valuation-interval').hidden, false);
  assert.deepEqual(['pred-usd', 'pred-uzs', 'pred-ppsqm', 'dist-median', 'int-80', 'int-90'].map(id => el(id).textContent), apt);
});
