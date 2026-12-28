// The baseline describes current listings. The historical baseline error in
// report.json was computed separately on the temporal split.
export function estimate(market, city, input) {
  if (!city?.enabled || city.n<35) return null
  const area=Number(input.sqm), rooms=Number(input.rooms)
  const floor=Number(input.floor), floors=Number(input.floors)
  if (!(area>=14 && area<=300) || ![rooms,floor,floors].every(Number.isInteger) ||
      rooms<1 || rooms>9 || area/rooms<6 || floor<1 || floor>floors || floors>45 ||
      !['primary','secondary','rent'].includes(input.market)) return null
  const features=[Math.log(area/60),25*rooms/area-1,floor/floors,
    Math.log(floors/5),Number(input.market==='primary')]
  const adjusted=features.reduce((sum,value,i)=>sum+value*market.coef[i],0)
  const price=area*Math.exp(city.bias+adjusted)
  const reference=area*city.median
  if (![price,reference].every(x=>Number.isFinite(x)&&x>0)) return null
  return {price,reference,relative:price/reference-1,
    test:city.test, error:city.test>=10 && Number.isFinite(city.mdape)?city.mdape:null}
}

// Existing native champion port. No training records, kNN support or SHAP.

function createPointModel(m){
 const magic=0x4906ba494954cb65n;const calcHash=(a,b)=>BigInt.asUintN(64,magic*BigInt.asUintN(64,a+magic*BigInt(b)));
 const own=(x,k)=>Object.hasOwn(x,k);
 function point(r){
  const n=['area','rooms','floor','total_floors','latitude','longitude'];if(!n.every(k=>typeof r[k]==='number'&&Number.isFinite(r[k])))return null;
  const {area:a,rooms:nr,floor:f,total_floors:t,latitude:lat,longitude:lon,district:d,building_type:bt,condition:co,property_type:pt}=r;
  if(pt!=='Apartment'||!m.districts.includes(d)||!m.building_types.includes(bt)||!m.conditions.includes(co)||a<20||a>300||!Number.isInteger(nr)||nr<1||nr>10||a/nr<6||!Number.isInteger(f)||f<1||f>30||!Number.isInteger(t)||t<1||t>35||f>t||lat<41.15||lat>41.45||lon<69.1||lon>69.48)return null;
  if(!own(m.med_area,d))return null;
  const rad=Math.PI/180,rlat=41.311081,rlon=69.279737,p1=lat*rad,p2=rlat*rad,dp=p2-p1,dl=(rlon-lon)*rad;
  const z=Math.sin(dp/2)**2+Math.cos(p1)*Math.cos(p2)*Math.sin(dl/2)**2,dist=6371*2*Math.atan2(Math.sqrt(z),Math.sqrt(Math.max(1-z,0))),ang=Math.atan2(lat-rlat,(lon-rlon)*Math.cos(p2));
  const floats=[a,Math.log1p(a),nr,a/nr,f,t,f/t,t-f,Number(f===1),Number(f===t&&t>1),Number(t>=12),lat,lon,dist,Math.sin(ang),Math.cos(ang),a/m.med_area[d],0,0,0,0];
  const cats=[d,bt,pt,co,d+'__'+bt,bt+'__'+co];if(!cats.every(k=>own(m.hashes,k)))return null;
  const hashes=cats.map(k=>m.hashes[k]),bf=new Uint16Array(m.binary_feature_count);let idx=0;
  for(let i=0;i<m.float_feature_borders.length;i++){const bs=m.float_feature_borders[i];if(bs.length){const v=Math.fround(floats[m.float_features_index[i]]);for(const border of bs)bf[idx]+=Number(v>Math.fround(border));idx++;}}
  const vals=[];
  for(const g of m.ctrs){let hash=0n;for(const ci of g.cats)hash=calcHash(hash,hashes[ci]);for(const test of g.bins){const v=bf[test.bin_index],pass=test.check_value_equal?v===test.value:v>=test.value;hash=calcHash(hash,Number(pass));}
   for(const def of g.defs){const tab=m.tables[def.base_hash],key=hash.toString(),bucket=own(tab.idx,key)?tab.idx[key]:null;let good=0,total=0;
    if(bucket!==null){if(def.base_ctr_type==='Counter'){good=tab.total[bucket];total=tab.denom;}else if(def.base_ctr_type==='Borders'){const k=tab.classes;if(k>2){for(let x=0;x<k;x++){const v=tab.total[bucket*k+x];total+=v;if(x>def.target_border_idx)good+=v;}}else{good=tab.total[bucket*2+1];total=tab.total[bucket*2]+good;}}else throw Error('unsupported ctr');}
    vals.push(((good+def.prior_num)/(total+def.prior_denom)+def.shift)*def.scale);
   }
  }
  if(vals.length!==m.ctr_count)throw Error('CTR count mismatch');for(let i=0;i<m.ctr_feature_borders.length;i++){for(const border of m.ctr_feature_borders[i])bf[idx]+=Number(Math.fround(vals[i])>Math.fround(border));idx++;}if(idx!==m.binary_feature_count)throw Error('binary count');
  let sum=0,split=0,leaf=0;for(let tree=0;tree<m.tree_count;tree++){const depth=m.tree_depth[tree];let li=0;for(let j=0;j<depth;j++){const k=split+j;li|=Number((bf[m.tree_split_feature_index[k]]^m.tree_split_xor_mask[k])>=m.tree_split_border[k])<<j;}sum+=m.leaf_values[leaf+li][0];split+=depth;leaf+=1<<depth;}
  const raw=m.scale*sum+m.biases[0],price=Math.max(Math.expm1(raw)*m.smear,5000);if(!Number.isFinite(price))throw Error('nonfinite');return {price,raw};
 } return point;
}

export {createPointModel};

function createIntervalModel(pointBundle,spreadBundle){
 const point=createPointModel(pointBundle), m=spreadBundle;
 const own=(o,k)=>Object.hasOwn(o,k);
 const bit=(bits,k)=>Number.isInteger(k)&&k>=0&&k<bits.length*32&&((bits[k>>>5]>>>(k&31))&1)!==0;
 const round2=x=>{let s=x*100,i=Math.floor(s),f=s-i;return (f===0.5?i+(i%2):Math.round(s))/100;};
 return function predict(r){
  const estimate=point(r);if(estimate===null)return null;
  const {area:a,rooms:nr,floor:f,total_floors:t,latitude:lat,longitude:lon,district:d,building_type:bt,condition:co,property_type:pt}=r;
  if(!own(m.med_area,d))throw Error('district median missing');
  const rad=Math.PI/180,rlat=41.311081,rlon=69.279737,p1=lat*rad,p2=rlat*rad,dp=p2-p1,dl=(rlon-lon)*rad;
  const z=Math.sin(dp/2)**2+Math.cos(p1)*Math.cos(p2)*Math.sin(dl/2)**2,dist=6371*2*Math.atan2(Math.sqrt(z),Math.sqrt(Math.max(1-z,0))),ang=Math.atan2(lat-rlat,(lon-rlon)*Math.cos(p2));
  const cats=[d,bt,pt,co,d+'__'+bt,bt+'__'+co];
  const x=cats.map((c,i)=>own(m.cat_maps[i],c)?m.cat_maps[i][c]:NaN).concat([a,Math.log1p(a),nr,a/nr,f,t,f/t,t-f,Number(f===1),Number(f===t&&t>1),Number(t>=12),lat,lon,dist,Math.sin(ang),Math.cos(ang),a/m.med_area[d],0,0,0,0]);
  let spread=m.baseline;
  for(const tree of m.trees){let i=0;for(let steps=0;steps<=tree.nodes.length;steps++){
    const node=tree.nodes[i];if(!node)throw Error('invalid node');if(node.length===1){spread+=node[0];break;}
    const [fi,thr,missingLeft,left,right,isCat,bidx]=node,v=x[fi];let goLeft;
    if(Number.isNaN(v))goLeft=missingLeft;
    else if(isCat){const known=m.known_bits[m.feature_to_known[fi]];goLeft=bit(known,v)?bit(tree.raw_bits[bidx],v):missingLeft;}
    else goLeft=v<=thr;
    i=goLeft?left:right;if(steps===tree.nodes.length)throw Error('cycle');
  }}
  if(!Number.isFinite(spread))throw Error('nonfinite spread');
  const scale=Math.max(spread,m.min_scale),p=Math.max(estimate.price,1000),intervals={};
  for(const [level,q] of Object.entries(m.quantiles)){const hw=Math.min(1.25,Math.max(.05,q*scale));intervals['lower_'+level+'_usd']=round2(p*Math.exp(-hw));intervals['upper_'+level+'_usd']=round2(p*Math.exp(hw));}
  return {...estimate,spread,intervals};
 };
}
export {createIntervalModel};

// Pinned digest is over JSON.stringify of the complete parsed payload.
const CATBOOST_BUNDLE_SHA256 = '300f84959fc3656d0f4511466bcf482863542465f5159871128dd03af6695018';
export async function loadBrowserCatBoost(payload){
  if (!payload || payload.schema_version !== 1 || payload.model_version !== '1.1.0') throw Error('Unsupported CatBoost bundle');
  if (!globalThis.crypto?.subtle) throw Error('Secure bundle validation unavailable');
  const hash = Array.from(new Uint8Array(await globalThis.crypto.subtle.digest('SHA-256', new TextEncoder().encode(JSON.stringify(payload))))).map(x=>x.toString(16).padStart(2,'0')).join('');
  if (hash !== CATBOOST_BUNDLE_SHA256) throw Error('CatBoost bundle integrity check failed');
  return createIntervalModel(payload.point,payload.spread);
}
