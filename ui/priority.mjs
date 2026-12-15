import {weatherScreen} from './scenario.mjs'

export function rankForecasts(areas,feeds,profiles,fallback){
 const rows=[],missing=[]
 let windowKey
 for(const area of areas){
  const data=feeds[area]
  if(!data){missing.push(area);continue}
  const key=data.hours.map(h=>h.end).join('|')
  if(windowKey!==undefined&&windowKey!==key)return {aligned:false,rows:[],missing:[]}
  windowKey=key
  const {hours,first}=weatherScreen(profiles[area]??fallback,data)
  // Group ties at the displayed precision, avoiding floating-point differences.
  const volume=Number(hours.reduce((total,h)=>total+h.volume,0).toFixed(4))
  rows.push({area,volume,first:first<0?null:data.hours[first].end})
 }
 rows.sort((a,b)=>b.volume-a.volume||a.area.localeCompare(b.area))
 rows.forEach((row,i)=>{
  row.rank=i&&row.volume===rows[i-1].volume?rows[i-1].rank:i+1
 })
 return {aligned:true,rows,missing}
}
