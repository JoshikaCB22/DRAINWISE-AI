import RepairPanel from './RepairPanel'
import React,{useState,useMemo} from 'react'
import {channelLinks,clearing} from './channelStudy.mjs'
import './channelStudy.css'

const fmt=x=>x>0&&x<.01?'< 0.01':x.toLocaleString('en-IN',{maximumFractionDigits:2})

function Example({link,v,canPlan}){
 const [reverse,flip]=useState(false)
 const [override,adjust]=useState(null)
 const blockage=override??v.blockage
 const {before,after,reduction,passing}=clearing(v,blockage)
 const {first_node,last_node}=link.properties
 const direction=reverse?'B → A':'A → B'
 return <>
  <h3>Example flow · {direction}</h3>
  <p>Direction and obstruction are hypothetical. Reversing the arrow swaps the assumed inlet and outlet only.</p>
  <svg viewBox="0 0 300 80" role="img" aria-label={passing?'Example flow '+direction:'No flow through example drain'}>
   <rect width="300" height="80" rx="10" fill="#103346"/>
   <path d="M38 18H262M38 62H262" stroke="#90afbc" strokeWidth="3"/>
   <g transform={reverse?'translate(300 0) scale(-1 1)':undefined}>
    {passing>0&&<g stroke="#55e4cd" fill="none">
     <path className="flowTrace" d="M40 40H260" strokeWidth="3" strokeDasharray="9 8"/>
     <path d="M85 31l10 9-10 9M220 31l10 9-10 9" strokeWidth="4"/>
    </g>}
   </g>
   <rect x="138" width="24" y={62-44*blockage/100} height={44*blockage/100} fill="#ffba64"/>
   <g fill="white" textAnchor="middle" fontWeight="bold"><text x="20" y="45">A</text><text x="280" y="45">B</text></g>
  </svg>
  <small>OSM nodes · A {first_node} · B {last_node}</small>
  <button onClick={()=>flip(!reverse)}>Reverse example direction</button>
  <label>Assumed blockage · {blockage}%
   <input type="range" aria-label="Assumed channel blockage" min="0" max="100" value={blockage} onChange={e=>adjust(+e.target.value)}/>
  </label>
  <div className="flowButtons">
   <button onClick={()=>adjust(0)}>Clear blockage</button>
   <button onClick={()=>adjust(null)}>Reset to {v.blockage}%</button>
  </div>
  <div className="flowTotals" role="status">
   <b>Excess runoff · full storm</b>
   <div>Current <strong>{fmt(before.volume)} m³</strong></div>
   <div>After clearing <strong>{fmt(after.volume)} m³</strong></div>
   <div>Reduction <strong>{fmt(reduction)} m³</strong></div>
   {!passing&&<small>No flow through this example drain.</small>}
   {after.overload>0&&<small>Runoff still exceeds the clear drain’s capacity.</small>}
  </div>
  <small>Uses {v.intensity} mm/h for {v.duration} min, {v.area} ha, {v.runoff}% runoff and {v.capacity} m³/s clear capacity. This single-drain calculation excludes downstream effects. Changes here stay local.</small>
  {canPlan&&<RepairPanel scenario={{...v,blockage}}/>}
 </>
}

export default function ChannelStudy({network,v,selected,focus,canPlan}){
 const links=useMemo(()=>channelLinks(network.features),[network])
 const link=links.find(f=>f.id===selected)??links[0]
 if(!link)return <section><h2>Drainage bottlenecks</h2><p>No channel lines mapped here. Connectivity is unknown.</p></section>
 const p=link.properties
 return <section className="channelStudy" aria-label="Drainage bottlenecks">
  <h2>Drainage bottlenecks</h2>
  <p>Choose a channel on the map or review links ranked by the number of node pairs that would lose their connection.</p>
  <select aria-label="Mapped channel" value={link.id} onChange={e=>focus(links.find(f=>String(f.id)===e.target.value))}>
   {links.map(f=><option key={f.id} value={f.id}>{f.properties.separated_pairs} pairs · {f.properties.name||'Channel'} · {f.id}</option>)}
  </select>
  <button onClick={()=>focus(link)}>Locate channel</button>
  <p>{p.cut_link?'Removing this link disconnects '+p.separated_pairs+' node pairs in the mapped network.':'An alternative mapped connection remains if this link is removed.'} Actual blockage, capacity and flow direction are unknown.</p>
  <Example canPlan={canPlan} key={link.id} link={link} v={v}/>
 </section>
}
