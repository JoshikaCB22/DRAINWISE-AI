// Split each straight piece at grid boundaries. A corner touch alone has no length.
export function crossings(coords,grid,water,code='3'){
 const [west,south,east,north]=grid.bounds
 const h=grid.rows.length,w=grid.rows[0].length
 const cells=new Map()
 function cuts(a,b,size,steps){
  if(a===b)return
  const first=Math.max(0,Math.floor(Math.min(a,b))+1)
  for(let i=first;i<=size&&i<Math.max(a,b);i++)steps.push((i-a)/(b-a))
 }
 const points=coords.map(([lon,lat])=>[(lon-west)*w/(east-west),(north-lat)*h/(north-south)])
 for(let i=1;i<points.length;i++){
  const [x,y]=points[i-1],[u,v]=points[i]
  if(x===u&&y===v)continue
  const steps=[0,1]
  cuts(x,u,w,steps);cuts(y,v,h,steps)
  steps.sort((a,b)=>a-b)
  for(let j=1;j<steps.length;j++){
   if(steps[j]-steps[j-1]<1e-10)continue
   const t=(steps[j]+steps[j-1])/2
   const col=Math.floor(x+(u-x)*t),row=Math.floor(y+(v-y)*t)
   if(grid.rows[row]?.[col]!==code)continue
   const id=row*w+col
   if(!cells.has(id))cells.set(id,{water:Number(water.rows[row][col]),
    point:[north-(y+(v-y)*t)*(north-south)/h,west+(x+(u-x)*t)*(east-west)/w]})
  }
 }
 return [...cells.values()]
}

export function shortlist(roads,grid,water,code='3'){
 return roads.flatMap(road=>{
  const cells=crossings(road.geometry.coordinates,grid,water,code)
  if(!cells.length)return []
  const clear=cells.filter(c=>c.water===0)
  const p=road.properties
  const low=Number.isFinite(p.terrain.relative_m)&&p.terrain.relative_m<=-2
  const distance=p.edge_window||!Number.isFinite(p.channel_distance_m)?null:p.channel_distance_m
  return [{road,total:cells.length,unmarked:clear.length,point:(clear[0]??cells[0]).point,
   low,distance,check:clear.length>0&&low&&distance!==null&&distance>250}]
 }).sort((a,b)=>Number(b.check)-Number(a.check)||b.unmarked-a.unmarked||a.road.id.localeCompare(b.road.id))
}
