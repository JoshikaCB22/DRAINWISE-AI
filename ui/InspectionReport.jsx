import React from 'react'
import {exportCsv} from './inspectionReport.mjs'

export default function InspectionReport({report,user}){
 const {rows,summary,group,status,today}=report
 function download(aggregate){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob(['\ufeff',exportCsv(report,aggregate)],{type:'text/csv;charset=utf-8'}))
  a.download='Drainwise-'+(aggregate?'areas':'inspections')+'-'+status+'-'+today+'.csv'
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),1000)
 }
 return <>
  <div className="orderExports">
   <button disabled={!rows.length} onClick={()=>download(false)}>Download inspections CSV</button>
   <button disabled={!rows.length} onClick={()=>download(true)}>Download area summary CSV</button>
   <button disabled={!rows.length} onClick={()=>window.print()}>Print / Save PDF</button>
   <small>Exports follow the queue filters and omit notes and evidence links. Choose All statuses for completion rates.</small>
  </div>
  <div className="orderPaper">
   <b>DRAINWISE AI · CHENNAI PILOT</b>
   <h1>Municipal inspection report</h1>
   <p>{today} IST · {user.role==='admin'?'Team':'Officer '+user.name} · {group} · Status filter — {status}</p>
   <h2>Area summary</h2>
   <table><thead><tr>{summary[0].map(label=><th key={label}>{label}</th>)}</tr></thead>
    <tbody>{summary.slice(1).map(line=><tr key={line[0]}>{line.map((v,i)=><td key={i}>{v===''?'—':v}</td>)}</tr>)}</tbody>
   </table>
   <p>Open includes assigned and in-progress work. Overdue is part of open work. {status==='all'?'Completion excludes cancelled assignments. A dash indicates no eligible assignments.':'Select All statuses to report completion rates.'}</p>
   <h2>Inspection records · {rows.length}</h2>
   <table><thead><tr>{['ID','Road and segment','Officer','Due IST','Status','Closed IST','Evidence'].map(label=><th key={label}>{label}</th>)}</tr></thead>
    <tbody>{rows.map(r=><tr key={r.id}>
     <td>{r.id}</td><td>{r.road&&<>{r.road}<br/></>}{r.segment}</td><td>{r.officer}</td><td>{r.due}</td>
     <td>{r.status}{r.overdue&&<strong> · overdue</strong>}</td><td>{r.closed?.slice(0,10)||'—'}</td><td>{r.evidence?'Linked':'—'}</td>
    </tr>)}</tbody>
   </table>
   <p>Internal use · Notes and evidence links omitted. Road data © OpenStreetMap contributors.</p>
  </div>
 </>
}
