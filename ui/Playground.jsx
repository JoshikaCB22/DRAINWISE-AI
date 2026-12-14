import React,{useState} from 'react'
import grid from './playground.json'

const controls=[['Rain in the last hour','mm'],['Height relative to surroundings','m'],['Channel density','km/km²']]
const models={random_forest:'Random Forest',xgboost:'XGBoost'}
const initial=[30,0,2]
const position=values=>values.reduce((n,v,i)=>n*grid.axes[i].length+grid.axes[i].indexOf(v),0)

export default function Playground(){
 const [values,set]=useState(initial)
 const [base,pin]=useState(initial)
 if(grid.mode!=='SYNTHETIC TEST ONLY')return null
 return <section className="demo playground" aria-label="Prediction playground">
  <small>SYNTHETIC ONLY · FICTIONAL STREET</small>
  <div className="line"><h2>Prediction playground</h2>
   <button className="jump" onClick={()=>{set(initial);pin(initial)}}>Reset playground</button></div>
  <p>Move a slider to compare two models. These scores come from fictional training data and cannot predict flooding on real streets.</p>
  <div className="playGrid">
   <div>{controls.map(([name,unit],i)=>{
    const axis=grid.axes[i]
    return <label key={name}>{name} <b>{values[i]} {unit}</b>
     <input type="range" aria-label={name} aria-valuetext={values[i]+' '+unit}
      min={axis[0]} max={axis.at(-1)} step={axis[1]-axis[0]} value={values[i]}
      onChange={e=>set(values.map((v,j)=>i===j?Number(e.target.value):v))}/>
    </label>
   })}
   <button className="jump" onClick={()=>pin(values)}>Use current settings as baseline</button>
   </div>
   <div aria-live="polite">{Object.entries(models).map(([id,title])=>{
    const scores=grid.scores[id], score=scores[position(values)]
    const change=(score-scores[position(base)])*100
    return <div className="evidence" key={id}>
     <b>{title}</b>
     <div>Flood score · {(score*100).toFixed(2)}% · {score>=.5?'Flooded':'Dry'}</div>
     <meter min="0" max="1" value={score} aria-label={title+' playground score'}/>
     <small>{change>0?'+':''}{change.toFixed(2)} percentage points vs baseline</small>
    </div>
   })}</div>
  </div>
  <p>Baseline · {base[0]} mm rain · {base[1]} m relative height · {base[2]} km/km² channel density</p>
  <details><summary>How these scores work</summary>
   <p>Each setting selects one of 756 precomputed model results. Scores of 50% or higher count as flooded. Scores can stay flat or move unexpectedly between settings. Changes do not establish cause and effect.</p>
   <p>Rain totals are {values[0]+25} mm over three hours and {values[0]+45} mm over six hours. Fixed inputs include a 15 m surface elevation, 2% grade, 400 m to a channel, 65% built-up cover and 600 m to permanent water. The other simulation controls and pilot area are independent.</p>
  </details>
 </section>
}
