import {simulate} from './scenario.mjs'
import {screen} from './screen.mjs'

export function compareStorms(base,current,roads){
 const before=simulate(base), after=simulate(current)
 const result={before,after,change:after.volume-before.volume,streets:null}
 if(!roads?.length)return result
 const streets={before:0,after:0,unknown:0,changes:[]}
 for(const road of roads){
  const from=screen(road.properties,before.depth)
  const to=screen(road.properties,after.depth)
  if(from==='review')streets.before++
  if(to==='review')streets.after++
  if(to==='unknown')streets.unknown++
  if(from!==to)streets.changes.push({road,from,to})
 }
 return {...result,streets}
}
