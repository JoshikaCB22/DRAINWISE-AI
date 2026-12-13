import React from 'react'

export default function EvidenceMatrix({cells,select}){
 if(!cells)return <p>Event coverage unavailable. Check the multi-event feature database.</p>
 if(!cells.length)return <p>No event periods loaded.</p>
 return <div className="matrix">
  <h3>Evidence by event and area</h3>
  <p>Dry and flooded counts include eligible observations only. Ways shows the number of distinct OpenStreetMap road IDs among eligible observations. Select a location to review its records. Export still includes every eligible area and event.</p>
  <div className="matrixScroll" tabIndex={0} role="region" aria-label="Event and area coverage">
   <table>
    <thead><tr>{['Event / area','Awaiting first','Awaiting second','Rejected','Approved','Excluded','Dry','Flooded','Ways','Train','Test','Withheld'].map(h=><th key={h} scope="col">{h}</th>)}</tr></thead>
    <tbody>{cells.map(c=><tr key={JSON.stringify([c.event,c.area])}>
     <th scope="row"><button disabled={!c.total} onClick={()=>select(c)}>{c.event??'Outside events'} · {c.area}</button></th>
     {[c.pending,c.reviewed,c.rejected,c.approved,c.approved-c.dry-c.flooded,c.dry,c.flooded,c.ways,c.train,c.test,c.withheld].map((v,i)=>
      <td key={i} className={v?'hasCount':''}>{v}</td>)}
    </tr>)}</tbody>
   </table>
  </div>
  <small>Rows use IST dates. Zero means no matching records. Withheld means an earlier observation shares a road with the test set. Split counts are provisional until the checks pass.</small>
 </div>
}
