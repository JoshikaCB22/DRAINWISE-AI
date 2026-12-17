// Keep the solver's target decision. Only rank alternatives when it is infeasible.
export function repairChoices(data,budget){
 const baseline=data.options[0]
 const choices=data.options.map((item,index)=>({
  ...item,index,remaining:budget-item.cost,saved:baseline.volume-item.volume
 }))
 const affordable=choices.filter(p=>p.remaining>=0)
 const pick=data.selected==null?
  affordable.sort((a,b)=>a.volume-b.volume||a.cost-b.cost)[0]:
  choices[data.selected]
 return {choices,pick,shortfall:data.minimum==null?null:Math.max(0,data.minimum-budget)}
}
