# Historical flood evidence

After generating the pilot layers as described in README.md, run `python history.py` and inspect `data/review.json`. Run `python -m unittest` for tests.

The CSV contains 11 location references across four rain events. Each row links to its source. Dates are publication dates in India, not timestamps for rainfall joins. Bazaar Road is the local search name for the reported Madipakkam Bazaar Road towards Velachery. The area spelling Palikaranai is normalized to Pallikaranai.

Area reports stay at area level. Exact normalized road names within the study window produce candidates only. Check direction, landmarks and historical geometry against each source before assigning any segment. Never count multiple mentions as separate storms or infer dry roads from missing reports. Training needs independently verified positives and dry observations across more storms.

## Event review

The windows in events.csv are inclusive local calendar days selected for rainfall analysis. They do not establish the duration of flooding. The January and November 2021 reports describe specific roads, sometimes only portions. The October 2024 report names Sabari Road. The Madipakkam map uses Sabari Salai. Leave the unmatched name unresolved until location evidence supports the alias.

A December 2025 [report about mostly clear roads](https://timesofindia.indiatimes.com/city/chennai/arterial-roads-of-south-chennai-largely-clear-of-inundation-interior-roads-on-omr-face-waterlogging/articleshow/125725671.cms) mentions puddles and minor edge inundation. It supplies no verified dry segment-hour for this dataset. No report is a training label. Require time-stamped, independently checked flooded and dry observations on identified segments before supervised evaluation.
