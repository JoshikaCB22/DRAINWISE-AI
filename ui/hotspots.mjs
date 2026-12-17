import {screen} from './screen.mjs'

// Use the same local projection as features.py and distance to finite line segments.
const yScale=111195, xScale=yScale*Math.cos(13*Math.PI/180)
export function distanceToRoad(point,coordinates){
 let best=Infinity
 for(let i=1;i<coordinates.length;i++){
  const [x,y]=coordinates[i-1], [endX,endY]=coordinates[i]
  const dx=(endX-x)*xScale, dy=(endY-y)*yScale
  const px=(point.lon-x)*xScale, py=(point.lat-y)*yScale
  const square=dx*dx+dy*dy
  if(!square)continue
  const t=Math.max(0,Math.min(1,(dx*px+dy*py)/square))
  best=Math.min(best,Math.hypot(px-t*dx,py-t*dy))
 }
 return Math.round(best*100)/100
}

export function neighbours(points,roads){
 return points.map(point=>{
  const hits=[]
  for(const road of roads){
   const distance=distanceToRoad(point,road.geometry.coordinates)
   if(distance<=100)hits.push({distance,road})
  }
  hits.sort((a,b)=>a.distance-b.distance||String(a.road.id).localeCompare(String(b.road.id)))
  return {...point,key:point.year+'-'+point.id,hits}
 })
}

export function comparePoints(points,year,radius,depth){
 return points.filter(p=>year==='all'||p.year===year).map(p=>{
  const hits=p.hits.filter(h=>h.distance<=radius)
  const bands=hits.map(h=>screen(h.road.properties,depth))
  return {...p,hits,unknown:bands.filter(b=>b==='unknown').length,
   review:bands.filter(b=>b==='review').length}
 })
}
