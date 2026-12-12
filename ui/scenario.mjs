// Constant intensity over one hypothetical catchment. All ranges are UI choices.
export const controls=[
 ['intensity','Rainfall intensity','mm/h',0,300,1,60],
 ['duration','Duration','min',5,360,5,60],
 ['capacity','Unblocked capacity','m³/s',0,5,.01,.15],
 ['blockage','Blockage','%',0,100,1,40],
 ['area','Contributing area','ha',.1,20,.1,1],
 ['runoff','Rain becoming runoff','%',0,100,1,75]
]
export const initial=Object.fromEntries(controls.map(([key,,,,,,value])=>[key,value]))

export function simulate(values){
 for(const [key,,,min,max] of controls){
  const x=values[key]
  if(!Number.isFinite(x)||x<min||x>max)throw new RangeError(key)
 }
 const {intensity,duration,capacity,blockage,area,runoff}=values
 const inflow=intensity*area*(runoff/100)/360
 const available=capacity*(100-blockage)/100
 const excess=flow=>Math.abs(inflow-flow)<1e-12?0:Math.max(0,inflow-flow)
 const seconds=duration*60
 return {inflow,available,overload:excess(available),volume:excess(available)*seconds,
         clearVolume:excess(capacity)*seconds,depth:intensity*duration/60}
}
