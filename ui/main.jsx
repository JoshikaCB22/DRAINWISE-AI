import Access from './Access'
import Field from './Field'
import Report from './Report'
import {bands,screen,explain} from './screen.mjs'
import {initial} from './scenario.mjs'
import Scenario from './Scenario'
import Weather from './Weather'
import React,{useEffect,useRef,useState} from 'react'
import {createRoot} from 'react-dom/client'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import './style.css'

const labels={jan2021:'January 2021',nov2021:'November 2021',michaung:'Cyclone Michaung · Dec 2023',oct2024:'October 2024'}
const fmt=n=>n.toLocaleString('en-IN')
const stamp=t=>new Date(t).toLocaleString('en-GB',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit'})+' IST'
async function get(path,signal){
 const r=await fetch('/api/'+path,{signal})
 if(!r.ok)throw Error((await r.json()).detail||'Data unavailable')
 return r.json()
}

function Atlas({data,v,set,onRoad}){
 const depth=v.intensity*v.duration/60
 const [mode,change]=useState('screen')
 const lines=useRef(null)
 const counts={review:0,low:0,unknown:0,other:0}
 for(const f of data.roads)counts[screen(f.properties,depth)]++
 const ref=useRef(null)
 const [low,toggle]=useState(true)
 const [selected,pick]=useState(null)
 useEffect(()=>{
  const map=L.map(ref.current,{preferCanvas:true,zoomSnap:0.25,attributionControl:false,minZoom:11})
  const [s,w,n,e]=data.bounds
  map.fitBounds([[s,w],[n,e]],{padding:[10,10]})
  const obs=new ResizeObserver(()=>map.invalidateSize())
  obs.observe(ref.current)
  function select(f,layer){
   layer.on('click',()=>{pick(f.properties);onRoad(f.properties.terrain?f.id:null)})
  }
  lines.current=L.geoJSON(data.roads,{onEachFeature:select}).addTo(map)
  L.geoJSON(data.network,{filter:f=>f.properties.kind!=='continuation',
   style:f=>f.geometry.type==='LineString'?{color:'#39e5d0',weight:4}:{},
   pointToLayer:(f,ll)=>L.circleMarker(ll,{radius:f.properties.degree>=3?6:3,color:'#06273a',weight:1,fillColor:'#fff',fillOpacity:1}),
   onEachFeature:select}).addTo(map)
  L.control.scale({imperial:false}).addTo(map)
  return ()=>{obs.disconnect();map.remove()}
 },[data])
 useEffect(()=>{
  lines.current.setStyle(f=>{
   const p=f.properties
   const band=mode==='screen'?screen(p,depth):low&&p.terrain.low_candidate?'low':'other'
   return {color:bands[band][1],weight:band==='review'?4:band==='low'?3:1.7,opacity:band==='other'?.8:1}
  })
 },[data,mode,low,depth>=50])
 return <section className="atlas">
  <div className="line"><h2>Street network</h2><select className="mapmode" aria-label="Map layer" value={mode} onChange={e=>change(e.target.value)}>
   <option value="screen">Street screening</option><option value="terrain">Terrain only</option></select></div>
  {mode==='terrain'?<label><input type="checkbox" checked={low} onChange={()=>toggle(!low)}/> Highlight relative lows</label>:<div className="screenPanel">
   <label>Scenario · {v.intensity} mm/h × {v.duration} min · {Number(depth.toFixed(2))} mm
   <input type="range" min="0" max="300" aria-label="Map rainfall intensity" value={v.intensity} onChange={e=>set({...v,intensity:+e.target.value})}/></label>
   <small>Review first = at least 50 mm of rain, a surface at least 2 m below nearby samples and no mapped channel within 250 m. Illustrative filters only. Colours do not predict flooding.</small>
  </div>}
  <div className="map" ref={ref} aria-label="Street and channel map"/>
  <div className="legend">{mode==='screen'?Object.entries(bands).map(([key,[name,color]])=><span key={key} style={{'--swatch':color}}>{name} ({counts[key]})</span>):<><span>Road</span>{low&&<span className="amber">Relative low</span>}</>}<span className="teal">Channel</span><span className="white">Junction / end</span></div>
  <div className="info" aria-live="polite">{selected?<><b>{selected.name||selected.kind}</b> · {selected.terrain?
  (mode==='screen'?explain(selected,depth)+' · ':'')+'Surface '+(selected.terrain.surface_m??'—')+' m · Grade '+(selected.terrain.grade_pct==null?'unavailable':selected.terrain.grade_pct+'%'):
  selected.degree?selected.degree+' connections':'Mapped channel · Capacity unknown'}</>:'Select a road, channel or junction to inspect it.'}</div>
  <small>© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · {data.snapshot.slice(0,10)} · Modified Copernicus DEM GLO-30</small>
 </section>
}

function Rain({event}){
 const hours=event.hours
 const [index,change]=useState(()=>hours.reduce((best,h,i)=>(h.mm[0]??-1)>(hours[best].mm[0]??-1)?i:best,0))
 const peak=Math.max(1,...hours.map(h=>h.mm[0]??0))
 const hour=hours[index]
 return <>
  <div className="amount">{hour.mm[0]??'—'} <span>mm / 1 h</span></div>
  <b>{stamp(hour.time)}</b>
  <div className="bars" aria-hidden="true">{hours.map((h,i)=><div key={i} style={{background:i===index?'#db7c10':h.mm[0]==null?'#a9a9a9':'#11877e',height:(h.mm[0]==null?0:100*h.mm[0]/peak)+'%'}} onClick={()=>change(i)}/>)}</div>
  <input aria-label="Rainfall hour" type="range" min="0" max={hours.length-1} value={index} onChange={e=>change(+e.target.value)}/>
  <div className="line"><small>{event.start}</small><small>{event.end}</small></div>
  <div className="sums">{[3,6].map((n,i)=><div key={n}>Last {n} hours<strong>{hour.mm[i+1]??'—'} mm</strong></div>)}</div>
  <p>Drag to explore hourly precipitation. The slider starts at the highest available hour. Totals end at the selected time.</p>
  <small><a href="https://open-meteo.com/en/docs/historical-weather-api">Open-Meteo · ERA5</a> · CC BY 4.0</small>
 </>
}

function Dashboard({area,user}){
 const [road,setRoad]=useState(null)
 const [v,setScenario]=useState(initial)
 const [data,set]=useState(null),[error,fail]=useState(''),[storm,choose]=useState('michaung')
 useEffect(()=>{
  const controller=new AbortController()
  Promise.all(['map','rain'].map(k=>get(k+'/'+area,controller.signal))).then(set).catch(e=>{if(!controller.signal.aborted)fail(e.message)})
  return ()=>controller.abort()
 },[area])
 if(error)return <section role="alert">{error}. See the setup steps in README.md.</section>
 if(!data)return <p>Loading {area}…</p>
 const [map,events]=data,summary=map.network.summary,event=events.find(e=>e.storm===storm)||events[0]
 const total=map.roads.filter(f=>f.properties.terrain.low_candidate).length
 return <>
 <div className="stats">{[['Road segments',fmt(map.roads.length)],['Relative lows',fmt(total)],['Mapped channels',summary.segments||'Unknown'],['Junctions',summary.segments?summary.junctions:'Unknown']].map(([title,value])=><div key={title}>{title}<strong>{value}</strong></div>)}</div>
 {!summary.segments&&<p className="warning">No channels mapped in this extract. Drainage coverage is unknown.</p>}
 <Weather area={area}/>
 <main><Atlas onRoad={setRoad} data={map} v={v} set={setScenario}/><section><h2>Historical rainfall</h2>
 {event?<><select aria-label="Rainfall event" value={event.storm} onChange={e=>choose(e.target.value)}>{events.map(e=><option key={e.storm} value={e.storm}>{labels[e.storm]||e.storm}</option>)}</select>
 <Rain key={event.storm} event={event}/></>:<p>No historical datasets enabled for this area.</p>}</section></main>
 <Field user={user} map={map} road={road} setRoad={setRoad}/>
 {user.role!=='investigator'&&<><Scenario v={v} set={setScenario}/>
 <Report area={area} map={map} v={v} get={get}/></>}
 <footer>For historical rainfall, all three areas share one ERA5 grid cell. Changing the hour affects rainfall only. Channel proximity does not establish drainage capacity. Incomplete coverage includes edge segments. Buildings and trees can affect these estimates.</footer>
 </>
}

function App({user}){
 const [areas,list]=useState([]),[area,select]=useState('Velachery'),[error,fail]=useState('')
 useEffect(()=>{get('areas').then(list).catch(e=>fail(e.message))},[])
 return <><header><div><svg width="34" height="30" viewBox="0 0 34 30" aria-hidden="true">{[6,14,22].map(y=><path key={y} stroke="#37ddc7" strokeWidth="3" fill="none" d={'M1 '+y+' q8 -7 16 0 t16 0'}/>)}</svg>Drainwise AI</div><span>CHENNAI &nbsp; / &nbsp; PILOT NETWORK</span></header>
 <article><div className="line title"><div><h1>Chennai drainage atlas</h1><p>Model weather, historical rainfall and terrain estimates. No live flood warnings.</p></div>
 <select aria-label="Pilot area" value={area} onChange={e=>select(e.target.value)}>{areas.map(a=><option key={a}>{a}</option>)}</select></div>
 {error||<Dashboard user={user} key={area} area={area}/>}</article></>
}
createRoot(document.getElementById('root')).render(<Access>{user=><App user={user}/>}</Access>)
