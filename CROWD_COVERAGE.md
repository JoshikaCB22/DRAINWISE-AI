# Chennai flood data screening, 15 December 2026

The [Chennai flood history archive](https://huggingface.co/datasets/CashlessConsumer/chennai-flood-history) yielded **zero candidate observations** for the current pilot. The audit read all 173 scrubbed records. All had parseable point coordinates and time-zone-aware timestamps. None fell inside the three discovery rectangles in pilot.py, even without date filtering.

| Local storm window | Records anywhere | Records in pilot |
| --- | ---: | ---: |
| 5–7 January 2021 | 0 | 0 |
| 10–12 November 2021 | 0 | 0 |
| 3–7 December 2023 | 0 | 0 |
| 14–16 October 2024 | 1 | 0 |

The October entry (sid 403) was marked as a test. Missing reports say nothing about whether a street was dry. These approximate rectangles cover parts of the named neighbourhoods. Results cannot be extended to all of Chennai.

## Repeat the check

Download [reports_scrubbed.parquet](https://huggingface.co/datasets/CashlessConsumer/chennai-flood-history/resolve/60074d53fc80d5b61e07494d4c52cebafe242198/crowdsourced/reports_scrubbed.parquet) outside the repository. The screened file had SHA-256 `fa144c74f5243e8edaa58bdffcec54e3cdf992893a52a8eda4edaa59a0dab895`.

```sh
python -m pip install duckdb==2.0.1
python audit_crowd.py /path/to/reports_scrubbed.parquet
python -m unittest test_audit_crowd
```

DuckDB is only needed for this offline check. The script reads longitude then latitude from pointgeom and converts imagetimestamp to Indian time before comparing inclusive dates in events.csv. It counts records, not unique incidents. A photo timestamp may differ from the actual observation time. No submissions or labels are written.

## Other sources screened at catalogue level

- [IIT Madras CrowdWater](https://crowdwater.idf-iitmadras.in/Home/Index) collects street names and depth in centimetres. It asks for the measurement time in remarks for historical entries. Prioritise a de-identified export with recorded times, coordinates and explicit dry observations. The submission form alone provides no historical rows.
- [Chennai monitoring archive](https://huggingface.co/datasets/CashlessConsumer/chennai-flood-monitor-transactions) has rainfall and water-level readings. Join station metadata and confirm reference levels before considering these as inputs. A canal gauge reading cannot establish the condition of a nearby street.
- [OpenCity GCC flooding catalogue](https://data.opencity.in/dataset/chennai-flooding-data) lists inundation points and hazard layers. Verify event dates and hours before using any point. Return-period maps cannot establish observed outcomes.

Follow [the evidence review plan](PREDICTION_READINESS.md) for independent verification and training requirements.
