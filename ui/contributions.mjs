// Exact baseline Shapley values for the three playground controls.
const orders=[[0,1,2],[0,2,1],[1,0,2],[1,2,0],[2,0,1],[2,1,0]]

export function explainChange(axes,scores,base,current){
 const position=values=>values.reduce((n,v,i)=>{
  const index=axes[i].indexOf(v)
  if(index<0)throw new RangeError('Setting outside the synthetic grid')
  return n*axes[i].length+index
 },0)
 const start=scores[position(base)], score=scores[position(current)]
 const points=[0,0,0]
 for(const order of orders){
  const settings=[...base]
  let previous=start
  for(const i of order){
   settings[i]=current[i]
   const next=scores[position(settings)]
   points[i]+=(next-previous)*100/orders.length
   previous=next
  }
 }
 return {score,change:(score-start)*100,points}
}
