import React,{useEffect,useRef,useState} from 'react'
import {Street} from './DrainReplay'
import {summary} from './report.mjs'
import {example,position,stops} from './tour.mjs'
import data from './ponding.json'
import './tour.css'

const titles=['Screen streets','Compare models','Watch drainage','Choose a repair']
const {storm,result,plan}=example(data)
const money=x=>'₹'+x.toLocaleString('en-IN')

export default function EvaluatorTour({roads,area,preview=false}){
 const [open,setOpen]=useState(false)
 return <div className="tourLaunch">
  <button type="button" onClick={()=>setOpen(true)}>{preview?<><svg width="13" height="13" viewBox="0 0 12 12" aria-hidden="true"><path d="M2 1L11 6L2 11Z" fill="currentColor"/></svg> Start demo</>:'▶ Start guided demo'}</button>
  {!preview&&<span>60 seconds · Street screening to repair planning</span>}
  {open&&<Tour preview={preview} roads={roads} area={area} close={()=>setOpen(false)}/>}
 </div>
}

function Tour({roads,area,close,preview}){
 const dialog=useRef(null)
 const [time,seek]=useState(0)
 const [playing,play]=useState(()=>!window.matchMedia('(prefers-reduced-motion: reduce)').matches)
 const {step,fraction,minute}=position(time)
 // December 2026 Velachery snapshot from DEMO_AUDIT.md.
 const counts=React.useMemo(()=>preview?{total:2811,review:135,unknown:9}:
  roads?.length?summary(roads,90):null,[preview,roads])
 useEffect(()=>{
  const modal=dialog.current
  modal.showModal()
  const hide=()=>{if(document.hidden)play(false)}
  document.addEventListener('visibilitychange',hide)
  return ()=>{document.removeEventListener('visibilitychange',hide);modal.close()}
 },[])
 useEffect(()=>{
  if(!playing||time>=60)return
  let last=performance.now()
  const timer=setInterval(()=>{
   const now=performance.now(),delta=(now-last)/1000
   last=now
   seek(t=>Math.min(60,t+delta))
  },60)
  return ()=>clearInterval(timer)
 },[playing,time===60])
 function jump(i){seek(stops[i])}
 return <dialog className="dwTour" ref={dialog} onCancel={close} aria-label="Drainwise guided demo">
  <div className="tourHead">
   <b>DRAINWISE AI · {step+1} / 4</b>
   <button onClick={close}>Exit demo</button>
  </div>
  <div className="tourNav">{titles.map((title,i)=>
   <button key={title} aria-current={step===i?'step':undefined} onClick={()=>jump(i)}>{title}</button>)}</div>
  <progress value={fraction} max="1" aria-label="Current step progress"/>
  <div className="tourBody" key={step}>
   <small>{step===0?(preview?'VELACHERY · DEC 2026 SNAPSHOT':area+' · MAP SCREENING'):'SIMULATION ONLY · STORM 20 / SITE 17'}</small>
   {step===0&&<>
    <h2>Which roads deserve a closer look?</h2>
    <p>With {preview?60:90} mm of rain, the screening rule flags roads at least 2 m below nearby terrain and more than 250 m from a mapped channel.</p>
    {counts?<div className="tourTiles">{[[counts.total,'road segments'],[counts.review,'review first'],[counts.unknown,'incomplete data']].map(([n,t])=>
     <div key={t}><strong>{n.toLocaleString('en-IN')}</strong>{t}</div>)}</div>:<p>Road data unavailable. The remaining steps work with saved examples.</p>}
    <p>Missing data leaves risk unknown. Next, we switch to a fictional site with {preview?'90 mm of rain':'the same rainfall total'}.</p>
   </>}
   {step===1&&<>
    <h2>Will water reach 10 cm?</h2>
    <p>Four 15-minute periods bring {storm.rain.join(', ')} mm of rain. Both models see the full hour and a drain with {plan.rows[0].blockage}% blockage.</p>
    <div className="tourTiles">{result.models.map((m,i)=><div key={m.key}>
     {i?'XGBoost':'Random Forest'}<strong>{m.score.toFixed(2)}%</strong>{m.prediction?'Predicts ≥ 10 cm':'Predicts below 10 cm'}</div>)}</div>
    <p>The water balance gives a peak of {result.depth.toFixed(2)} cm. These saved scores describe a synthetic case and cannot predict flooding in Chennai.</p>
   </>}
   {step===2&&<>
    <h2>Same rain, different drainage</h2>
    <input type="range" min="0" max="60" aria-label="Demo storm minute" value={Math.round(minute)} onChange={e=>{play(false);seek(Math.min(45.999,26+Number(e.target.value)/3))}}/>
    <p>Minute {Math.round(minute)} of 60 · Blue shows water above the road. Orange shows blockage.</p>
    <div className="drGrid">{[plan.rows[0],plan.pick].map((o,i)=>
     <Street key={o.name} title={i?'After repair':'Before'} option={o} storm={storm} time={minute} scale={plan.baseline}/>)}</div>
   </>}
   {step===3&&<>
    <h2>{plan.pick.name} meets the target for {money(plan.pick.cost)}</h2>
    <p>With ₹20,000 available, the goal is an 80% reduction in peak depth, down to {plan.limit.toFixed(2)} cm or less.</p>
    {plan.rows.map(o=><div key={o.name} className={'tourRow'+(o===plan.pick?' chosen':'')}>
     <span>{o.name}</span><b>{money(o.cost)}</b><span>{o.depth.toFixed(2)} cm</span></div>)}
    <p>{money(plan.pick.cost)} is the lowest qualifying cost. Prices and effects are illustrative. Confirm local conditions before planning work.</p>
   </>}
  </div>
  <div className="tourFoot">
   <button disabled={step===0} onClick={()=>jump(step-1)}>Back</button>
   <button onClick={()=>{if(time===60){seek(0);play(true)}else play(!playing)}}>{time===60?'Replay demo':playing?'Pause':'Resume'}</button>
   <button onClick={()=>step===3?close():jump(step+1)}>{step===3?'Finish':'Next'}</button>
  </div>
 </dialog>
}
