// Endpoints follow the mapped line order. Neither implies a flow direction.
export const leadHeader=['Area','Coverage','Channel ID','Name','Endpoint A (lat, lon)','Endpoint B (lat, lon)',
 'Disconnected pairs if removed','Tied leads','Map snapshot','Map link']

function location(point){
 if(!Array.isArray(point))return ''
 const [lon,lat]=point
 if(!Number.isFinite(lon)||!Number.isFinite(lat)||Math.abs(lat)>90||Math.abs(lon)>180)return ''
 return lat.toFixed(6)+', '+lon.toFixed(6)
}

export function leadRow(area,info){
 const {first,count,ties,peripheral}=info||{}
 const status=!info||info.error?'Map unavailable':!count?'No mapped channels':
  (peripheral?'Peripheral only':'Mapped')+(first?'':' · No cut link')
 const points=first?.geometry?.coordinates
 const start=location(points?.[0]),end=location(points?.at(-1))
 const props=first?.properties
 const link=start?'https://www.openstreetmap.org/#map=18/'+start.replace(', ','/'):''
 return [area,status,first?.id??'',props?.name??'',start,end,props?.separated_pairs??'',
  first?ties:'',props?.snapshot??'',link]
}
