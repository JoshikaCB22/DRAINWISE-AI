import React,{useEffect,useState} from 'react'
import {frame} from './drainReplay.mjs'
import './drainReplay.css'

export function Street({title,option,storm,time,scale}){
 const {depth,drained,flow,rate}=frame(storm,option,time)
 const height=depth/scale*62
 const plug=option.blockage*.28
 return <div className="drStreet">
  <b>{title}</b>
  <div>{option.name}</div>
  <strong>{depth.toFixed(2)} cm above road</strong>
  <svg aria-hidden="true" viewBox="0 0 320 180">
   <rect width="320" height="180" fill="#d9eaf1"/>
   {[0,1,2,3,4,5,6].map(i=><g key={i} transform={'translate('+i*48+' '+[26,50,12,38,19,51,33][i]+')'}>
    <rect width="45" height="100" fill={i%2?'#aecbd3':'#bdd7df'}/>
    <path d="M8 12h28M8 25h28M8 38h28" stroke="#eaf4f6" strokeWidth="6" strokeDasharray="6 5"/>
   </g>)}
   <path d="M0 115V57h45V115M251 115V63h69v52" fill="#f5e9ce"/>
   <path d="M-5 57L21 34L50 57ZM246 63L285 38L325 63Z" fill="#a15540"/>
   <path d="M12 115V81h17v34M271 115V83h15v32" fill="#405765"/>
   <path d="M64 115V31q0-9 9-9h20" fill="none" stroke="#3b5863" strokeWidth="4"/>
   <rect x="82" y="21" width="19" height="5" rx="2" fill="#ffcf64"/>
   <rect y="114" width="320" height="66" fill="#263e46"/>
   <path d="M0 114H320" stroke="#657b82" strokeWidth="8"/>
   <path d="M0 124H320" stroke="#ffe09c" strokeWidth="2" strokeDasharray="26 18"/>
   <path d="M142 113V148H320" fill="none" stroke="#81989f" strokeWidth="36"/>
   <path d="M142 113V148H320" fill="none" stroke="#102a36" strokeWidth="28"/>
   {flow>0&&<path d="M142 113V148H320" fill="none" stroke="#40c5e8" strokeWidth={Math.min(28-plug,2+flow*75)}
    transform={'translate(0 '+(-plug/2)+')'} strokeDasharray="14 5" strokeDashoffset={-time*(3+flow*28)}/>}
   <rect x="164" y={162-plug} width="40" height={plug} rx="3" fill="#df9961"/>
   <path d="M124 112H160" stroke="#b9ced2" strokeWidth="7" strokeDasharray="3 3"/>
   {depth>0&&<><rect y={110-height} width="320" height={height} fill="#087cb9" opacity=".78"/>
    <path d={'M0 '+(110-height)+'h320'} stroke="#4bd5ff" strokeWidth="2"/></>}
   {rate>0&&Array.from({length:Math.min(85,6+Math.ceil(rate/2))},(_,i)=>{
    const y=(i*47+time*96)%110
    return <path key={i} d={'M'+((i*73+31)%320)+' '+y+'l-2 6'} stroke="#2979a5" strokeWidth="1.5"/>
   })}
  </svg>
  <div>{option.blockage}% blocked · {option.capacity} m³/s clear capacity</div>
  <div>{drained.toFixed(1)} m³ drained · peak {option.depth.toFixed(2)} cm</div>
 </div>
}

export default function DrainReplay({storm,plan}){
 const [time,seek]=useState(0)
 const [playing,play]=useState(false)
 const [choice,choose]=useState('')
 const before=plan.rows[0]
 const after=choice===''?plan.pick:plan.rows[Number(choice)]
 useEffect(()=>{
  if(!playing)return
  const start=performance.now()-time*300
  const id=setInterval(()=>{
   const next=Math.min(60,(performance.now()-start)/300)
   seek(next)
   if(next===60)play(false)
  },50)
  return ()=>clearInterval(id)
 },[playing])
 function jump(t){play(false);seek(t)}
 const scale=Math.max(1,before.depth,after.depth)
 const rate=frame(storm,before,time).rate
 return <div className="drReplay">
  <h3>Storm replay · simulated hour</h3>
  <label>Compare with
   <select value={choice} onChange={e=>choose(e.target.value)}>
    <option value="">Follow planner · {plan.pick.name}</option>
    {plan.rows.map((r,i)=><option key={r.name} value={i}>{r.name} · ₹{r.cost.toLocaleString('en-IN')}{r.affordable?'':' · over budget'}</option>)}
   </select>
  </label>
  <div className="drControls">
   <button type="button" onClick={()=>{if(time===60)seek(0);play(!playing)}}>{playing?'Pause storm':time===60?'Replay storm':'Play storm'}</button>
   <button type="button" onClick={()=>jump(0)}>Restart</button>
   <b>Minute {Math.floor(time)} / 60 · {time===60?'End of storm':rate+' mm/h'}</b>
  </div>
  <input aria-label="Storm replay minute" type="range" min="0" max="60" step="1" value={Math.floor(time)} onChange={e=>jump(+e.target.value)}/>
  <div className="drMarks">{[0,15,30,45,60].map(t=><button type="button" key={t} onClick={()=>jump(t)}>{t} min</button>)}</div>
  <div className="drGrid">
   <Street title="Before" option={before} {...{storm,time,scale}}/>
   <Street title={choice===''?'Planner choice':'Preview'} option={after} {...{storm,time,scale}}/>
  </div>
  <p>Blue shows water above the road. Orange shows blockage. Both views share a depth scale. Rain is uniform within each 15-minute interval. The pipe drawing is illustrative.</p>
 </div>
}
