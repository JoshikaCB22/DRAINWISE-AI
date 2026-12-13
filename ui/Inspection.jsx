import React,{useMemo,useState} from 'react'
import {shortlist} from './inspection.mjs'
import grid from './radar-grid.json'
import water from './water-grid.json'

export default function Inspection({roads,focus}){
 const groups=useMemo(()=>['3','4'].map(code=>shortlist(roads,grid,water,code)),[roads])
 const [direction,choose]=useState(groups[0].length?0:1)
 const [filter,set]=useState('all')
 const rows=groups[direction].filter(r=>filter==='all'||(filter==='low'?r.low:filter==='check'?r.check:r.unmarked>0))
 return <section className="inspection">
  <h2>Field inspection</h2>
  <p>Roads crossing October 2024 radar blocks with a change of at least 3 dB in both channels. Neither direction confirms flooding.</p>
  <p>{groups[0].length} decreases · {groups[1].length} increases</p>
  <label>Radar change<select value={direction} onChange={e=>choose(+e.target.value)}>
   {groups.map((g,i)=><option key={i} value={i}>{i?'Increased':'Decreased'} · {g.length} segments</option>)}
  </select></label>
  <label>Inspection filter<select value={filter} onChange={e=>set(e.target.value)}>
   <option value="all">All crossings</option><option value="unmarked">Any block without mapped water</option>
   <option value="low">Relative lows</option><option value="check">All three checks</option>
  </select></label>
  <small>Three checks apply to the same road. At least one changed block has no mapped permanent water in 2021, the road is at least 2 m below nearby terrain and the nearest mapped channel is over 250 m from its midpoint.</small>
  <p aria-live="polite">{rows.length} matching {rows.length===1?"segment":"segments"}</p>
  {!groups[direction].length&&<p>No direct crossings in this area. Check the other direction for additional observations.</p>}
  <div className="inspectionList">{rows.map(({road,total,unmarked,distance,check,point})=>{
   const p=road.properties
   return <button key={road.id} onClick={()=>focus({road,point})}>
    <b>{p.name||'Unnamed road'} · {road.id}</b>
    <span>{total} changed blocks · {unmarked} without mapped water</span>
    <span>Relative elevation {p.terrain.relative_m==null?'unavailable':p.terrain.relative_m+' m'} · {distance==null?'Channel coverage incomplete':distance+' m to channel'}</span>
    <strong>{check?'All three checks · ':''}Locate road →</strong>
   </button>
  })}</div>
 </section>
}
