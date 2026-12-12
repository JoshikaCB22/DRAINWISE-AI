# Historical flood evidence

After generating the pilot layers as described in README.md, run `python history.py` and inspect `data/review.json`. Run `python -m unittest` for tests.

The CSV contains 11 location references across four rain events. Each row links to its source. Dates are publication dates in India, not timestamps for rainfall joins. Bazaar Road is the local search name for the reported Madipakkam Bazaar Road towards Velachery. The area spelling Palikaranai is normalized to Pallikaranai.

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
