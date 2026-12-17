import {channelLinks} from './channelStudy.mjs'

export function inspectionLead(network){
 const links=channelLinks(network.features)
 const cuts=links.filter(f=>f.properties.cut_link)
 const first=cuts[0]
 return {
  count:links.length,cuts:cuts.length,first,
  ties:first?cuts.filter(f=>f.properties.separated_pairs===first.properties.separated_pairs).length:0,
  peripheral:network.summary?.coverage==='peripheral_only'
 }
}

export function decisionRows(areas,ranking,plan){
 const ranked=ranking.aligned?ranking.rows:[]
 const order=[...ranked.map(r=>r.area),...areas.filter(a=>!ranked.some(r=>r.area===a))]
 return order.map(area=>({
  area,priority:ranked.find(r=>r.area===area),
  repair:plan?.rows.find(r=>r.area===area)
 }))
}
