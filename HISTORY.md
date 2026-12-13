# Historical flood evidence

After generating the pilot layers as described in README.md, run `python history.py` and inspect `data/review.json`. Run `python -m unittest` for tests.

The CSV contains 26 location references across four rain events. Each row links to its source. Dates are publication dates in India, not timestamps for rainfall joins. Bazaar Road is the local search name for the reported Madipakkam Bazaar Road towards Velachery. The area spelling Palikaranai is normalized to Pallikaranai.

Area reports stay at area level. Exact normalized road names within the study window produce candidates only. Check direction, landmarks and historical geometry against each source before assigning any segment. Never count multiple mentions as separate storms or infer dry roads from missing reports. Training needs independently verified positives and dry observations across more storms.

## Event review

The windows in events.csv are inclusive local calendar days selected for rainfall analysis. They do not establish the duration of flooding. The January and November 2021 reports describe specific roads, sometimes only portions. The October 2024 report names Sabari Road. The Madipakkam map uses Sabari Salai. Leave the unmatched name unresolved until location evidence supports the alias.

A December 2025 [report about mostly clear roads](https://timesofindia.indiatimes.com/city/chennai/arterial-roads-of-south-chennai-largely-clear-of-inundation-interior-roads-on-omr-face-waterlogging/articleshow/125725671.cms) mentions puddles and minor edge inundation. It supplies no verified dry segment-hour for this dataset. No report is a training label. Require time-stamped, independently checked flooded and dry observations on identified segments before supervised evaluation.

## Satellite audit, 12 December 2026

The four Earth Search windows returned six Sentinel-2 products, including same-day overlaps, and zero Sentinel-1 GRD matches. Each product was sampled at the 7,574 current road midpoints. Repeated products and shared pixels are not independent observations.

| Window | Products | Cloud samples | Other unknown | Water or land review |
|---|---:|---:|---:|---:|
| January 2021 | 2 | 15148 | 0 | 0 |
| November 2021 | 2 | 15148 | 0 | 0 |
| December 2023 | 1 | 6843 | 731 | 0 |
| October 2024 | 1 | 7574 | 0 | 0 |

Contains modified Copernicus Sentinel data (2021, 2023, 2024) via [Earth Search](https://earth-search.aws.element84.com/v1). [Scene classes](https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/scene-classification/) 8–10 are cloud, 4–5 land review and 6 water review. Other classes stay unknown. A 20 m pixel can include roofs, permanent water or vegetation. Verify baseline water, street alignment, acquisition time and independent ground observations before labelling.

[NRSC ALOS-2](https://ndrf.nrsc.gov.in/documents/Disaster_Document/2021/TN/tnflood50dsc08112021_2300hrs/tnflood50dsc08112021_2300hrs_map.pdf) used November 8 imagery. [Cartosat](https://www.nrsc.gov.in/sites/default/files/pdf/DMSP/Inundated%20Area%20for%20a%20part%20of%20Chennai%20City-Chennai%20corporation%20taluk-4.pdf) used November 13. Both fall outside November 10–12. [NRSC RISAT-1A](https://ndrf.nrsc.gov.in/documents/Disaster_Document/2023/TN/tncyclone50dsc07122023_0600hrs/tncyclone50dsc07122023_0600hrs_map.pdf) acquired December 7, 2023 at 06:00 IST is a regional reference. Obtain a georeferenced layer with coverage and uncertainty information before testing intersections. Do not treat unmapped streets as dry.

The [NRSC December 7 report](https://ndem.nrsc.gov.in/documents/Disaster_Document/2023/TN/tncyclone50dsc07122023_0600hrs/tncyclone50dsc07122023_0600hrs_report.pdf) records distribution of the GIS layer by email to TNSAC and TNSDMA. No verified public vector download was identified. Keep the reference separate from the dashboard and supervised labels.

## Sentinel-1 follow-up, 13 December 2026

The [product inventory](radar-inventory.csv) includes both Earth Search GRD and Microsoft Planetary Computer RTC metadata. We searched the bounding box from 24 days before each event through 12 days after it. Each event runs from midnight IST on its first day up to midnight following its final day. No product in these searches fell inside an event.

| Event | Nearest earlier full footprint | Nearest later full footprint |
|---|---|---|
| 5–7 Jan 2021 | 15 Dec 2020 | 8 Jan 2021 |
| 10–12 Nov 2021 | 4 Nov 2021 | 16 Nov 2021 |
| 3–7 Dec 2023 | 30 Nov 2023 (GRD only) | None in search period |
| 14–16 Oct 2024 | 7 Oct 2024 | 19 Oct 2024 |

All dates are IST. All 28 product records have relative orbit 92, descending. Nineteen footprints cover all three pilot boxes. Nine miss every box and remain in the CSV for auditing. GRD and RTC can describe the same pass. Read the source URLs for product identifiers. The two catalogs can differ in processing and availability.

The October 2024 pair is a candidate for examining change around the event. A later pass could miss short-lived flooding. Earlier conditions could already include standing water. Footprint coverage says nothing about valid pixels, radar shadows or water depth. This audit has no backscatter measurements and creates no road labels.

Catalog metadata for Copernicus Sentinel-1 via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-1-grd) and [Microsoft Planetary Computer](https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc). Catalog contents may change.

## December 2023 evidence review

Four additional references cover Velachery evacuations, a Madipakkam residential video and a shared photo report for Madipakkam and Pallikaranai. The last two locations share one source. All four remain area-level evidence. The current pilot extracts yield 12 area-only references, seven unmatched names and seven references with candidate roads across all four events.

A [later account](https://nammamadipakkam.com/news/2023-12-11-a-city-rising-again-field-notes-from-the-chennai/) describes flooding on Velachery–Madipakkam Road on December 6. Its December 11 publication falls outside the event window, so it stays here for follow-up. The exact segment and observation hour remain unresolved.

## Inspect reports on the dashboard

In Observations, expand Historical flood reports for the selected area. Filter by event and open the linked source. For a named road, expand the possible segments and choose View on map. The highlighted line is a current map candidate. A changed snapshot disables the link. Area-only reports and unmatched names have no segment shortcuts.

Return to Observations to see the selected road. Submitters must independently establish the time, actual condition and supporting evidence. Inspecting a report saves nothing. Leave unclear cases unresolved. Staff review each submission under the existing two-reviewer process before export.
