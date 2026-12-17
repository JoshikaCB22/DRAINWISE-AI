import {leadHeader,leadRow} from './inspectionLeadExport.mjs'
import {cell} from './report.mjs'

const ist=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Kolkata',day:'2-digit',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit'})
const time=t=>ist.format(new Date(t))
const money=n=>'₹'+n.toLocaleString('en-IN')
const round=n=>Number(n.toFixed(6))
const escape=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const limits='Illustrative simulation using regional Open-Meteo precipitation and hypothetical drains. Verify local conditions, costs and feasibility before acting.'

export function actionPlan({plan,ranking,feeds,profiles,leads},now=new Date()){
 if(!plan||!ranking.aligned||ranking.missing.length||plan.rows.length!==3)throw Error('Incomplete plan')
 const hours=feeds[plan.rows[0].area].hours
 const start=time(Date.parse(hours[0].end)-3600000), end=time(hours[5].end)
 const generated=time(now)
 const budget=plan.cost+plan.remaining
 const header=['Priority','Area','First overload ends (IST)','Intervention','Cost (INR)','Before (m³)','After (m³)','Avoided (m³)','Reduction (%)']
 const settings=['Area','Forecast fetched (IST)','Rain (mm over 6 h)','Capacity (m³/s)','Blockage (%)','Catchment (ha)','Runoff (%)']
 const rows=[],inputs=[]
 for(const r of plan.rows){
  const p=profiles[r.area], feed=feeds[r.area]
  const {rank,first}=ranking.rows.find(item=>item.area===r.area)
  const saved=r.before-r.volume
  rows.push([rank,r.area,first?time(first):'None',r.name,r.cost,round(r.before),round(r.volume),
   round(saved),r.before?round(100*saved/r.before):''])
  inputs.push([r.area,time(feed.fetched),round(feed.hours.reduce((n,h)=>n+h.mm,0)),
   p.capacity,p.blockage,p.area,p.runoff])
 }
 const summary=!plan.before?'No simulated excess to reduce.':!plan.cost?'No affordable intervention reduces the simulated excess.':
  plan.ties>1?'Showing one of '+plan.ties+' equally effective plans at the same cost.':'Minimum simulated excess within the budget.'
 const inspections=leads?plan.rows.map(r=>leadRow(r.area,leads[r.area])):[]
 const note='Inspection leads reflect mapped connectivity only. Verify locations and blockages in the field. Repair estimates apply to hypothetical area drains. Endpoints do not establish flow direction.'
 const csv=[[...header,...settings.slice(1),'Total budget (INR)','Allocated total (INR)','Unspent (INR)','Total avoided (m³)','Start (IST)','End (IST)','Generated (IST)','Decision','Scope',...(leads?[...leadHeader.slice(1),'Inspection scope','Map source']:[])],
  ...rows.map((r,i)=>[...r,...inputs[i].slice(1),budget,plan.cost,plan.remaining,round(plan.saved),start,end,generated,summary,limits,
    ...(leads?[...inspections[i].slice(1),note,'© OpenStreetMap contributors · https://www.openstreetmap.org/copyright']:[])])]
  .map(r=>r.map(cell).join(',')).join('\r\n')
 const tr=(r,tag='td')=>'<tr>'+r.map(x=>'<'+tag+'>'+escape(x)+'</'+tag+'>').join('')+'</tr>'
 const table=(labels,body)=>'<div><table><thead>'+tr(labels,'th')+'</thead><tbody>'+body.map(r=>tr(r)).join('')+'</tbody></table></div>'
 const locations=inspections.map(row=>{
  const [area,status,id,name,a,b,pairs,ties,snapshot,url]=row
  return `<article><h3>${escape(area)} · ${escape(status)}</h3>
   ${id?`<b>${escape(name||'Channel')} · ${escape(id)}</b>
    <p>Node pairs separated by removal · ${escape(pairs)} · Joint top links · ${escape(ties)}</p>
    <p>A · ${escape(a||'Unavailable')}<br>B · ${escape(b||'Unavailable')}</p>
    ${url?`<a href="${url}">Open endpoint A on the map</a>`:''}
    <p>Snapshot · ${escape(snapshot||'Unknown')}</p>`:'<p>No inspection link selected.</p>'}</article>`
 }).join('')
 const html=`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
 <title>Drainwise AI · Municipal action plan</title>
 <style>
 body{max-width:1120px;margin:4% auto;padding:0 16px;color:#163845;font:15px/1.5 system-ui}
 h1,h2{line-height:1.2;margin-bottom:8px}h2{font-size:18px}small{color:#08695e}
 section{background:#edf7f5;border-left:5px solid #08766a;padding:12px 16px}
 div{overflow:auto}table{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}
 th,td{padding:9px 6px;text-align:left;border-bottom:1px solid #ccdce0}th{background:#e9f2f3}
 .leads{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:10px;overflow:visible}
 article{border:1px solid #ccdce0;padding:10px;overflow-wrap:anywhere;break-inside:avoid}
 article h3,article p{margin:5px 0}a{color:#08695e}
 @page{size:A4 landscape;margin:12mm}
 @media print{.inspectionTitle{break-before:page}body{margin:0;font-size:12px}table{font-size:11px}div{overflow:visible}tr{break-inside:avoid}}
 </style><body><small>DRAINWISE AI · SIMULATION · Generated ${generated} IST</small>
 <h1>Municipal action plan</h1>
 <p>Forecast window · ${start} – ${end} IST</p>
 <section><b>${money(plan.cost)} allocated from ${money(budget)} · ${money(plan.remaining)} unspent</b><br>
 Simulated excess runoff · Before ${round(plan.before)} m³ · After ${round(plan.volume)} m³ · <b>${round(plan.saved)} m³ avoided</b><br>${summary}</section>
 <h2>Interventions by area</h2>
 ${table(header,rows)}
 <p>Priority ranks six-hour excess before intervention. The allocation minimizes total excess across areas, then cost. Tied areas share a rank. Blank percentages indicate zero initial excess.</p>
 ${leads?`<h2 class="inspectionTitle">Inspection locations</h2><p>${note}</p><div class="leads">${locations}</div>
 <small>Coordinates in latitude, longitude order · © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a></small>`:''}
 <h2>Forecast and drain assumptions</h2>
 ${table(settings,inputs)}
 <p>The calculation uses six hourly forecasts including the hour in progress and any unsaved profile changes. It assumes immediate improvements and independent drains.</p>
 <p>Cleaning halves blockage for ₹5,000. Desilting removes 90% for ₹12,000. An upgrade adds 0.10 m³/s before blockage for ₹40,000.</p>
 <p>${limits} · <a href="https://open-meteo.com/">Open-Meteo</a></p></body></html>`
 return {html,csv}
}

export function downloadActionPlan(format,inputs){
 const report=actionPlan(inputs)
 const type=format==='csv'?'text/csv':'text/html'
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob(['\ufeff',report[format]],{type:type+';charset=utf-8'}))
 a.download='Drainwise-municipal-plan.'+format
 a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}
