// Illustrative review filters only. No calibrated risk or safety classes.
export const bands={
 review:['Review first','#ff796e'],
 low:['Relative low','#ffbf56'],
 other:['Other roads','#86aabb'],
 unknown:['Incomplete coverage','#c1a3ec']
}

export function screen(p,depth){
 const relative=p.terrain.relative_m
 if(!Number.isFinite(relative)||!Number.isFinite(p.channel_distance_m)||p.edge_window)return 'unknown'
 if(relative>-2)return 'other'
 return depth>=50&&p.channel_distance_m>250?'review':'low'
}

export function explain(p,depth){
 const rel=p.terrain.relative_m
 const elevation=Number.isFinite(rel)?Math.abs(rel)+' m '+(rel>0?'above':rel<0?'below':'from')+' nearby median':'Relative elevation unavailable'
 const proximity=!Number.isFinite(p.channel_distance_m)?'No channel coverage for this road':
  p.edge_window?'250 m search crosses the map boundary':p.channel_distance_m+' m to nearest mapped channel'
 return [bands[screen(p,depth)][0],elevation,proximity,Number(depth.toFixed(2))+' mm scenario'].join(' · ')
}
