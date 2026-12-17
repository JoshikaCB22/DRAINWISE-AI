import {balance} from './scenario.mjs'
import {diagnose} from './drainDiagnosis.mjs'
import {repairChoices} from './repairChoices.mjs'
import {cell} from './report.mjs'

const money=n=>'₹'+n.toLocaleString('en-IN')
const round=n=>Number(n.toFixed(6))
const escape=value=>String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')

export function planReport(s,data,after,stamp=new Date().toISOString()){
 const before=data.options[0], best=data.options[data.selected]
 const decision=best?best.name+' · '+money(best.cost)+' · '+money(s.budget-best.cost)+' remaining':
  data.minimum==null?'No option reaches the target at any budget.':
  'No affordable option. Minimum cost '+money(data.minimum)+' · Shortfall '+money(data.minimum-s.budget)+'.'
 const baseline=balance({...s,blockage:before.blockage},s.intensity,s.duration)
 const {kind,avoided}=diagnose(baseline)
 const diagnosis={
  within:'No excess runoff under these settings.',
  blockage:'Blockage limits drainage. Inspect for debris or silt.',
  mixed:'Blockage and limited capacity both contribute. Check for debris and verify drain dimensions.',
  capacity:'Inflow exceeds clear capacity. Check drain dimensions and upstream runoff.'
 }[kind]
 const {pick}=repairChoices(data,s.budget)
 const outcome=(best?'Recommended option':'Best affordable option below target')+' · '+
  pick.name+' · '+money(pick.cost)+' · '+round(pick.saved)+' m³ avoided · '+round(pick.volume)+' m³ remaining.'
 const header=['Option','Cost (INR)','Blocked (%)','Available (m³/s)','Excess (m³)','Saved (m³)','Reduction (%)','Meets target','Within budget','Recommended','Preview']
 const rows=data.options.map(p=>{
  const saved=before.volume-p.volume
  return [p.name,p.cost,p.blockage,p.available,round(p.volume),round(saved),
   before.volume?round(100*saved/before.volume):'',p.meets?'Yes':'No',p.cost<=s.budget?'Yes':'No',
   p===best?'Yes':'No',p===after?'Yes':'No']
 })
 const inputs=['Rain (mm/h)','Duration (min)','Area (ha)','Runoff (%)','Unblocked (m³/s)','Budget (INR)','Target (%)']
 const values=[s.intensity,s.duration,s.area,s.runoff,s.capacity,s.budget,s.target]
 const note='Illustrative single-drain simulation. Costs and effects need field validation. Excess runoff cannot establish street flood depth or safety. A blank reduction means zero baseline excess.'
 const assumptions='Cleaning halves blockage. Desilting removes 90% of blockage. An upgrade adds 0.10 m³/s before blockage.'
 const csv=[[...header,...inputs,'Recommendation','Generated UTC','Scope','Assumptions','Simulated cause','Initial blockage (%)','Avoided if fully cleared (m³)','Excess if fully cleared (m³)','Affordable outcome'],
  ...rows.map(row=>[...row,...values,decision,stamp,note,assumptions,diagnosis,before.blockage,round(avoided),round(baseline.clearVolume),outcome])]
  .map(row=>row.map(cell).join(',')).join('\r\n')
 const tr=(row,tag='td')=>'<tr>'+row.map(v=>'<'+tag+'>'+escape(v)+'</'+tag+'>').join('')+'</tr>'
 const html=`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
 <title>Drainwise AI · Intervention report</title>
 <style>
 body{font:15px/1.5 system-ui;color:#163845;margin:4% auto;max-width:1100px;padding:0 16px}
 h1,h2{line-height:1.2}h2{font-size:18px;margin-top:24px}strong,small{color:#08695e}
 section{border-left:4px solid #088678;padding:12px 16px;background:#eef8f6}
 div{overflow:auto}table{border-collapse:collapse;width:100%;font-size:13px}
 td,th{text-align:right;padding:8px 5px;border-bottom:1px solid #c6d8db}
 th{background:#e4eff1}td:first-child,th:first-child{text-align:left}
 @page{size:A4 landscape;margin:12mm}
 @media print{body{margin:0;font-size:12px}table{font-size:10px}div{overflow:visible}tr{break-inside:avoid}}
 </style><body><small>DRAINWISE AI · SIMULATION · ${escape(stamp)}</small>
 <h1>Drainage intervention report</h1>
 <h2>Simulated cause</h2>
 <p>${diagnosis} Initial blockage is ${escape(before.blockage)}%.
 Full clearing under the same rain would avoid ${round(avoided)} m³ and leave ${round(baseline.clearVolume)} m³ of excess.
 This comparison assumes 0% blockage, separate from the priced repair options.</p>
 <section><strong>Optimizer recommendation</strong><br>${escape(decision)}<br>${escape(outcome)}</section>
 <h2>Preview · ${escape(after.name)} · ${money(after.cost)}</h2>
 <p>Excess runoff changes from <b>${round(before.volume)} m³</b> to <b>${round(after.volume)} m³</b>.
 ${before.volume?round(before.volume-after.volume)+' m³ saved.':'No baseline excess to reduce.'}
 ${after.cost>s.budget?money(after.cost-s.budget)+' over budget.':''}</p>
 <div><table>${tr(inputs,'th')}${tr(values)}</table></div>
 <h2>All options under the same rainfall</h2>
 <div><table>${tr(header,'th')}${rows.map(row=>tr(row)).join('')}</table></div>
 <p>${assumptions}</p><p>${note}</p></body></html>`
 return {html,csv}
}

export function downloadPlan(format,scenario,data,after){
 const content=planReport(scenario,data,after)[format]
 const type=format==='csv'?'text/csv':'text/html'
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob(['\ufeff',content],{type:type+';charset=utf-8'}))
 link.download='Drainwise-interventions.'+format
 link.click()
 setTimeout(()=>URL.revokeObjectURL(link.href),30000)
}
