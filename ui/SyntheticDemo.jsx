import React,{useState} from 'react'
import demo from './synthetic.json'

const models={random_forest:'Random Forest',xgboost:'XGBoost'}
const names=['Rain over 1 h (mm)','Rain over 3 h (mm)','Rain over 6 h (mm)','Surface (m)',
 'Relative height (m)','Grade (%)','Channel distance (m)','Channel density (km/km²)',
 'Built-up cover (%)','Water distance (m)']
const percent=n=>(100*n).toFixed(1)+'%'
const label=y=>y?'Flooded':'Dry'

export default function SyntheticDemo(){
 const [index,select]=useState(0)
 const [errorsOnly,filter]=useState(false)
 const cases=demo.cases.filter(c=>!errorsOnly||Object.keys(models).some(k=>Number(c[k].score>=.5)!==c.actual))
 const row=cases[index]
 if(demo.mode!=='SYNTHETIC TEST ONLY')return null
 return <section className="readiness demo" aria-label="Synthetic prediction demo">
  <small>{demo.mode}</small>
  <h2>How did the models classify a fictional street?</h2>
  <p>Replay of {demo.training} training examples across two invented storms and {demo.cases.length} test examples from a third. The pilot area and rainfall controls have no effect here. Never use these scores for real streets.</p>
  <label><input type="checkbox" checked={errorsOnly} onChange={e=>{filter(e.target.checked);select(0)}}/> Show only cases where a model was wrong</label>
  {row?<><div className="line">
   <label>Test case <select value={index} onChange={e=>select(+e.target.value)}>
    {cases.map((c,i)=><option key={c.name} value={i}>{c.name}</option>)}
   </select></label>
   <button className="jump" onClick={()=>select((index+1)%cases.length)}>Next case →</button>
  </div>
  <div aria-live="polite">
   <b>Simulated outcome · {label(row.actual)}</b>
   {Object.entries(models).map(([key,title])=>{
    const {driver,score,effect}=row[key]
    const predicted=Number(score>=.5)
    return <div className="evidence" key={key}>
     <div className="line"><b>{title} · {label(predicted)}</b><span>{predicted===row.actual?'Correct':'Miss'} · Flood score {percent(score)}</span></div>
     <meter min="0" max="1" value={score} aria-label={title+' synthetic flood score'}/>
     <small>Largest SHAP contribution · {names[demo.features.indexOf(driver)]} {effect>0?'raised':'lowered'} the model output.</small>
    </div>
   })}
  </div>
  <details><summary>View all ten synthetic inputs</summary>
   <table><tbody>{row.inputs.map((n,i)=><tr key={names[i]}><th scope="row">{names[i]}</th><td>{n??'Training median'}</td></tr>)}</tbody></table>
  </details></>:<p>No errors in this replay.</p>}
  <h3>Full synthetic test set</h3>
  <table><thead><tr><th>Model</th><th>Precision</th><th>Recall</th><th>F1</th></tr></thead>
   <tbody>{Object.entries(demo.metrics).map(([key,m])=><tr key={key}><th scope="row">{models[key]||'Constant baseline'}</th>
    {[m.precision,m.recall,m.f1].map((n,i)=><td key={i}>{percent(n)}</td>)}</tr>)}</tbody>
  </table>
  <p>Scores of 50% or higher count as flooded. The baseline always uses the training flood rate. These metrics only describe the invented examples.</p>
 </section>
}
