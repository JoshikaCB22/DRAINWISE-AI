# Can Drainwise evaluate one-hour flood predictions?

**Blocked as of 18 December 2026.** The local pilot has four storm windows and 2,544,864 street-hours of input data. Its observation database has zero rows and there is no verified.csv export. Neither flooded nor dry examples are available for evaluation. Accuracy and risk thresholds remain unknown.

## What the historical reports establish

The review queue contains 29 reports from 16 source URLs. Its 108 candidate matches are possible street locations, not independent observations.

| Storm | Area only | Unmatched | Needs street review |
|---|---:|---:|---:|
| January 2021 | 0 | 3 | 1 |
| November 2021 | 1 | 0 | 3 |
| Michaung, December 2023 | 9 | 3 | 1 |
| October 2024 | 4 | 2 | 2 |
| Total | 14 | 8 | 7 |

Candidate streets in chronological order include Kalki Nagar Main Road (January 2021), Velachery Main Road, Madipakkam Main Road and Sabari Salai (November 2021), Bazaar Road (Michaung), and Tansi Nagar 16th Street and 19th Street (October 2024). None of these seven candidates covers Pallikaranai, so evaluating that area also requires new street-level evidence.

## Review worklist

[Open the December 18 snapshot](review-tasks-2026-12-18.csv)

Run `python history.py` then `python review_queue.py` from the prepared project root. Open `data/review-tasks.csv` in a spreadsheet. Each report appears once with all candidate segment IDs and map dates. This file is for investigation only. Use the observation workflow for verified records.

Start with Tansi Nagar 16th Street (three possible segments in the cached extract). Even this narrowest match needs an exact location and observation time. The December 18 additions cover Velachery and Madipakkam at area level and a reported Velachery Subway closure. The subway name has no exact match in the pilot extract. A closure cannot label every nearby road. Source URLs are in [reports.csv](reports.csv).

## Collection and evaluation order

1. Start with the seven reports that have candidate streets. Check the original evidence for an observation hour and specific segment. A publication date alone cannot establish the hour. Keep uncertain matches out of training.
2. Seek dated field or municipal records of both flooded streets and explicitly observed dry streets during the same storms. Silence in a report cannot establish a dry outcome. Record the segment, map snapshot, exact UTC hour, outcome and source URL. Have a separate verifier check the evidence and geometry.
3. Aim to reserve October 2024 for testing. The code selects the latest **labelled** storm, so confirm the actual test event before interpreting results. Exclude its OpenStreetMap ways from training. For a geographic holdout, also exclude all ways from that area. Retain at least two earlier storms after exclusions, with both outcomes in the training set and both in the test set.
4. Export approved observations to data/verified.csv and run `python audit_pilot.py`. Check for missing prior-hour rainfall, duplicate observations and changed snapshots. Passing the split checks permits retrospective evaluation. It does not establish adequate sample size, calibration or readiness for live warnings.

The feature builder masks land-cover fields through 2021 and channel fields at boundary or missing-channel locations. Preserve the original segment ID when reviewing predictions for those rows. Recheck with `python -m unittest test_ml test_features test_audit_pilot`.
