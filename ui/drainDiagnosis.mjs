// Compare the same storm with and without the assumed blockage.
export function diagnose({volume,clearVolume}){
 const avoided=Math.max(0,volume-clearVolume)
 const kind=!volume?'within':!clearVolume?'blockage':
  avoided>1e-12*volume?'mixed':'capacity'
 return {kind,avoided}
}
