import RainfallStatus from './RainfallStatus'
import {diagnose} from './drainDiagnosis.mjs'
import React from 'react'
import {controls,initial,simulate} from './scenario.mjs'

const display=(x,d=2)=>x>0&&x<10**-d?'< '+(10**-d).toFixed(d):
 x.toLocaleString('en-IN',{maximumFractionDigits:d})

export default function Scenario({v,set}){
 const r=simulate(v)
 const {kind,avoided}=diagnose(r)
 const scale=Math.max(r.available,r.inflow,.000001)
 return <section className="scenario" aria-label="Drainage simulation">
  <div className="line"><h2>What if it rains?</h2>
   <button onClick={()=>set(initial)}>Reset example</button></div>
  <p>Explore one hypothetical drain. Intensity and duration also update the street screening map. Other settings apply only to this example drain.</p>
  <RainfallStatus v={v}/>
  <div className="simulation">
   <div className="controls">{controls.map(([key,label,unit,min,max,step])=>
    <label key={key}><span>{label}</span><b>{v[key]} {unit}</b>
     <input type="range" aria-label={label} aria-valuetext={v[key]+' '+unit} min={min} max={max} step={step}
       value={v[key]} onChange={e=>set({...v,[key]:Number(e.target.value)})}/>
    </label>)}</div>
   <div className="result" aria-live="polite">
    <small>{r.overload?'INFLOW EXCEEDS CAPACITY':'NO MODELLED EXCESS'}</small>
    <strong>{display(r.volume)} m³</strong>
    <div>Excess runoff over {v.duration} minutes</div>
    {[['Incoming runoff',r.inflow],['Available capacity',r.available]].map(([label,x],i)=>
     <div key={label} className="meter">
      <div className="line">{label}<b>{display(x,5)} m³/s</b></div>
      <div><div style={{width:100*x/scale+'%',background:i?'#48deca':'#ffc466'}}/></div>
     </div>)}
    <div>Total rainfall {display(r.depth)} mm · Excess rate {display(r.overload,5)} m³/s</div>
    <div className="compare">
     <b>{{
      within:'No excess under these settings',
      blockage:'Blockage limits the drain',
      mixed:'Blockage and capacity both matter',
      capacity:'Inflow exceeds even the clear drain’s capacity'
     }[kind]}</b>
     {kind==='within'?<p>The drain can handle the simulated inflow. Try heavier rain to check its limit.</p>:<>
      <p>At 0% blockage, clearing would avoid {display(avoided)} m³ and leave {display(r.clearVolume)} m³ of excess under the same rain.</p>
      {kind!=='capacity'&&<p>Inspect for debris or silt before considering cleaning.</p>}
      {kind!=='blockage'&&<p>Even after clearing, the drain would need another {display(r.clearVolume/(v.duration*60),5)} m³/s of capacity. Check drain dimensions and compare an upgrade or reduced runoff.</p>}
     </>}
     <small>Simulation only. Confirm local conditions in the field.</small>
    </div>
   </div>
  </div>
  <details><summary>How the calculation works</summary>
   <p>Each millimetre of rain on one hectare delivers 10 m³ of water. Intensity, area and the runoff fraction determine how much reaches the drain each second. The example assumes that 40% blockage removes 40% of capacity. Duration changes the accumulated volume while rates stay constant.</p>
   <p>Excess volume = max(0, incoming rate − available capacity) × duration in seconds. This assumes immediate runoff without storage, routing or downstream effects. It cannot predict street flooding, water depth or safety.</p>
  </details>

 </section>
}
