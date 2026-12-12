# Historical flood evidence

After generating the pilot layers as described in README.md, run `python history.py` and inspect `data/review.json`. Run `python -m unittest` for tests.

The starter CSV records four location references from two news sources for one storm. Dates are publication dates in India, not timestamps for rainfall joins. Bazaar Road is the local search name for the reported Madipakkam Bazaar Road towards Velachery. The area spelling Palikaranai is normalized to Pallikaranai.

Area reports stay at area level. Exact normalized road names within the study window produce candidates only. Check direction, landmarks and historical geometry against each source before assigning any segment. Never count multiple mentions as separate storms or infer dry roads from missing reports. Training needs independently verified positives and dry observations across more storms.
