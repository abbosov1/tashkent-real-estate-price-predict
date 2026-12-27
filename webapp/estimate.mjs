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
