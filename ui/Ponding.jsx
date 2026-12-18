import DrainReplay from './DrainReplay'
import React,{useState} from 'react'
import data from './ponding.json'
import {replay,depthPlan} from './ponding.mjs'
import './ponding.css'

const names={forest:'Random Forest',boost:'XGBoost'}
const labels=['Rainfall pattern','Catchment area','Runoff fraction','Drain capacity','Blockage','Storage area','Road elevation']
const scale=Math.max(...data.forestDrops,...data.boostDrops)
export default function Ponding(){
 const [storm,setStorm]=useState(0)
 const [site,setSite]=useState(0)
 const [custom,toggle]=useState(false)
 const saved=replay(data,storm,site)
 const {total,models}=saved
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
  <small>SIMULATION ONLY · {custom?'CUSTOM INPUTS':'400 HELD-OUT CASES'}</small>
  <h2>Will water reach {data.threshold} cm above the road?</h2>
  <p>Explore fictional sites with a full hour of known rain. These models do not predict flooding in Chennai. These controls are independent of the map.</p>
  <button type="button" onClick={()=>toggle(!custom)}>{custom?'Back to saved cases':'Try custom inputs'}</button>
  {custom?<Custom values={[...data.storms[storm],area,Math.round(runoff*100),cap,blockage,storage,elevation]}/>:<>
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
  <Comparison result={saved} blockage={blockage}/>
  </>}
  <details><summary>Which inputs mattered across the 400 saved cases?</summary>
   <p>Mean F1 points lost over 20 shuffles per input. Longer bars indicate greater model reliance. All four rainfall intervals move together.</p>
   {labels.map((label,i)=><div key={label} className="pondMetric"><b>{label}</b>
    {models.map(({key})=><div key={key} className={key}><span>{names[key]}</span>
     <i aria-hidden="true" style={{width:100*data[key+'Drops'][i]/scale+'%'}}/>
     <span>{data[key+'Drops'][i].toFixed(2)}</span></div>)}
   </div>)}
  </details>
 </section>
}


function Comparison({result,blockage}){
 const {models,depth,clearDepth}=result
 return <>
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
 </>
}

const fields=[
 ...['0–15','15–30','30–45','45–60'].map(t=>['Rain '+t+' min (mm)',0,120,1]),
 ['Catchment (ha)',.5,3,.1],['Runoff (%)',35,95,1],['Clear capacity (m³/s)',.05,.4,.01],
 ['Blockage (%)',0,90,1],['Storage area (m²)',500,2500,1],['Road above basin bed (cm)',0,30,1]
]
function Custom({values}){
 const [draft,set]=useState(values)
 const [result,show]=useState(null)
 const [busy,wait]=useState(false)
 const [error,fail]=useState('')
 const rain=draft.slice(0,4).map(Number)
 const total=rain.reduce((x,y)=>x+y,0)
 const [area,runoff,capacity,blockage,storage,elevation]=draft.slice(4).map(Number)
 function edit(next){set(next);show(null);fail('')}
 async function run(event){
  event.preventDefault()
  if(busy||total>120)return
  wait(true);fail('');show(null)
  try{
   const response=await fetch('/api/ponding',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({rain,area,runoff,capacity,blockage,storage,elevation})})
   if(!response.ok)throw Error()
   show(await response.json())
  }catch{
   fail('Could not run the models. Check the local server and model dependencies, or return to saved cases.')
  }finally{wait(false)}
 }
 return <>
  <form onSubmit={run}>
   <p>Start from the selected case. Enter rainfall totals for each quarter hour. The first run prepares both models locally.</p>
   <fieldset className="pondFields" disabled={busy}>
    <legend>One-hour storm and drain settings</legend>
    {fields.map(([label,min,max,step],i)=><label key={label}>{label}
     <input type="number" required min={min} max={max} step={step} value={draft[i]}
      onChange={e=>edit(draft.map((v,j)=>i===j?e.target.value:v))}/>
     <span>{min}–{max}</span>
    </label>)}
   </fieldset>
   <p role="status">{total} mm total · {total>120?'Reduce rainfall to 120 mm or less.':'120 mm maximum'}</p>
   <button disabled={busy||total>120}>{busy?'Calculating…':'Run both models'}</button>{' '}
   <button type="button" disabled={busy} onClick={()=>edit(values)}>Reset inputs</button>
  </form>
  {error&&<p role="alert">{error}</p>}
  {result&&<><Comparison result={result} blockage={blockage}/><DepthPlanner options={result.repairs} storm={{rain,area,runoff,storage,elevation}}/></>}
 </>
}

const rupees=n=>'₹'+n.toLocaleString('en-IN')
const cm=n=>n>0&&n<.01?'<0.01 cm':n.toFixed(2)+' cm'
function DepthPlanner({options,storm}){
 const [budget,price]=useState('20000')
 const [target,aim]=useState(80)
 const valid=budget!==''&&Number.isSafeInteger(+budget)&&+budget>=0
 const plan=valid?depthPlan(options,+budget,target):null
 return <section className="depthPlanner" aria-label="Peak depth repair planner">
  <h3>Which repair meets your depth target?</h3>
  <p>Compare six options under the same simulated storm. Prices are illustrative. The water balance determines peak depth independently of the model scores.</p>
  <div className="pondPair">
   <label>Repair budget (₹)<input type="number" value={budget} min="0" step="1" onChange={e=>price(e.target.value)}/></label>
   <label>Reduce peak depth by {target}%<input type="range" min="0" max="100" aria-label="Peak depth reduction" value={target} onChange={e=>aim(+e.target.value)}/></label>
  </div>
  {!plan?<p role="alert">Enter a non-negative whole rupee amount.</p>:<>
   <div className="depthPick" role="status">
    <b>{plan.pick.meets?'Lowest cost meeting target':'Best affordable result · target missed'}</b>
    <h3>{plan.pick.name} · {rupees(plan.pick.cost)}</h3>
    <p>Peak {cm(plan.baseline)} → {cm(plan.pick.depth)} · {rupees(+budget-plan.pick.cost)} left</p>
    {!plan.baseline?<p>No simulated water above the road to reduce.</p>:<p>Target peak ≤ {cm(plan.limit)}. Reduction achieved {((1-plan.pick.depth/plan.baseline)*100).toFixed(1)}%.</p>}
    {!plan.cheapest?<p>None of these options reaches the target at any budget.</p>:
     !plan.cheapest.affordable&&<p>Another {rupees(plan.cheapest.cost-budget)} would fund {plan.cheapest.name} and meet the target.</p>}
   </div>
   <DrainReplay storm={storm} plan={plan}/>
   <details><summary>Compare all six options</summary>
    {plan.rows.map(row=><p key={row.name}><b>{row.name}</b> · {rupees(row.cost)} · {cm(row.depth)} · {row.meets?'Meets target':'Misses target'}{!row.affordable?' · Over budget':''}</p>)}
    <p>Cleaning halves blockage. Desilting removes 90% of it. An upgrade adds 0.10 m³/s of clear capacity. Validate costs and effects locally before planning work.</p>
   </details>
  </>}
 </section>
}
