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
