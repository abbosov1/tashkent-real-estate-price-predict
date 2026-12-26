import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {estimate} from './webapp/estimate.mjs'
const report=JSON.parse(readFileSync(new URL('./webapp/report.json',import.meta.url)))
const input={sqm:'65',rooms:'2',floor:'4',floors:'9',market:'secondary'}
for (const name of ['sale','rent']) test(name+' • frozen city parameters',()=>{
  const market=report[name]
  let enabled=0
  for(const city of Object.values(market.cities)){
    const result=estimate(market,city,{...input,market:name==='sale'?'secondary':'rent'})
    if(!city.enabled){assert.equal(result,null);continue}
    enabled++
    const [a,b,c,d]=market.coef
    const logAdjustment=a*Math.log(65/60)+b*(50/65-1)+c*4/9+d*Math.log(9/5)
    assert.ok(Math.abs(result.price-65*Math.exp(city.bias+logAdjustment))<1e-7)
    assert.equal(result.reference,city.median*65)
    assert.equal(result.error,city.test<10?null:city.mdape)
  }
  assert.equal(enabled,name==='sale'?17:11)
})
test('Support threshold and apartment bounds',()=>{
  const m=report.sale,c=m.cities.tashkent
  assert.equal(estimate(m,{...c,n:34},input),null)
  assert.equal(estimate(m,{...c,test:9},input).error,null)
  for(const fields of [{floor:10},{rooms:1.5},{sqm:0},{floor:0},{sqm:Infinity}]){
    assert.equal(estimate(m,c,{...input,...fields}),null)
  }
  const primary=estimate(m,c,{...input,market:'primary'})
  assert.ok(Math.abs(primary.price/estimate(m,c,input).price-Math.exp(m.coef[4]))<1e-12)
})
