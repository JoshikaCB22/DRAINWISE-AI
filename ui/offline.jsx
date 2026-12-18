import React from 'react'
import {createRoot} from 'react-dom/client'
import EvaluatorTour from './EvaluatorTour'
import './style.css'
import './workspace.css'

function Offline(){
 return <div style={{minHeight:'100vh',display:'grid',placeItems:'center',background:'#082736',color:'#f1fffc',padding:24}}>
  <div style={{maxWidth:540}}>
   <b style={{color:'#73ead5'}}>DRAINWISE AI · OFFLINE DEMO</b>
   <h1 style={{fontSize:'clamp(32px,6vw,60px)',lineHeight:1.1,margin:'22px 0'}}>From rain to repair</h1>
   <p>Explore a Chennai street screening snapshot, compare two models on a fictional storm and watch how a repair changes water depth.</p>
   <EvaluatorTour preview/>
   <p style={{color:'#bbd5dc'}}>One minute · No account needed · Simulation only</p>
  </div>
 </div>
}
createRoot(document.getElementById('root')).render(<Offline/>)
