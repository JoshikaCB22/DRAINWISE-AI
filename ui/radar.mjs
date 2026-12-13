// Bounds are west, south, east, north. Row zero is the northern edge.
export function cellAt(grid,lat,lng){
 const [w,s,e,n]=grid.bounds
 if(!(lng>=w && lng<e && lat<=n && lat>s))return null
 const y=Math.floor((n-lat)/(n-s)*grid.rows.length)
 const x=Math.floor((lng-w)/(e-w)*grid.rows[0].length)
 return Number(grid.rows[y][x])
}

export function radarImage(grid){
 const canvas=document.createElement('canvas')
 canvas.width=grid.rows[0].length
 canvas.height=grid.rows.length
 const ctx=canvas.getContext('2d')
 grid.rows.forEach((row,y)=>[...row].forEach((code,x)=>{
  ctx.fillStyle=grid.colors[code]
  ctx.fillRect(x,y,1,1)
 }))
 return canvas.toDataURL()
}
