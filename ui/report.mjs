import {bands,screen} from './screen.mjs'

export function quality(p){
 if(!Number.isFinite(p.terrain.relative_m))return 'Missing elevation'
 if(!Number.isFinite(p.channel_distance_m))return 'No local channel coverage'
 if(p.edge_window)return 'Near map edge'
 return 'Screenable'
}

export function ranking(roads,depth){
 const order=Object.keys(bands)
 let rank=0
 return roads.map(({id,properties:p})=>({id,p,band:screen(p,depth)}))
  .sort((a,b)=>order.indexOf(a.band)-order.indexOf(b.band)||
    (a.p.terrain.relative_m??Infinity)-(b.p.terrain.relative_m??Infinity)||
    a.id.localeCompare(b.id,'en'))
  .map(r=>({...r,rank:r.band==='review'?++rank:null}))
}

export function filterRows(rows,area,band,text){
 const query=text.trim().toLowerCase()
 return rows.filter(({p,id,band:b})=>(!area||p.area===area)&&(!band||b===band)&&
  [p.name||'Unnamed',id].some(s=>s.toLowerCase().includes(query)))
}

export function summary(roads,depth){
 const counts={review:0,low:0,other:0,unknown:0}
 for(const {properties:p} of roads)counts[screen(p,depth)]++
 return {...counts,total:roads.length,eligible:roads.length-counts.unknown}
}

export function cell(value){
 let text=String(value??'')
 if(typeof value==='string'&&/^\s*[=+@-]/.test(text))text="'"+text
 return '"'+text.replaceAll('"','""')+'"'
}

export function csv(rows,v){
 const header=['Review rank','Area','Street','Segment ID','OSM snapshot','Screening band','Coverage',
  'Relative elevation (m)','Mapped channel distance (m)','Intensity (mm/h)','Minutes','Scenario (mm)','Source']
 return [header,...rows.map(({rank,p,id,band})=>[rank,p.area,p.name||'Unnamed',id,p.snapshot,
  bands[band][0],quality(p),p.terrain.relative_m,p.channel_distance_m,v.intensity,v.duration,
  v.intensity*v.duration/60,'OpenStreetMap contributors (ODbL) / modified Copernicus DEM GLO-30'])].
  map(row=>row.map(cell).join(',')).join('\r\n')
}
