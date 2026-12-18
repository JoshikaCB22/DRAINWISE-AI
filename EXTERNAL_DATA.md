# Indian flood data outside Chennai · 18 December 2026

**First choice for follow-up — Delhi.** The [IIT Delhi Aab Prahari announcement](https://home.iitd.ac.in/show.php?id=493&in_sections=News) describes geotagged photographs and measured depths. Ask the data custodian about an authorised de-identified export with observation times, location precision, depth units and explicit dry observations from the same monitoring programme. The public description does not establish that such an export is available. Do not collect contributor identities or redistribute photographs without permission.

| Other source | Useful for | Missing evidence for street-hour training |
|---|---|---|
| [BBMP Bengaluru Urban](https://data.opencity.in/dataset/flooding-locations-in-bengaluru-urban) | Prioritising field survey locations using vulnerable points and low areas | An observed outcome at a specific hour |
| [INDOFLOODS](https://zenodo.org/records/14584655) | Comparing event timing and station discharge | A gauge exceedance cannot establish road conditions |
| [IFI-Impacts](https://zenodo.org/records/16994648) | Identifying historical events for further research | Independent flooded and dry observations tied to mapped street segments |

This is a catalogue review. No external observations were downloaded, labelled or fitted.

## Check a future export

1. Keep the original archive separate. Use [external-template.csv](external-template.csv) to normalise permitted observations. Use consistent city and storm names, a stable street segment ID, a map snapshot identifier and an HTTPS evidence reference. Use distinct pseudonymous reviewer IDs and set geometry_checked to yes only after matching the location. Record dry only from explicit evidence. An absent report is unknown.
2. Use actual observation time in UTC, e.g. 10:30 IST becomes 05:00 UTC on the same date. Do not round timestamps to fit the current exact-hour evaluation. Preserve off-hour readings separately.
3. Run `python audit_external.py external-template.csv` to check the empty template, then substitute a populated file. The JSON lists problem rows and counts surviving metadata checks by city. Repeated eligible street-hours are excluded as a group. A city with both outcomes still needs source verification, map alignment, and enough independent storms. The script cannot authenticate a URL, a reviewer, or a location.
4. Build city-specific rainfall and terrain features before attempting transfer. Use only features available one hour before each outcome. Hold out entire storms and streets during development. Compare with a baseline on independent [Chennai observations](PREDICTION_READINESS.md) before making local claims. Keep external CSVs out of the Chennai verified export.
