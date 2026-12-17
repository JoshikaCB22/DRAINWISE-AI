import HotspotAnalysis from './HotspotAnalysis'
import React,{useEffect,useMemo,useState} from 'react'
import L from 'leaflet'
import archive from './hotspots.json'
import {neighbours,comparePoints} from './hotspots.mjs'
import './hotspots.css'

export default function Hotspots({mapRef,area,roads,depth}){
 const [enabled,enable]=useState(false)
 const [year,filter]=useState('all')
 const [radius,resize]=useState(50)
 const [key,setKey]=useState('')
 const [pair,setPair]=useState(null)
 function choose(next){setPair(null);setKey(next)}
 function showPair(point,prior){
  choose('')
  filter('all')
  setPair([point,prior])
 }
 const points=useMemo(()=>enabled?neighbours(archive[area]??[],roads):[],[area,roads,enabled])
 const both=useMemo(()=>comparePoints(points,'all',radius,depth),[points,radius,depth>=50])
 const rows=year==='all'?both:both.filter(p=>p.year===year)
 const selected=rows.find(p=>p.key===key)
 useEffect(()=>{
  if(!enabled)return
  const map=mapRef.current.map
  const markers=L.layerGroup().addTo(map)
  for(const p of points){
   if(year!=='all'&&year!==p.year)continue
   const icon=L.divIcon({className:'historicPin pin'+p.year,iconSize:[15,15]})
   L.marker([p.lat,p.lon],{icon,title:p.year+' hotspot '+p.id,keyboard:false,zIndexOffset:p.key===key?1000:0})
    .on('click',()=>choose(p.key)).addTo(markers)
  }
  return ()=>{markers.remove()}
 },[points,year,enabled,mapRef,key])
 useEffect(()=>{
  if(!selected)return
  const map=mapRef.current.map
  const center=[selected.lat,selected.lon]
  const circle=L.circle(center,{radius,color:'#fff',weight:2,fillOpacity:.06,
   interactive:false,dashArray:'4 4'}).addTo(map)
  map.fitBounds(circle.getBounds(),{padding:[28,28],maxZoom:18,animate:false})
  return ()=>{circle.remove()}
 },[mapRef,key,radius,points])
 useEffect(()=>{
  if(!pair)return
  const map=mapRef.current.map
  const positions=pair.map(p=>[p.lat,p.lon])
  const layer=L.layerGroup().addTo(map)
  for(const pos of positions)L.circleMarker(pos,{radius:15,color:'#fff',weight:2,fill:false,interactive:false}).addTo(layer)
  map.fitBounds(positions,{padding:[40,40],maxZoom:18,animate:false})
  map.getContainer().scrollIntoView({block:'center'})
  return ()=>{layer.remove()}
 },[pair,mapRef])
 function reset(next=year){
  choose('')
  const map=mapRef.current.map
  const bounds=points.filter(p=>next==='all'||p.year===next)
  if(bounds?.length)map.fitBounds(bounds.map(p=>[p.lat,p.lon]),{padding:[20,20],maxZoom:15,animate:false})
 }
 return <div className="historic">
  <label><input type="checkbox" checked={enabled} onChange={e=>{enable(e.target.checked);choose('')}}/> Historical flood hotspots</label>
  {enabled&&<>
   <div className="historicFilters">
    <select aria-label="Hotspot year" value={year} onChange={e=>{filter(e.target.value);reset(e.target.value)}}>
     <option value="all">Both years</option><option>2015</option><option>2020</option>
    </select>
    <select aria-label="Search radius" value={radius} onChange={e=>resize(+e.target.value)}>
     {[25,50,100].map(r=><option key={r} value={r}>{r} m radius</option>)}
    </select>
    <button disabled={!rows.length} onClick={()=>reset()}>Fit points</button>
   </div>
   <div className="historicKey"><span>● 2015</span> <span>◆ 2020</span> · {rows.length} points in {area}</div>
   {rows.length?<><select aria-label="Historical point" value={key} onChange={e=>choose(e.target.value)}>
    <option value="">Choose a point or click its marker</option>
    {rows.map(p=><option key={p.key} value={p.key}>{p.year} #{p.id} · {p.name}</option>)}
   </select>
   <div role="status">{rows.filter(p=>p.review).length} of {rows.length} points have a “Review first” segment within {radius} m.</div>
   {selected&&<div className="historicDetail">
    <b>{selected.year} #{selected.id} · {selected.name}</b>
    <div>Archive depth band · {selected.band||'Unavailable'}</div>
    <div>{selected.hits.length} nearby segments · {selected.review} review first · {selected.unknown} incomplete</div>
    {selected.hits.length>0&&<div>Nearest candidate · {selected.hits[0].road.properties.name||selected.hits[0].road.id} ({selected.hits[0].distance} m)</div>}
   </div>}</>:<p>No archive points in this area for that year.</p>}
   <HotspotAnalysis area={area} rows={both} depth={depth} radius={radius}
    choose={next=>{filter('all');choose(next)}} showPair={showPair} clearPair={()=>setPair(null)}/>
   {pair&&<div className="historicDetail">White rings · 2020 #{pair[0].id} {pair[0].name} and 2015 #{pair[1].id} {pair[1].name}</div>}
   <small><a href="https://huggingface.co/datasets/CashlessConsumer/chennai-flood-history" target="_blank" rel="noreferrer">GCC archive via CashlessConsumer</a> · Observation hours are unavailable. Proximity cannot verify a street match or forecast accuracy.</small>
  </>}
 </div>
}
