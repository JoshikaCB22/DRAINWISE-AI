import React,{useState,useEffect} from 'react'
import {advance,frame} from './stormClock.mjs'
import './stormClock.css'

export function useStormClock(v,active){
 const {duration,intensity}=v
 const [state,set]=useState({minute:duration,playing:false})
 useEffect(()=>{set({minute:duration,playing:false})},[active,duration,intensity])
 const playing=active&&state.playing
 const minute=active?Math.min(state.minute,duration):duration
 const send=action=>set(old=>advance(old,duration,action))
 useEffect(()=>{
  if(!playing)return
  const timer=setInterval(()=>send({type:'tick'}),Math.max(70,Math.min(800,12000/duration)))
  return ()=>clearInterval(timer)
 },[playing,duration])
 return {active,minute,playing,send,duration,...frame(v,minute)}
}

export default function StormClock({clock}){
 const {minute,playing,send,duration,depth,threshold}=clock
 const seek=value=>send({type:'seek',minute:value})
 return <div className="stormClock" role="group" aria-label="Simulated rainfall playback">
  <div className="line"><b>Storm playback</b>
   <span>{minute} / {duration} min · {Number(depth.toFixed(2))} mm so far</span>
  </div>
  <input type="range" min="0" max={duration} step="1" value={minute}
   aria-label="Elapsed storm minutes" aria-valuetext={minute+' of '+duration+' minutes'}
   onChange={e=>seek(Number(e.target.value))}/>
  <div className="line">
   <button onClick={()=>send({type:'toggle'})}>{playing?'Pause':minute===duration?'Play storm':minute?'Resume':'Play'}</button>
   <button onClick={()=>seek(0)}>Start</button>
   <button onClick={()=>seek(duration)}>End</button>
   {threshold!==null&&<button onClick={()=>seek(threshold)}>50 mm · minute {threshold}</button>}
  </div>
  <small>{threshold===null?'This storm stays below the 50 mm screening threshold.':
   'At 50 mm, qualifying low segments turn coral. Purple indicates missing coverage.'} Simulated rainfall only.</small>
 </div>
}
