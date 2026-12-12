import React,{useEffect,useMemo,useState} from 'react'
import {bands} from './screen.mjs'
import {csv,filterRows,quality,ranking,summary} from './report.mjs'

function download(rows,v){
 const url=URL.createObjectURL(new Blob(['\ufeff',csv(rows,v)],{type:'text/csv;charset=utf-8'}))
 const a=document.createElement('a')
 a.href=url
 a.download='Drainwise-screening.csv'
 a.click()
 setTimeout(()=>URL.revokeObjectURL(url),1000)
}

export default function Report({area,map,v,get}){
 const [layers,set]=useState(null)
 const [region,choose]=useState(area)
 const [band,filter]=useState('')
 const [text,search]=useState('')
 const [page,go]=useState(0)
 const [error,fail]=useState(false)
 const depth=v.intensity*v.duration/60
 useEffect(()=>{
  const c=new AbortController()
  async function load(){
   const names=await get('areas',c.signal)
   const result=await Promise.all(names.map(async name=>[name,name===area?map:await get('map/'+name,c.signal)]))
   if(!c.signal.aborted)set(Object.fromEntries(result))
  }
  load().catch(()=>{if(!c.signal.aborted)fail(true)})
  return ()=>c.abort()
 },[area,map,get])
 const ranked=useMemo(()=>layers?ranking(Object.values(layers).flatMap(m=>m.roads),depth):[],[layers,depth>=50])
 const rows=filterRows(ranked,region,band,text)
 const pages=Math.max(1,Math.ceil(rows.length/10)),index=Math.min(page,pages-1)
 if(error)return <section role="alert">Area comparison unavailable. Check the pilot layers and reload.</section>
 if(!layers)return <section>Preparing the street report…</section>
 function table(items,cls){
  return <div className={cls}><table><thead><tr><th>Rank</th><th>Street and segment</th><th>Screening</th><th>Relative height</th><th>Channel distance</th><th>Coverage</th></tr></thead>
   <tbody>{items.map(({id,p,rank,band})=><tr key={id}>
    <td>{rank??'—'}</td><td><b>{p.name||'Unnamed'}</b><br/><a href={'https://www.openstreetmap.org/way/'+p.osm_way}>{id}</a></td>
    <td>{bands[band][0]}</td><td>{p.terrain.relative_m==null?'—':p.terrain.relative_m+' m'}</td>
    <td>{p.channel_distance_m==null?'—':p.channel_distance_m+' m'}</td><td>{quality(p)}</td>
   </tr>)}</tbody></table></div>
 }
 return <section className="report">
  <div className="line"><h2>Street assessment · Chennai</h2><div className="actions">
   <button disabled={!rows.length} onClick={()=>download(rows,v)}>Download CSV</button>
   <button onClick={()=>window.print()}>Print assessment</button></div></div>
  <p>Scenario · {v.intensity} mm/h for {v.duration} minutes ({Number(depth.toFixed(2))} mm). Screening for field review only. No flood probability or safety rating.</p>
  <div className="comparisons">{Object.entries(layers).map(([name,m])=>{
   const s=summary(m.roads,depth)
   return <div key={name}><b>{name}</b><strong>{s.eligible?s.review+' for review':'Insufficient data'}</strong>
    <div className="coverage"><i style={{width:100*s.eligible/s.total+'%'}}/></div>
    {s.eligible} of {s.total} screenable · {s.unknown} incomplete<br/><small>OSM · {m.snapshot.slice(0,10)}</small></div>
  })}</div>
  <p>Ranks cover all pilot windows. Among review candidates, lower relative elevations come first. Segment IDs break ties. The cards show full areas regardless of table filters.</p>
  <div className="filters" onChange={()=>go(0)}>
   <input type="search" aria-label="Search street or ID" placeholder="Search street or segment ID" value={text} onChange={e=>search(e.target.value)}/>
   <select aria-label="Report area" value={region} onChange={e=>choose(e.target.value)}><option value="">All pilot areas</option>{Object.keys(layers).map(n=><option key={n}>{n}</option>)}</select>
   <select aria-label="Report category" value={band} onChange={e=>filter(e.target.value)}><option value="">All categories</option>{Object.entries(bands).map(([key,[name]])=><option key={key} value={key}>{name}</option>)}</select>
  </div>
  <div className="line pager"><b>{rows.length} matching segments</b><div className="actions"><button disabled={!index} onClick={()=>go(index-1)}>Previous</button> {index+1} / {pages} <button disabled={index+1>=pages} onClick={()=>go(index+1)}>Next</button></div></div>
  {table(rows.slice(index*10,index*10+10),'reportTable')}
  <div className="paper"><p>{region||'All areas'} · {bands[band]?.[0]||'All categories'} · Search {text||'all'} · First {Math.min(rows.length,20)} of {rows.length} matches</p>
   {table(rows.slice(0,20),'printTable')}</div>
  <p>Review criteria require at least 50 mm of scenario rain, a relative height of −2 m or lower and mapped channel distance over 250 m. Missing data or a search radius crossing the map edge excludes a segment. Coverage indicates input availability only.</p>
  <small>© OpenStreetMap contributors · ODbL · Modified Copernicus DEM GLO-30 · CSV includes every filtered row. Print includes up to 20.</small>
 </section>
}
