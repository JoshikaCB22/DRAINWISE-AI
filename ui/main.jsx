import EvaluatorTour from './EvaluatorTour'
import Ponding from './Ponding'
import Hotspots from './Hotspots'
import RainfallStatus from './RainfallStatus'
import ScenarioHistory from './ScenarioHistory'
import Playground from './Playground'
import SyntheticDemo from './SyntheticDemo'
import Notifications,{useNotices} from './Notifications'
import Orders from './Orders'
import Inspection from './Inspection'
import water from './water-grid.json'
import grid from './radar-grid.json'
import {cellAt,radarImage} from './radar.mjs'
import Access,{roles,Management} from './Access'
import {Sidebar} from './Shell'
import Planner from './Planner'
import {summary as summarize} from './report.mjs'
import Field from './Field'
import Quality from './Quality'
import Report from './Report'
import {bands,screen,explain} from './screen.mjs'
import {ProfilePanel,useProfiles} from './DrainProfiles'
import Scenario from './Scenario'
import ChannelStudy from './ChannelStudy'
import StormClock,{useStormClock} from './StormClock'
import StormCompare from './StormCompare'
import Weather from './Weather'
import React,{useEffect,useRef,useState} from 'react'
import {createRoot} from 'react-dom/client'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import './style.css'
import './workspace.css'

const labels={jan2021:'January 2021',nov2021:'November 2021',michaung:'Cyclone Michaung · Dec 2023',oct2024:'October 2024'}
const fmt=n=>n.toLocaleString('en-IN')
const stamp=t=>new Date(t).toLocaleString('en-GB',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit'})+' IST'
async function get(path,signal){
 const r=await fetch('/api/'+path,{signal})
 if(!r.ok)throw Error((await r.json()).detail||'Data unavailable')
 return r.json()
}

function MapPanel({visible,...props}){
 const [mounted,ready]=useState(false)
 useEffect(()=>{if(visible)ready(true)},[visible])
 return mounted?<Atlas {...props}/>:null
}

function Atlas({area,data,v,set,onRoad,focus,clock,mode,change,counts}){
 const {depth}=clock
 const lines=useRef(null)
 const radar=useRef(null)
 const [showWater,displayWater]=useState(false)
 const [showRadar,displayRadar]=useState(false)
 const [opacity,fade]=useState(75)
 const [sample,inspect]=useState(null)
 useEffect(()=>{
  ref.current.classList.toggle('raining',clock.playing&&v.intensity>0)
 },[clock.playing,v.intensity])
 const roadHandler=useRef(onRoad)
 roadHandler.current=onRoad
 const ref=useRef(null)
 const [low,toggle]=useState(true)
 const [selected,pick]=useState(null)
 useEffect(()=>{
  const map=L.map(ref.current,{preferCanvas:true,zoomSnap:0.25,attributionControl:false,minZoom:11})
  radar.current={map}
  const [s,w,n,e]=data.bounds
  map.fitBounds([[s,w],[n,e]],{padding:[10,10]})
  const obs=new ResizeObserver(()=>map.invalidateSize())
  obs.observe(ref.current)
  function select(f,layer){
   layer.on('click',()=>{pick(f.properties);roadHandler.current(f.properties.terrain?f.id:null,f)})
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
  const {map}=radar.current
  if(!showRadar&&!showWater)return
  function add(layer,alt,opacity,className){
   const [west,south,east,north]=layer.bounds
   return L.imageOverlay(radarImage(layer),[[south,west],[north,east]],{
    pane:'tilePane',interactive:false,className:'radarPixels '+className,alt,opacity
   }).addTo(map)
  }
  const change=showRadar&&add(grid,'October 2024 radar change',1,'changePixels')
  const baseline=showWater&&add(water,'ESA WorldCover 2021 permanent water',showRadar ? .65 : .9,'waterPixels')
  radar.current.overlay=change
  function probe({latlng}){
   const code=cellAt(grid,latlng.lat,latlng.lng)
   inspect(code===null?'Outside coverage':[
    showRadar&&'Radar block · '+grid.labels[code],
    showWater&&'2021 · '+water.labels[cellAt(water,latlng.lat,latlng.lng)]
   ].filter(Boolean).join(' / '))
  }
  map.on('click',probe)
  return ()=>{map.off('click',probe);if(change)change.remove();if(baseline)baseline.remove()}
 },[data,showRadar,showWater])
 useEffect(()=>{
  if(showRadar)radar.current.overlay.setOpacity(opacity/100)
 },[data,showRadar,showWater,opacity])
 useEffect(()=>{
  if(!focus)return
  const {map}=radar.current
  const {road,point}=focus
  displayRadar(Boolean(point))
  inspect(null)
  pick(road.properties)

  map.invalidateSize()
  if(point)map.setView(point,17,{animate:false})
  const trace=L.geoJSON(road,{interactive:false,style:{color:'#fff64a',weight:6}}).addTo(map)
  if(!point)map.fitBounds(trace.getBounds(),{padding:[40,40],maxZoom:18,animate:false})
  const dot=point&&L.circleMarker(point,{radius:8,weight:3,color:'#142339',fillColor:'#fff64a',fillOpacity:1,interactive:false}).addTo(map)
  ref.current.scrollIntoView({block:'center'})
  return ()=>{trace.remove();dot?.remove()}
 },[focus])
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
   <label>Full storm · {v.intensity} mm/h × {v.duration} min · {Number((v.intensity*v.duration/60).toFixed(2))} mm
   <input type="range" min="0" max="300" aria-label="Map rainfall intensity" value={v.intensity} onChange={e=>set({...v,intensity:+e.target.value})}/></label>
   <RainfallStatus v={v}/>
   <small>Review first = at least 50 mm of rain, a surface at least 2 m below nearby samples and no mapped channel within 250 m. Illustrative filters only. Colours do not predict flooding.</small>
  </div>}
  <div className="radarControls">
   <div className="line">
    <label><input type="checkbox" checked={showRadar} onChange={e=>{inspect(null);displayRadar(e.target.checked)}}/> Radar change · 7–19 Oct 2024</label>
    <label><input type="checkbox" checked={showWater} onChange={e=>{inspect(null);displayWater(e.target.checked)}}/> Permanent water · 2021</label>
    {showRadar&&<label>Radar opacity {opacity}% <input type="range" aria-label="Radar opacity" min="0" max="100" value={opacity} onChange={e=>fade(+e.target.value)}/></label>}
   </div>
   {showRadar&&<>
    <div className="legend">{grid.labels.map((name,i)=><span key={name} style={{'--swatch':grid.colors[i]}}>{name}</span>)}</div>
    <small>Both radar channels must change by at least 3 dB in the same direction. Neither pass captured the storm. Changes cannot confirm flooding.</small>
    <small>Modified Copernicus Sentinel-1 data (2024) via Microsoft Planetary Computer</small>
   </>}
   {showWater&&<>
    <div className="legend">{water.labels.slice(1,3).map((name,i)=><span key={name} style={{'--swatch':water.colors[i+1]}}>{name}</span>)}</div>
    <small>Blue shows blocks with permanent water mapped in 2021. Unmarked blocks may still contain water. This layer cannot establish conditions in 2024.</small>
    <small>© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a></small>
   </>}
   {(showRadar||showWater)&&<div aria-live="polite">{sample||'Select a point on the map to inspect a roughly 50 m block.'}</div>}
  </div>
  {clock.active&&<Hotspots mapRef={radar} roads={data.roads} area={area} depth={depth}/>}
  {clock.active&&<StormClock clock={clock}/>}
  <div className="map" ref={ref} aria-label="Street and channel map"/>
  <div className="legend">{mode==='screen'?Object.entries(bands).map(([key,[name,color]])=><span key={key} style={{'--swatch':color}}>{name} ({counts[key]})</span>):<><span>Road</span>{low&&<span className="amber">Relative low</span>}</>}<span className="teal">Channel</span><span className="white">Junction / end</span></div>
  <div className="info" aria-live="polite">{selected?<><b>{selected.name||selected.kind}</b> · {selected.terrain?
  (mode==='screen'?explain(selected,depth)+' · ':'')+'Surface '+(selected.terrain.surface_m??'—')+' m · Grade '+(selected.terrain.grade_pct==null?'unavailable':selected.terrain.grade_pct+'%')+
  ' · ESA WorldCover 2021 (100 m) · '+(selected.land_cover??'Unknown cover')+
  ' · Built-up proxy '+(selected.built_up_pct==null?'unavailable':selected.built_up_pct+'%')+
  ' · Permanent water '+(selected.water_distance_m==null?'distance unknown':selected.water_distance_m+' m away'):
  selected.degree?selected.degree+' connections':'Mapped channel · Capacity unknown'}</>:'Select a road, channel or junction to inspect it.'}</div>
  <small>© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · Roads {data.snapshot.slice(0,10)}{data.network.summary.channel_context&&<> · Channels via Geofabrik {data.network.summary.channel_context.snapshot.slice(0,10)}</>} · Modified Copernicus DEM GLO-30</small>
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

function usePilotLayer(path){
 const [revision,retry]=useState(0)
 const [state,update]=useState({loading:true})
 useEffect(()=>{
  const controller=new AbortController()
  update({loading:true})
  get(path,controller.signal).then(data=>{
   if(!controller.signal.aborted)update({data})
  }).catch(()=>{
   if(!controller.signal.aborted)update({failed:true})
  })
  return ()=>controller.abort()
 },[path,revision])
 return {...state,retry:()=>retry(n=>n+1)}
}

function LayerNotice({layer,name}){
 return layer.loading?<p>Loading {name}…</p>:<section role="alert">{name} unavailable. <button onClick={layer.retry}>Retry {name}</button></section>
}

function Dashboard({area,areas,profile,user,page,go,target,municipal}){
 const [road,setRoad]=useState(null)
 const [focus,locate]=useState(null)
 const [channel,selectChannel]=useState(null)
 function focusChannel(link){
  selectChannel(link.id)
  setRoad(null)
  locate({road:link})
 }
 const {v,setScenario}=profile
 const [storm,choose]=useState('michaung')
 const streets=usePilotLayer('map/'+area), archive=usePilotLayer('rain/'+area)
 const map=streets.data, events=archive.data
 const summary=map?.network.summary,event=events?.find(e=>e.storm===storm)||events?.[0]
 const total=map?.roads.filter(f=>f.properties.terrain.low_candidate).length
 const [mode,change]=useState('screen')
 useEffect(()=>{
  if(page!=='Map'||!target?.link||target.area!==area||!map)return
  const feature=map.network.features.find(f=>f.id===target.link)
  if(feature){change('screen');focusChannel(feature)}
 },[page,target,map,area])
 const clock=useStormClock(v,page==='Map'&&mode==='screen'&&Boolean(map))
 const overview=page==='Overview', counts=React.useMemo(()=>map&&summarize(map.roads,clock.depth),[map,clock.depth>=50])
 const field=user.role==='investigator'
 return <>
 {!map&&['Overview','Map','Observations','Reports','Simulation'].includes(page)&&<LayerNotice layer={streets} name="Street map"/>}
 {overview&&!field&&<EvaluatorTour roads={map?.roads} area={area}/>}
 {overview&&map&&<div className="stats">{[['Road segments',fmt(map.roads.length)],['Relative lows',fmt(total)],['Channel links incl. buffer',summary.segments||'Unknown'],['Junctions',summary.segments?summary.junctions:'Unknown']].map(([title,value])=><div key={title}>{title}<strong>{value}</strong></div>)}</div>}
 {map&&(overview||page==='Map')&&!summary.segments&&<p className="warning">No channels mapped in this extract. Drainage coverage is unknown.</p>}
 {map&&(overview||page==='Map')&&summary.coverage==='peripheral_only'&&<p className="warning">All mapped channels lie outside this pilot area. Only roads within 250 m of a mapped channel have local distance data. Other roads remain unknown.</p>}
 <main hidden={!overview&&page!=='Map'} className={overview?'overview':'mapPage'}>
  {map&&<MapPanel area={area} counts={counts} clock={clock} mode={mode} change={change} focus={focus} visible={overview||page==='Map'} onRoad={(id,f)=>{if(f.properties.kind==='channel')selectChannel(f.id);locate(null);setRoad(id)}} data={map} v={v} set={setScenario}/>}
  <div className="rail">
   {map&&<section className="distribution"><h2>Segment coverage</h2>
    {user.role==='admin'&&road&&<button onClick={()=>go('Inspections')}>Assign selected road</button>}
    <div className="coverageBar">{Object.entries(bands).map(([k,[name,color]])=><i key={k} style={{width:100*counts[k]/counts.total+'%',background:color}}/>)}</div>
    {Object.entries(bands).map(([k,[name,color]])=><div className="line keyrow" key={k}><span><i style={{background:color}}/>{name}</span><b>{fmt(counts[k])}</b></div>)}
    <button className="jump" onClick={()=>go(road||field||!overview?'Observations':'Map')}>{road?(user.role==='officer'?'Review observations':'Record selected road'):field||!overview?'Open observations':'Explore GIS map'} →</button>
   </section>}
   <section hidden={!overview}><h2>Historical rainfall</h2>
    {!events?<LayerNotice layer={archive} name="Rainfall archive"/>:event?<><select aria-label="Rainfall event" value={event.storm} onChange={e=>choose(e.target.value)}>{events.map(e=><option key={e.storm} value={e.storm}>{Object.hasOwn(labels,e.storm)?labels[e.storm]:e.storm+" · "+e.start}</option>)}</select>
    <Rain key={event.storm} event={event}/></>:<p>No historical datasets enabled for this area.</p>}</section>
   {map&&page==='Map'&&<ChannelStudy canPlan={!field} network={map.network} v={v} selected={channel} focus={focusChannel}/>}
   {map&&page==='Map'&&<Inspection roads={map.roads} focus={item=>{locate(item);setRoad(item.road.id)}}/>}
   {!overview&&<section><h2>Map guide</h2><p>Zoom in and select a road for elevation and channel distance. White points mark channel junctions and endpoints.</p><p>Coverage reflects mapped features. No live flood warnings are issued.</p></section>}
  </div>
 </main>
 {!field&&page==='Inspections'&&<Orders target={target} user={user} street={map?.roads.find(r=>r.id===road)} go={go}/>}
 {(overview||(!field&&page==='Municipal'))&&<Weather municipal={municipal} board={page==='Municipal'} network={map?.network} canPlan={!field} areas={areas} area={area} byArea={profile.byArea} v={v}/>}
 {map&&<div hidden={page!=='Observations'}><Field area={area} inspect={road=>{setRoad(road.id);locate({road});go("Map")}} user={user} map={map} road={road} setRoad={setRoad}/></div>}
 {!field&&<>
 <div hidden={page!=='Simulation'}><Scenario v={v} set={setScenario}/><StormCompare active={page==='Simulation'} v={v} set={setScenario} area={area} roads={map?.roads} inspect={road=>{setRoad(road.id);locate({road});go('Map')}}/><ProfilePanel area={area} profile={profile}/><ScenarioHistory v={v} set={setScenario}/>
 <button className="jump" onClick={()=>go('Optimization')}>Compare interventions →</button><Ponding/><Playground/><SyntheticDemo/></div>
 <section hidden={page!=='Optimization'} className="optPage">
  <div className="line"><b>{v.intensity} mm/h · {v.duration} min · {v.blockage}% blockage · {v.capacity} m³/s</b>
  <button className="jump" onClick={()=>go('Simulation')}>Edit simulation</button></div>
  <RainfallStatus v={v}/>
  <Planner scenario={v}/></section>
 {map&&page==='Reports'&&<Report area={area} map={map} v={v} get={get}/>}</>}
 {(overview||page==='Map')&&<footer>Historical rainfall uses one shared ERA5 grid cell. Changing the hour affects rainfall only. Relative elevation includes buildings and trees. Channel proximity cannot establish drainage capacity.</footer>}
 </>
}

function App({user,logout}){
 const [areas,list]=useState([]),[area,select]=useState('Velachery'),[error,fail]=useState('')
 const [page,navigate]=useState('Overview')
 const [target,point]=useState(null)
 const profile=useProfiles(user,area,areas)
 const feed=useNotices(user.role!=='investigator',page)
 const go=(p,id=null)=>{point(id);navigate(p);window.scrollTo(0,0)}
 useEffect(()=>{get('areas').then(list).catch(e=>fail(e.message))},[])
 const [amount,edit]=useState('20000')
 const municipal={amount,edit,open:(area,link)=>{select(area);go('Map',{area,link})}}
 const titles={Municipal:'Municipal decisions','Data quality':'Data quality',Notifications:"Notifications",Inspections:'Road inspections',Overview:'Drainage overview',Map:'Street screening',Observations:user.role==='officer'?'Review observations':'Field observations',Simulation:'Rainfall simulation',Optimization:'Intervention planning',Reports:'Street reports',Administration:'Administration'}
 return <div className="workspace">
  <Sidebar unread={feed.unread.length} user={user} role={roles[user.role]} page={page} go={go} logout={logout}/>
  <article>
   <div className="line title"><div><small>{roles[user.role]} / Chennai</small><h1>{titles[page]}</h1></div>
   {page!=='Administration'&&page!=='Notifications'&&page!=='Data quality'&&page!=='Municipal'&&<select aria-label="Pilot area" value={area} onChange={e=>select(e.target.value)}>{areas.map(a=><option key={a}>{a}</option>)}</select>}</div>
   {page==='Data quality'&&user.role!=='investigator'&&<Quality go={go}/>}
   {page==='Administration'&&user.role==='admin'&&<Management user={user}/>}
   {page==='Notifications'&&user.role!=='investigator'&&<Notifications feed={feed} open={id=>go('Inspections',id)}/>}
   {error||(profile.status==='loading'?<p>Loading drainage profiles…</p>:profile.status==='error'?
    <p role="alert">Drainage profiles unavailable. <button onClick={profile.retry}>Retry</button></p>:
    <Dashboard municipal={municipal} profile={profile} areas={areas} target={target} user={user} page={page} go={go} key={area} area={area}/>)}
  </article></div>
}
createRoot(document.getElementById('root')).render(<Access>{(user,logout)=><App key={user.name} user={user} logout={logout}/>}</Access>)
