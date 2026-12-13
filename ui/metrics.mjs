export const areaOf=row=>row.segment.split('/')[0]

export function totals(rows){
 const result={assigned:0,started:0,completed:0,cancelled:0,overdue:0}
 for(const row of rows){
  if(row.status==='cancelled')result.cancelled++
  else if(row.status==='completed')result.completed++
  else{
   if(row.status==='assigned')result.assigned++
   else result.started++
   if(row.overdue)result.overdue++
  }
 }
 result.open=result.assigned+result.started
 const eligible=result.open+result.completed
 result.rate=eligible?Math.round(1000*result.completed/eligible)/10:null
 return result
}

export function breakdown(rows,names,key){
 const groups=new Map(names.map(name=>[name,[]]))
 for(const row of rows){
  const name=key(row)
  if(!groups.has(name))groups.set(name,[])
  groups.get(name).push(row)
 }
 return [...groups].map(([name,items])=>({name,...totals(items)}))
  .sort((a,b)=>b.overdue-a.overdue||b.open-a.open||a.name.localeCompare(b.name))
}

export function matches(row,scope){
 return !scope||(scope.type==='area'?areaOf(row):row.officer)===scope.name
}
