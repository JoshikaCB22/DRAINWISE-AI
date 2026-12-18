export function replay(data, storm, site) {
 const rain = data.storms[storm]
 const [area, runoff, capacity, blockage, storage, elevation] = data.sites[site]
 const index = storm * data.sites.length + site
 function peak(blocked) {
  let volume = 0, depth = 0
  for (const mm of rain) {
   volume = Math.max(0, volume + mm*area*10*runoff - capacity*(1-blocked/100)*900)
   depth = Math.max(depth, volume*100/storage - elevation)
  }
  return depth
 }
 const depth = peak(blockage)
 const models = ['forest','boost'].map(key => {
  const [score, cleared, prediction] = data[key][index]
  return {key, score:score/100, cleared:cleared/100, prediction,
   correct:Boolean(prediction)===(depth>=data.threshold)}
 })
 return {models, depth, clearDepth:peak(0), total:rain.reduce((a,b)=>a+b,0)}
}

export function depthPlan(options, budget, target) {
 if (!Number.isSafeInteger(budget) || budget < 0 || !Number.isInteger(target) || target < 0 || target > 100)
  throw new RangeError('Invalid budget or target')
 const baseline = options[0].depth
 const limit = baseline*(100-target)/100
 const rows = options.map(option => ({
  ...option, affordable:option.cost<=budget, meets:option.depth<=limit+1e-10
 }))
 const cheapest = rows.filter(row=>row.meets).sort((a,b)=>a.cost-b.cost)[0]
 const best = rows.filter(row=>row.affordable).sort((a,b)=>a.depth-b.depth||a.cost-b.cost)[0]
 return {baseline,limit,rows,cheapest,pick:cheapest?.affordable?cheapest:best}
}
