import React,{useState} from 'react'
import data from './ponding.json'
import {replay} from './ponding.mjs'
import './ponding.css'

const names={forest:'Random Forest',boost:'XGBoost'}
const labels=['Rainfall pattern','Catchment area','Runoff fraction','Drain capacity','Blockage','Storage area','Road elevation']
const scale=Math.max(...data.forestDrops,...data.boostDrops)
export default function Ponding(){
 const [storm,setStorm]=useState(0)
 const [site,setSite]=useState(0)
 const {models,depth,clearDepth,total}=replay(data,storm,site)
 const [area,runoff,cap,blockage,storage,elevation]=data.sites[site]
 function disagree(){
  const n=data.sites.length
  for(let step=1;step<=data.forest.length;step++){
   const i=(storm*n+site+step)%data.forest.length
   if(data.forest[i][2]!==data.boost[i][2]){
    setStorm(Math.floor(i/n));setSite(i%n);break
   }
  }
 }
 return <section className="pond" aria-label="Ponding model comparison">
  <small>SIMULATION ONLY · 400 HELD-OUT CASES</small>
  <h2>Will water reach {data.threshold} cm above the road?</h2>
  <p>Explore fictional sites with a full hour of known rain. Scores come from saved model runs and do not predict flooding in Chennai. These controls are independent of the map.</p>
  <div className="pondPair">
   <label>Storm pattern<select value={storm} onChange={e=>setStorm(+e.target.value)}>
    {data.storms.map((r,i)=><option key={i} value={i}>Storm {i+1} · {r.reduce((a,b)=>a+b)} mm</option>)}
   </select></label>
   <label>Simulated site<select value={site} onChange={e=>setSite(+e.target.value)}>
    {data.sites.map((s,i)=><option key={i} value={i}>Site {i+1} · {s[3]}% blocked</option>)}
   </select></label>
  </div>
  <p>{total} mm in four 15-minute intervals · {data.storms[storm].join(' / ')} mm</p>
  <p>{area} ha · {Math.round(runoff*100)}% runoff · {cap} m³/s clear capacity · {storage} m² storage area · road {elevation} cm above basin bed</p>
  <button type="button" onClick={disagree}>Next model disagreement</button>
  <div aria-live="polite">
   <h3>Simulated peak · {depth.toFixed(2)} cm</h3>
   <p>{depth>=data.threshold?'Reaches':'Below'} the threshold. With blockage reduced from {blockage}% to zero, the water balance gives {clearDepth.toFixed(2)} cm.</p>
   <div className="pondPair">{models.map(m=><article key={m.key} className={m.key}>
    <b>{names[m.key]}</b>
    <h3>{m.score.toFixed(2)}% score</h3>
    <p>{m.prediction?'Predicts threshold reached':'Predicts below threshold'} · {m.correct?'matches simulation':'disagrees with simulation'}</p>
    <p>With only blockage removed, the score {m.cleared===m.score?'stays at':m.cleared>m.score?'rises to':'falls to'} {m.cleared.toFixed(2)}%.</p>
   </article>)}</div>
  </div>
  <p>Both classifiers use a 50% decision boundary. Scores are rounded and have no real-world probability calibration.</p>
  <details><summary>Which inputs mattered across all 400 cases?</summary>
   <p>Mean F1 points lost over 20 shuffles per input. Longer bars indicate greater model reliance. All four rainfall intervals move together.</p>
   {labels.map((label,i)=><div key={label} className="pondMetric"><b>{label}</b>
    {models.map(({key})=><div key={key} className={key}><span>{names[key]}</span>
     <i aria-hidden="true" style={{width:100*data[key+'Drops'][i]/scale+'%'}}/>
     <span>{data[key+'Drops'][i].toFixed(2)}</span></div>)}
   </div>)}
  </details>
 </section>
}
