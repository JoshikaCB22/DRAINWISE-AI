import {simulate} from './scenario.mjs'

export function channelLinks(features){
 return features.filter(f=>f.geometry.type==='LineString'&&f.properties.kind==='channel')
  .sort((a,b)=>b.properties.separated_pairs-a.properties.separated_pairs||
   String(a.id).localeCompare(String(b.id)))
}

export function clearing(values,blockage){
 const before=simulate({...values,blockage})
 const after=simulate({...values,blockage:0})
 return {before,after,reduction:Math.max(0,before.volume-after.volume),
  passing:Math.min(before.available,before.inflow)}
}
