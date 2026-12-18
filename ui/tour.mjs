import {frame} from './drainReplay.mjs'
import {depthPlan,replay} from './ponding.mjs'

export const stops=[0,12,26,46,60]
export function position(seconds){
 const step=seconds<12?0:seconds<26?1:seconds<46?2:3
 const fraction=(seconds-stops[step])/(stops[step+1]-stops[step])
 return {step,fraction,minute:Math.min(60,Math.round(60*fraction*100)/100)}
}

export function example(data){
 const [area,runoff,capacity,blockage,storage,elevation]=data.sites[16]
 const storm={rain:data.storms[19],area,runoff:Math.round(runoff*100),storage,elevation}
 const result=replay(data,19,16)
 const options=[false,true].flatMap(upgrade=>
  [['',0,1],['Cleaning',5000,.5],['Desilting',12000,.1]].map(([name,cost,factor])=>{
   const option={name:[name,upgrade?'Capacity upgrade':''].filter(Boolean).join(' + ')||'No intervention',
    cost:cost+(upgrade?40000:0),capacity:+(capacity+(upgrade ? .1 : 0)).toFixed(2),
    blockage:+(blockage*factor).toFixed(2)}
   option.depth=Math.max(...[15,30,45,60].map(t=>frame(storm,option,t).depth))
   return option
  }))
 return {storm,result,plan:depthPlan(options,20000,80)}
}
