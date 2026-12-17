# Chennai historical hotspot review

17 December 2026 · [Archive revision and both source files](https://huggingface.co/datasets/CashlessConsumer/chennai-flood-history/tree/60074d53fc80d5b61e07494d4c52cebafe242198/hotspots_2015) · [Source catalogue](https://github.com/ungalsoththu/chennai-flood-undersight/blob/main/DATA-CATALOGUE.md)

**Training remains blocked.** These point layers have no observation hour and provide no verified dry controls. The 2015 depth bands describe historical hotspots. Even the lowest band cannot be treated as dry. Both layers predate the four pilot storms.

| Layer | All records | Velachery | Madipakkam | Pallikaranai |
| --- | ---: | ---: | ---: | ---: |
| GCC 2015 | 327 | 34 | 5 | 1 |
| GCC northeast monsoon 2020 | 53 | 6 | 2 | 0 |

The audit compares points inside pilot.py rectangles with full street line geometry from the December 2026 map snapshot. It uses the project's local metre projection. The nearest candidate is a search aid. No road is automatically assigned.

| Search radius | Points with only one nearby segment | Points near any segment flagged at 60 mm |
| --- | ---: | ---: |
| 25 m | 16 | 3 |
| 50 m | 3 | 7 |
| 100 m | 0 | 16 |

All 48 points had at least one segment within 25 m. The overlap changes substantially with radius. The 60 mm scenario applies the current map rule to modern terrain and channel data, without reconstructing either historical storm. These counts cannot measure prediction accuracy, recall or flood probability.

## Records for manual reconciliation

At 50 m, 45 points have more than one nearby segment. The remaining three all have different names in the archive and on the nearest mapped street.

| 2020 source ID | Archive description | Nearest current segment | Current map name |
| --- | --- | --- | --- |
| 19 | Ram Nagar 2nd Street | Velachery/27319410/0 | ramnagarst 1st main road |
| 20 | Ram Nagar 3rd Street | Velachery/27319412/0 | Subramaniyan Street |
| 23 | Ram Nagar 8th Street | Velachery/27319431/0 | Ramasamy Street |

Check historical street aliases and the original survey location before relying on any match. For training, seek separate dated records for the pilot events with exact observation times, source evidence and independent geometry verification. See [training requirements](PREDICTION_READINESS.md).

## Repeat the comparison

After the native historical build, download both Parquet files from the pinned archive folder above into one external directory. Replace the example directory in the command. The script verifies both file hashes. DuckDB is only required for this check.

```sh
python -m pip install duckdb==2.0.1
python audit_hotspots.py /path/to/hotspots_2015 --radius 50 > data/hotspot-review.json
python -m unittest test_audit_hotspots
```

Repeat with 25 or 100 metres to test sensitivity. The output includes the source ID, both names, archived band, nearest candidate and distance, plus counts of nearby, screenable and flagged segments. The script reads SQLite in read-only mode. It does not create labels or modify the model.

## Explore the historical layer

In **GIS map**, select **Street screening** and check **Historical flood hotspots**. Choose both years or one archive year. Click a marker or choose a point from the list. The dashed circle shows the search radius around that archive coordinate. The marker colours distinguish years, not severity.

Select 25, 50 or 100 metres and move the elapsed storm slider. The count is the number of filtered archive records with at least one nearby segment in the current “Review first” category. It counts all points for the chosen area and year, including those outside the current zoom. The nearest candidate can have a different street name. Missing coverage and absent archive records cannot establish dry conditions.

The bundled layer works without a runtime download. To regenerate it from the same two verified Parquet files, run the following from the repository root.

```sh
python scripts/build_hotspots.py /path/to/hotspots_2015
npm run build
node --test ui/hotspots.test.mjs
```

The source is the [GCC historical layers archived by CashlessConsumer](https://huggingface.co/datasets/CashlessConsumer/chennai-flood-history/tree/60074d53fc80d5b61e07494d4c52cebafe242198/hotspots_2015). The subset retains source IDs, coordinates, archive names and any recorded depth bands. The browser recomputes distances using the currently loaded road geometry. It never writes observations or training labels.

## Compare historical locations

In GIS map, enable Historical flood hotspots and expand Hotspot analysis.
The panel uses both years in the selected pilot area even when the map shows
one year. Choose a road coverage group and inspect a record to locate it.
The road search radius and simulated rainfall affect street screening.

Cross-year distance is a separate control. Each 2020 point is paired with
its nearest 2015 point within the selected distance, using approximate
straight-line metres. Select a pair to show both years with white rings.
At 250 m in Velachery, three 2020 points share one earlier location.
Proximity alone cannot establish repeated flooding on the same street
or validate predictions. This comparison leaves model labels unchanged.
