import {cell} from './report.mjs'
import {areaOf,breakdown,matches} from './metrics.mjs'

export function inspectionReport(data,scope,status){
 const rows=data.rows.filter(r=>matches(r,scope)&&(
  status==='all'||(status==='open'?!r.closed:status==='overdue'?r.overdue:r.status===status)))
 const group=scope?scope.type+' · '+scope.name:'All areas'
 const areas=breakdown(rows,scope?.type==='area'?[scope.name]:data.areas,areaOf)
 const summary=[['Area','Assigned','In progress','Open','Overdue','Completed','Cancelled']]
 if(status==='all')summary[0].push('Completion %')
 for(const a of areas){
  const line=[a.name,a.assigned,a.started,a.open,a.overdue,a.completed,a.cancelled]
  if(status==='all')line.push(a.rate??'')
  summary.push(line)
 }
 return {rows,summary,group,status,today:data.today}
}

export function exportCsv(report,aggregate=false){
 const {rows,summary,group,status,today}=report
 const lines=aggregate?summary:[
  ['Inspection ID','Area','Segment','Road','Snapshot','Officer','Status','Due IST','Overdue','Assigned IST','Started IST','Closed IST','Evidence attached'],
  ...rows.map(r=>[r.id,areaOf(r),r.segment,r.road,r.snapshot,r.officer,r.status,r.due,
   r.overdue?'Yes':'No',r.assigned_at,r.started,r.closed,r.evidence?'Yes':'No'])]
 return lines.map((line,i)=>[...line,...(i===0?['As of IST','Group','Status filter']:[today,group,status])].map(cell).join(',')).join('\r\n')
}
