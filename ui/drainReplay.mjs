// Uniform rainfall within each quarter hour. Drain only water present.
export function frame({rain,area,runoff,storage,elevation},option,minutes){
 const time=Math.min(60,Math.max(0,minutes))
 const capacity=option.capacity*(1-option.blockage/100)
 let volume=0,drained=0
 for(let i=0;i<4;i++){
  const seconds=Math.min(15,Math.max(0,time-i*15))*60
  volume+=rain[i]*area*10*(runoff/100)*seconds/900
  const out=Math.min(volume,capacity*seconds)
  drained+=out
  volume-=out
 }
 const rate=time===60?0:rain[Math.floor(time/15)]*4
 return {depth:Math.max(0,volume*100/storage-elevation),volume,drained,rate,
  flow:time===60?0:Math.min(capacity,volume>0?capacity:rate*area*(runoff/100)/360)}
}
