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

import { estimate } from './webapp/estimate.mjs';

const html = readFileSync(new URL('./webapp/index.html', import.meta.url),'utf8');
const bundle = JSON.parse(readFileSync(new URL('./webapp/tashkent_bundle.json', import.meta.url)));
const cities = JSON.parse(readFileSync(new URL('./webapp/report.json', import.meta.url)));
const script = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].at(-1)[1].replace(/\binit\(\);\s*$/, '');
const ids = ['pred-usd','pred-uzs','pred-ppsqm','dist-median','int-80','int-90'];
const setup = () => {
  const elements = new Map();
  const el = id => {
    if (!elements.has(id)) elements.set(id,{value:'',textContent:'',innerHTML:'',hidden:false});
    return elements.get(id);
  };
  const context = vm.createContext({document:{getElementById:el},bundle});
  vm.runInContext(script,context);
  vm.runInContext('BUNDLE = bundle;',context);
  const defaults = {area:'65',rooms:'2',floor:'4',total_floors:'9',district:'Chilonzor',
    building_type:'New building',property_type:'Apartment',condition:'Unknown'};
  const predict = (fields={},coords=null) => {
    const values = {...defaults,...fields};
    for (const [id,value] of Object.entries(values)) el(id).value=value;
    const loc = coords ?? [bundle.districts.Chilonzor.lat,bundle.districts.Chilonzor.lon];
    vm.runInContext(`currentLat=${loc[0]}; currentLon=${loc[1]}; predict();`,context);
    return ids.map(id => el(id).textContent);
  };
  return {el,predict};
};
const bad = [
  [{rooms:''},null], [{rooms:'2.5'},null], [{rooms:'0'},null], [{rooms:'11'},null],
  [{floor:''},null], [{floor:'10'},null], [{floor:'2.5'},null],
  [{total_floors:'0'},null], [{total_floors:'36'},null],
  [{area:'20',rooms:'4'},null], [{area:'301'},null],
  [{},[42,69.3]], [{},[41.3,70]], [{},[NaN,69.3]],
];
test('real browser Ridge refuses invalid inputs and clears all previous output',()=>{
  const {el,predict}=setup();
  const valid=predict();
  assert.match(valid[0],/^\$[\d,]+$/);
  let failures=[];
  for (const [fields,coords] of bad) {
    predict();
    try {
      const result=predict(fields,coords);
      assert.deepEqual(result,ids.map(()=> '—'));
      assert.equal(el('valuation-interval').hidden,true);
      assert.equal(el('factors').innerHTML,'');
      assert.equal(el('dist-km-label').textContent,'');
      assert.equal(el('property-scope-status').hidden,false);
      assert.ok(el('property-scope-status').textContent.length>0);
      assert.deepEqual(predict(),valid);
      assert.equal(el('valuation-interval').hidden,false);
      assert.equal(el('property-scope-status').hidden,true);
    } catch(e) { failures.push([fields,coords,String(e.message).split('\n')[0],el('pred-usd').textContent]); }
  }
  assert.deepEqual(failures,[]);
});
test('valid 65 m² apartment uses unchanged real Ridge formula in all 12 districts',()=>{
  const {el,predict}=setup();
  for (const [district,d] of Object.entries(bundle.districts)) {
    const actual=predict({district},[d.lat,d.lon]);
    const m=bundle.browser_model, rad=Math.PI/180, lat=41.311081, lon=69.279737;
    const a=Math.sin((d.lat-lat)*rad/2)**2+Math.cos(lat*rad)*Math.cos(d.lat*rad)*Math.sin((d.lon-lon)*rad/2)**2;
    const nums={log_area:Math.log1p(65),rooms:2,floor_ratio:4/9,total_floors:9,dist_km:2*6371*Math.asin(Math.sqrt(a))};
    let log=m.intercept;
    for (const [k,v] of Object.entries(nums)) log+=(v-m.num_mean[k])/m.num_scale[k]*m.num_coefs[k];
    for(const [k,v] of Object.entries({district,building_type:'New building',property_type:'Apartment',condition:'Unknown'})) log+=m.cat_coefs[k]?.[v]||0;
    const usd=v=>'$'+Math.round(v).toLocaleString('en-US'),price=Math.expm1(log),fx=bundle.exchange_rate.usd_to_uzs;
    assert.deepEqual(actual,[usd(price),Math.round(price*fx/1e6).toLocaleString('en-US')+' mln UZS  (1 USD = '+fx.toLocaleString('en-US')+' UZS)',usd(price/65)+' / m²',usd(d.median_ppsqm)+' / m² ('+d.count+' listings)',usd(Math.expm1(log-m.q80))+' – '+usd(Math.expm1(log+m.q80)),usd(Math.expm1(log-m.q90))+' – '+usd(Math.expm1(log+m.q90))]);
    assert.equal(el('property-scope-status').hidden,true);
  }
  // Existing backend rule rejects below 6 m²/room, not its exact boundary.
  assert.match(predict({area:'24',rooms:'4'})[0],/^\$[\d,]+$/);
});
test('city estimate respects existing apartment area per room sanity rule',()=>{
  for (const market of ['sale','rent']){
    const m=cities[market], c=m.cities.tashkent, p={sqm:'20',rooms:'4',floor:'4',floors:'9',market:market==='sale'?'secondary':'rent'};
    assert.equal(estimate(m,c,p),null);
    assert.ok(estimate(m,c,{...p,sqm:'24'}));
  }
});

test('national UI clears price and city comparison for invalid apartment in both markets',()=>{
  const app = readFileSync(new URL('./webapp/app.js', import.meta.url),'utf8');
  const render = app.slice(app.indexOf('function render(){'), app.indexOf('f.oninput=render'));
  const htmlById = new Map(), button = {};
  const f = {checkValidity:()=>true, fields:{}};
  const compare = {hidden:false,querySelector:()=>button};
  const ctx = vm.createContext({r:cities,f,compare,estimate,
    FormData: function(form) {return Object.entries(form.fields);},
    html:(id,value)=>htmlById.set(id,value), table:()=>'<table></table>',
    n:v=>String(v), esc:v=>String(v), usd:v=>'$'+Math.round(v), pct:v=>String(v),
    save:()=>{}, document:{querySelectorAll:()=>[]}});
  vm.runInContext(render,ctx);
  for(const market of ['secondary','rent']) {
    f.fields={city:'tashkent',sqm:'65',rooms:'2',floor:'4',floors:'9',market,asking:''};
    vm.runInContext('render()',ctx);
    assert.equal(compare.hidden,false);
    assert.match(htmlById.get('#out'),/<strong class="big stat">\$\d+<\/strong>/);
    Object.assign(f.fields,{sqm:'20',rooms:'4'});
    vm.runInContext('render()',ctx);
    assert.equal(compare.hidden,true);
    assert.match(htmlById.get('#out'),/kamida 6 m²/);
    assert.doesNotMatch(htmlById.get('#out'),/\$\d/);
    f.fields.sqm='24';
    vm.runInContext('render()',ctx);
    assert.equal(compare.hidden,false);
    assert.match(htmlById.get('#out'),/<strong class="big stat">\$\d+<\/strong>/);
  }
});

// Native CatBoost/HGB learned-only export: fixed synthetic inputs, not real listing labels.
import { loadBrowserCatBoost } from './webapp/estimate.mjs';
import { webcrypto } from 'node:crypto';
if(!globalThis.crypto)Object.defineProperty(globalThis,'crypto',{value:webcrypto});
const nativeFixtures = JSON.parse(readFileSync(new URL('./tests/fixtures/browser_catboost_parity.json',import.meta.url)));
const assertParity = (got,c) => {
  if(c.invalid){assert.equal(got,null);return;}
  assert(got&&Number.isFinite(got.price));
  assert(Math.abs(got.price-c.price)<=.01&&Math.abs(got.price-c.price)/Math.abs(c.price)<=1e-6);
  if(c.spread!==undefined){assert(Number.isFinite(got.spread));assert(Math.abs(got.spread-c.spread)<=1e-10);}
  const v=got.intervals; const keys=['lower_90_usd','lower_80_usd','upper_80_usd','upper_90_usd'];
  assert(keys.every(k=>Number.isFinite(v[k])&&v[k]>0));
  assert(v.lower_90_usd<=v.lower_80_usd&&v.lower_80_usd<=got.price&&got.price<=v.upper_80_usd&&v.upper_80_usd<=v.upper_90_usd);
  if(c.intervals)for(const k of keys){const e=Math.abs(v[k]-c.intervals[k]);assert(e<=.02&&e/Math.abs(c.intervals[k])<=1e-6);}
};
test('optional browser CatBoost point and its own conformal intervals match frozen native synthetic cases',async()=>{
  const {pointCases,intervalCases}=nativeFixtures;
  assert.equal(pointCases.filter(x=>!x.invalid).length,372);assert.equal(pointCases.filter(x=>x.invalid).length,12);
  assert.equal(intervalCases.filter(x=>!x.invalid).length,120);assert.equal(intervalCases.filter(x=>x.invalid).length,12);
  const predictCat=await loadBrowserCatBoost(bundle.browser_catboost);
  for(const c of [...pointCases,...intervalCases]) assertParity(predictCat(c.input),c);
});
test('CatBoost fails closed for unavailable or tampered learned payload',async()=>{
  for(const bad of [undefined,null,{...bundle.browser_catboost,model_version:'bogus'}])await assert.rejects(()=>loadBrowserCatBoost(bad));
  for(const mutate of [x=>x.spread.quantiles['90']+=.001,x=>x.point.leaf_values[0][0]+=1,x=>x.point.hashes.Apartment=0,x=>delete x.point.tree_depth]){
    const x=structuredClone(bundle.browser_catboost);mutate(x);await assert.rejects(()=>loadBrowserCatBoost(x));
  }
  assert.equal(typeof await loadBrowserCatBoost(bundle.browser_catboost),'function');
});
test('optional CatBoost UI switch preserves Ridge default, clears other factors and fails closed',async()=>{
  const predictCat=await loadBrowserCatBoost(bundle.browser_catboost);
  const c=nativeFixtures.intervalCases.find(x=>!x.invalid);
  const elements=new Map();
  const el=id=>{if(!elements.has(id))elements.set(id,{value:'',textContent:'',innerHTML:'',hidden:false});return elements.get(id)};
  for(const [k,v] of Object.entries(c.input))el(k).value=String(v);
  const context=vm.createContext({document:{getElementById:el},bundle,predictCat, input:c.input});
  vm.runInContext(script,context);
  vm.runInContext('BUNDLE=bundle; currentLat=input.latitude;currentLon=input.longitude;predict();',context);
  const ridge=ids.map(id=>el(id).textContent);
  assert.match(el('active-model').textContent,/Ridge/);
  assert.ok(el('factors').innerHTML.includes('Floorplate Area'));
  // Deliberately force selection before the loader is ready: no stale fallback.
  el('estimate-model').value='catboost';vm.runInContext('predict()',context);
  assert.deepEqual(ids.map(id=>el(id).textContent),ids.map(()=> '—'));
  assert.match(el('property-scope-status').textContent,/unavailable/);
  vm.runInContext('catboostPredictor=predictCat;predict();',context);
  assert.match(el('active-model').textContent,/CatBoost/);
  const usd=v=>'$'+Math.round(v).toLocaleString('en-US');
  assert.equal(el('pred-usd').textContent,usd(c.price));
  assert.equal(el('int-80').textContent,usd(c.intervals.lower_80_usd)+' – '+usd(c.intervals.upper_80_usd));
  assert.equal(el('int-90').textContent,usd(c.intervals.lower_90_usd)+' – '+usd(c.intervals.upper_90_usd));
  assert.equal(el('factors').innerHTML,'');
  assert.match(el('model-footnote').textContent,/not guaranteed/);
  for(const property of ['House','Townhouse']){
    el('property_type').value=property;vm.runInContext('predict()',context);
    assert.deepEqual(ids.map(id=>el(id).textContent),ids.map(()=> '—'));
    assert.equal(el('factors').innerHTML,'');
  }
  el('property_type').value='Apartment';el('rooms').value='0';vm.runInContext('predict()',context);
  assert.deepEqual(ids.map(id=>el(id).textContent),ids.map(()=> '—'));
  el('rooms').value=String(c.input.rooms);
  vm.runInContext("catboostPredictor=()=>{throw Error('test-only failure')};predict()",context);
  assert.deepEqual(ids.map(id=>el(id).textContent),ids.map(()=> '—'));
  assert.match(el('property-scope-status').textContent,/Select Ridge/);
  el('estimate-model').value='ridge';vm.runInContext('predict()',context);
  assert.deepEqual(ids.map(id=>el(id).textContent),ridge);
  assert.ok(el('factors').innerHTML.includes('Floorplate Area'));
});

test('both apartment models keep USD estimates independent of the guarded bundled FX conversion',async()=>{
  const localBundle=structuredClone(bundle);
  const predictCat=await loadBrowserCatBoost(localBundle.browser_catboost);
  const elements=new Map();
  const el=id=>{if(!elements.has(id))elements.set(id,{value:'',textContent:'',innerHTML:'',hidden:false});return elements.get(id)};
  const fields={area:'63',rooms:'3',floor:'3',total_floors:'9',district:'Chilonzor',
    building_type:'Secondary',property_type:'Apartment',condition:'Cosmetic / Good'};
  for(const [k,v] of Object.entries(fields))el(k).value=v;
  const context=vm.createContext({document:{getElementById:el},localBundle,predictCat});
  vm.runInContext(script,context);
  vm.runInContext('BUNDLE=localBundle; catboostPredictor=predictCat; currentLat=BUNDLE.districts.Chilonzor.lat;currentLon=BUNDLE.districts.Chilonzor.lon;',context);
  const ref=localBundle.exchange_rate;
  assert.deepEqual(ref,{usd_to_uzs:12084.47,official_date:'05.12.2026',source:'Central Bank of Uzbekistan'});
  const snapshot=()=>({usdValues:ids.filter(id=>id!=='pred-uzs').map(id=>el(id).textContent),
    uzs:el('pred-uzs').textContent,fx:el('fx-provenance').textContent,hidden:el('fx-provenance').hidden});
  const predict=(rate)=>{
    localBundle.exchange_rate=rate;
    vm.runInContext('predict()',context);
    assert.equal(el('valuation-interval').hidden,false);
    assert.equal(el('property-scope-status').hidden,true);
    return snapshot();
  };
  const invalid=[
    undefined,null,{}, { ...ref,usd_to_uzs:'12084.47'}, {...ref,usd_to_uzs:null},
    {...ref,usd_to_uzs:0},{...ref,usd_to_uzs:-1},{...ref,usd_to_uzs:NaN},{...ref,usd_to_uzs:Infinity},
    {...ref,usd_to_uzs:Number.MAX_VALUE},
    {...ref,official_date:undefined},{...ref,official_date:'2026-12-05'},{...ref,official_date:'31.04.2026'},
    {...ref,official_date:'29.02.2026'},{...ref,official_date:'05.13.2026'},{...ref,official_date:'00.12.2026'},
    {...ref,official_date:'05.12.0000'},{...ref,official_date:'05.12.2026\n'},
    {...ref,source:undefined},{...ref,source:'   '},{...ref,source:123},{...ref,source:'A\nB'},{...ref,source:'x'.repeat(161)}
  ];
  for (const model of ['ridge','catboost']) {
    el('estimate-model').value=model;
    const baseline=predict(ref);
    assert.match(baseline.usdValues[0],/^\$[\d,]+$/);
    assert.match(baseline.uzs,/mln UZS  \(1 USD = 12,084\.47 UZS\)/);
    assert.equal(baseline.fx,'Approximate UZS conversion using a bundled reference dated 2026-12-05. Recorded source: Central Bank of Uzbekistan. Not a live exchange rate.');
    assert.equal(baseline.hidden,false);
    const alternate=predict({...ref,usd_to_uzs:12500});
    assert.deepEqual(alternate.usdValues,baseline.usdValues);
    assert.notEqual(alternate.uzs,baseline.uzs);
    const usd=Number(baseline.usdValues[0].replace(/[^0-9]/g,''));
    assert.equal(alternate.uzs,Math.round(usd*12500/1e6).toLocaleString('en-US')+' mln UZS  (1 USD = 12,500 UZS)');
    assert.equal(alternate.fx,baseline.fx);
    const leap=predict({...ref,official_date:'29.02.2024',source:'Synthetic reference'});
    assert.deepEqual(leap.usdValues,baseline.usdValues);
    assert.equal(leap.uzs,baseline.uzs);
    assert.match(leap.fx,/2024-02-29\. Recorded source: Synthetic reference\./);
    for (const badRate of invalid){
      const bad=predict(badRate);
      assert.deepEqual(bad.usdValues,baseline.usdValues);
      assert.equal(bad.uzs,'— UZS');
      assert.match(bad.fx,/UZS conversion unavailable.*USD estimate is independent/);
      assert.equal(bad.hidden,false);
    }
    assert.deepEqual(predict(ref),baseline);
    for (const invalidUsd of [0,-1,NaN,Infinity,Number.MAX_VALUE]){
      vm.runInContext(`renderUZS(${String(invalidUsd)})`,context);
      assert.equal(el('pred-uzs').textContent,'— UZS');
      assert.match(el('fx-provenance').textContent,/UZS conversion unavailable/);
    }
    assert.deepEqual(predict(ref),baseline);
    el('property_type').value='House';
    vm.runInContext('predict()',context);
    assert.deepEqual(ids.map(id=>el(id).textContent),ids.map(()=> '—'));
    assert.equal(el('fx-provenance').textContent,'');
    assert.equal(el('fx-provenance').hidden,true);
    el('property_type').value='Apartment';
    assert.deepEqual(predict(ref),baseline);
  }
});
