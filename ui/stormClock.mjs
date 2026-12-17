// Elapsed simulation minutes are independent of saved scenario duration.
export function advance({minute,playing}, duration, action){
 switch(action.type){
  case 'seek': return {minute:Math.min(duration,Math.max(0,action.minute)),playing:false}
  case 'toggle': return {minute:minute>=duration?0:minute,playing:!playing}
  case 'tick':
   if(!playing)return {minute,playing}
   return {minute:Math.min(duration,minute+1),playing:minute+1<duration}
  default: throw new Error('Unknown timeline action')
 }
}
export function frame({intensity,duration}, minute){
 const depth=intensity*minute/60
 const threshold=intensity*duration>=3000?Math.ceil(3000/intensity):null
 return {depth,threshold}
}
