import React,{useState} from 'react'
import {compareYears,coverageGroup,coverageStats} from './hotspotAnalysis.mjs'
import './hotspotAnalysis.css'

const groups=[
 ['review','Review first nearby','#ff9386'],
 ['other','Screenable, none flagged','#6be2cc'],
 ['unknown','All nearby roads incomplete','#c5adff'],
 ['outside','No roads in range','#acc1cf']
]

export default function HotspotAnalysis({rows,area,depth,radius,choose,showPair,clearPair}){
 const [limit,update]=useState(250)
 const [group,filter]=useState('all')
 const {earlier,later,matches,distinct}=compareYears(rows,limit)
 const counts=coverageStats(rows)
 const filtered=rows.filter(r=>group==='all'||coverageGroup(r)===group)
 return <details className="hotAnalysis">
  <summary>Hotspot analysis · {area}</summary>
  <div className="hotColumns">
   <div>
    <h3>Street screening gaps</h3>
    <p>Both years · {rows.length} records · {radius} m road radius · {Number(depth.toFixed(2))} mm simulated rain</p>
    <div className="hotStrip" aria-hidden="true">{groups.map(([id,,color])=>
     <i key={id} style={{background:color,flex:counts[id]}}/>)}</div>
    {groups.map(([id,label,color])=><button key={id} aria-pressed={group===id}
     onClick={()=>filter(group===id?'all':id)}>
     <span><i style={{background:color}}/>{label}</span><b>{counts[id]}</b>
    </button>)}
    <label>Inspect a record · {filtered.length} shown
     <select value="" aria-label="Inspect hotspot record" onChange={e=>choose(e.target.value)}>
      <option value="" disabled>Choose a location</option>
      {filtered.map(p=><option key={p.key} value={p.key}>{p.year} #{p.id} · {p.name}</option>)}
     </select>
    </label>
    <p>Choose a category to filter this list. Select it again to clear. Missing coverage cannot establish a dry street.</p>
   </div>
   <div>
    <h3>Locations across years</h3>
    <p>2015 · {earlier} records &nbsp; 2020 · {later} records</p>
    <label>Distance between archive points
     <select aria-label="Cross-year distance" value={limit} onChange={e=>{clearPair();update(+e.target.value)}}>
      {[100,250,500].map(m=><option key={m} value={m}>{m} m</option>)}
     </select>
    </label>
    {!earlier||!later?<p>Both years need records in this area for a comparison.</p>:<>
     <p>{matches.length} of {later} points from 2020 are within {limit} m of their nearest 2015 point. Distinct earlier points matched · {distinct}.</p>
     <div className="hotMatches">{matches.map(({point,prior,distance})=>
      <button key={point.key} onClick={()=>showPair(point,prior)}>
       <span>{point.name} (2020) ↔ {prior.name} (2015)</span><b>{Math.round(distance)} m</b>
      </button>)}</div>
     <p>Choose a pair to see both markers. Several points may share an earlier neighbour. Proximity alone cannot confirm repeat flooding.</p>
    </>}
   </div>
  </div>
 </details>
}
