import React from 'react'
import {areaOf,breakdown,totals} from './metrics.mjs'

const percent=value=>value==null?'—':value+'%'

function Workload({title,type,groups,drill}){
 const peak=Math.max(1,...groups.map(g=>g.open))
 return <div className="workload">
  <h3>{title}</h3>
  {!groups.length?<p>No officer accounts yet.</p>:<div className="metricsScroll">
   <table><thead><tr><th>{type==='area'?'Area':'Officer'}</th><th>Open</th><th>Overdue</th><th>Done</th><th>Rate</th></tr></thead>
    <tbody>{groups.map(g=><tr key={g.name}>
     <th scope="row"><button type="button" onClick={()=>drill({type,name:g.name},'all')}>{g.name}</button>
      <div className="loadTrack" aria-hidden="true"><i style={{width:g.open/peak*100+'%'}}/></div></th>
     <td>{g.open}</td><td className={g.overdue?'pastDue':''}>{g.overdue}</td><td>{g.completed}</td><td>{percent(g.rate)}</td>
    </tr>)}</tbody>
   </table>
  </div>}
 </div>
}

export default function Analytics({data,admin,drill}){
 const t=totals(data.rows)
 const cards=[['Completion',percent(t.rate),'all'],['Assigned',t.assigned,'assigned'],['In progress',t.started,'in progress'],['Overdue',t.overdue,'overdue'],['Completed',t.completed,'completed']]
 return <div className="inspectionMetrics">
  <div className="metricCards">{cards.map(([label,value,status])=>
   <button type="button" key={status} onClick={()=>drill(null,status)}>{label}<strong className={status==='overdue'&&value?'pastDue':''}>{value}</strong></button>)}</div>
  <p>Completion counts finished inspections out of all non-cancelled assignments. {t.cancelled} cancelled. Overdue items are included in open work as of {data.today} IST.</p>
  <div className="workloads">
   <Workload title="Pilot areas" type="area" groups={breakdown(data.rows,data.areas,areaOf)} drill={drill}/>
   {admin&&<Workload title="Officer workload" type="officer" groups={breakdown(data.rows,data.officers,r=>r.officer)} drill={drill}/>}
  </div>
  <small>Bars compare open work within each table. Select a name or metric to filter the queue below.</small>
 </div>
}
