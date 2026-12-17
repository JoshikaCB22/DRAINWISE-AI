import {balance} from './scenario.mjs'

// Same illustrative costs and effects as the single-drain planner.
function options(area,profile,hours){
 const results=[]
 for(const upgrade of [false,true]){
  for(const [action,price,remaining] of [['',0,1],['Cleaning',5000,.5],['Desilting',12000,.1]]){
   const settings={...profile,capacity:profile.capacity+(upgrade ? .1 : 0),blockage:profile.blockage*remaining}
   const volume=hours.reduce((sum,h)=>sum+balance(settings,h.mm,60).volume,0)
   const name=[action,upgrade?'Capacity upgrade':''].filter(Boolean).join(' + ')||'No intervention'
   results.push({area,name,cost:price+(upgrade?40000:0),volume})
  }
 }
 return results
}

export function allocate(ranking,feeds,profiles,budget){
 if(!Number.isSafeInteger(budget)||budget<0)throw new RangeError('Invalid budget')
 if(!ranking.aligned||ranking.missing.length||ranking.rows.length!==3)return null
 const groups=ranking.rows.map(({area})=>options(area,profiles[area],feeds[area].hours))
 const before=groups.reduce((n,g)=>n+g[0].volume,0)
 const overBudget=[]
 let best=null,ties=0
 // Compare at one millilitre precision to suppress floating-point noise.
 for(const a of groups[0])for(const b of groups[1])for(const c of groups[2]){
  const cost=a.cost+b.cost+c.cost
  const volume=a.volume+b.volume+c.volume
  const score=Math.round(volume*1e6)
  if(cost>budget){
   overBudget.push({cost,score,volume})
   continue
  }
  if(best&&best.score===score&&best.cost===cost){ties++;continue}
  if(!best||score<best.score||(score===best.score&&cost<best.cost)){
   best={cost,volume,score,rows:[a,b,c].map((p,i)=>({...p,before:groups[i][0].volume}))}
   ties=1
  }
 }
 const next=overBudget.filter(p=>p.score<best.score)
  .sort((a,b)=>a.cost-b.cost||a.score-b.score)[0]
 const upgrade=next?{budget:next.cost,extra:next.cost-budget,saved:best.volume-next.volume}:null
 const priorities=best.rows.filter(p=>p.cost>0).map(p=>({
  ...p,saved:p.before-p.volume,rate:1000*(p.before-p.volume)/p.cost
 })).sort((a,b)=>b.rate-a.rate||b.saved-a.saved||a.area.localeCompare(b.area))
 return {...best,priorities,upgrade,before,saved:before-best.volume,remaining:budget-best.cost,ties}
}
