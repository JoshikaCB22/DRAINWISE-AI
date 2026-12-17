const metre=111195
const lonScale=metre*Math.cos(13*Math.PI/180)

export function coverageGroup(row){
 if(!row.hits.length)return 'outside'
 if(row.unknown===row.hits.length)return 'unknown'
 return row.review?'review':'other'
}

export function coverageStats(rows){
 const result={review:0,other:0,unknown:0,outside:0}
 for(const row of rows)result[coverageGroup(row)]++
 return result
}

// Count each later point once, even where the search circles overlap.
export function compareYears(points,limit){
 const earlier=points.filter(p=>p.year==='2015')
 const later=points.filter(p=>p.year==='2020')
 const matches=[]
 for(const point of later){
  const nearest=earlier.map(prior=>({prior,point,
   distance:Math.hypot((point.lon-prior.lon)*lonScale,(point.lat-prior.lat)*metre)
  })).sort((a,b)=>a.distance-b.distance||a.prior.id-b.prior.id)[0]
  if(nearest&&nearest.distance<=limit)matches.push(nearest)
 }
 matches.sort((a,b)=>a.distance-b.distance||a.point.id-b.point.id)
 return {earlier:earlier.length,later:later.length,matches,
  distinct:new Set(matches.map(m=>m.prior.id)).size}
}
