# Chennai sensor coverage, 15 December 2026

The [archived Chennai monitoring tables](https://huggingface.co/datasets/CashlessConsumer/chennai-flood-monitor-transactions/tree/e8db7c44ebb36aa4a7e04b20dc2935ae2253d0c6) did not yield a confirmed local sensor series for the four storms. The existing rainfall inputs remain unchanged.

| Pilot rectangle | Automatic rain registry IDs | Water-level site in awlr_44 | Dated water readings across archive | In storm windows |
| --- | --- | --- | ---: | ---: |
| Velachery | 026 | Veerangal Odai near Puzhuthivakkam MRTS | 4,446 | 0 |
| Pallikaranai | 057, 200, 344, 372, 373 | Narayanapuram Lake | 654 | 0 |
| Madipakkam | 199, 377 | None | 0 | 0 |

All eight rain IDs carry the Station_ prefix. None matched awsid exactly. This leaves coverage unresolved. An unmatched identifier does not indicate zero rainfall or prove that a station was offline. The two water series begin in April 2025, after all four pilot storms. The alternate awlr_gcc_existing_46 register puts a similarly named Veerangal site outside the Velachery rectangle. Confirm the installation and coordinates before assigning it to a street.

## Regional comparison

Meenambakkam ISRO has 287 non-null rainfall rows on the January 5–7, 2021 source dates and none in the other three windows. The nearby AWS registry entry is outside all three pilot rectangles. The audit queries the transaction name directly without assuming a registry join. Confirm the recording clock, units, reset schedule and whether readings are cumulative before deriving hourly totals. No lake or canal value establishes a flooded or dry street.

## Repeat locally

Download the following Parquet files from the linked revision, preserving their relative paths in an external folder.

- data/awlr_waterlevel.parquet, data/aws_arg_rain_met.parquet, data/srg_rain.parquet
- stations/arg_registry_328.parquet, stations/aws_registry_39.parquet, stations/srg.parquet, stations/awlr_44.parquet

```sh
python -m pip install duckdb==2.0.1
python audit_sensors.py /path/to/archive
python -m unittest test_audit_sensors test_audit_crowd test_audit_pilot
```

The audit uses pilot.py rectangles and inclusive events.csv dates. It compares source date prefixes without time-zone conversion. Counts represent non-null rows, including zero readings, without deduplication. The alternate register comparison was manual. DuckDB is optional for the application. No archive files or credentials are committed.
