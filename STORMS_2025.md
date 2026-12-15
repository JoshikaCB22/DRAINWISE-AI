# 2025 storm screening for Chennai

**Review December 2 first.** The regional gauges, Veerangal series and local reporting all cover the early December storm. The measurement day is ambiguous and the reports lack an exact street observation hour. No new event or label was added.

## Archive check

Run the [sensor audit setup](SENSOR_COVERAGE.md) with the same archive revision. Also see stations/srg_registry.parquet for the station names. Run `python audit_2025.py /path/to/archive` and `python -m unittest test_audit_2025`.

The two regional comparison gauges are Anna University (CHNZ13SRG03) and Sholinghanallur (CHNZ15SRG11), matched by srd_id. The two water sites are Veerangal Odai and Narayanapuram Lake. All 4,412 non-null water readings with a 2025 source date have an Indian calendar date exactly one day later in combined_datetime. There are 115 source dates with both a water reading and a regional rainfall entry. This does not establish simultaneous measurements.

| 2025 date | Anna University | Sholinghanallur | Water rows by source date | Water rows by timestamp in IST |
| --- | ---: | ---: | ---: | ---: |
| Apr 16 | 68.2 | 5.5 | 0 | 0 |
| Oct 20 | 16.4 | 79.6 | 0 | 4 |
| Oct 21 | 58.2 | 57.2 | 0 | 0 |
| Oct 27 | 46.2 | 36.6 | 12 | 0 |
| Dec 1 | 127.2 | 111.0 | 12 | 12 |
| Dec 2 | 33.2 | 68.6 | 12 | 12 |
| Dec 3 | 15.2 | 22.4 | 12 | 12 |

Rain values are raw archive fields. Their measurement hour was missing and the alternate time field used a 1969 timestamp on these December dates. Equal water counts for December refer to different records. The twelve timestamps on December 2 span only 10:00–12:45 IST. Never sum the columns or silently shift dates.

## Street evidence to verify

- [October 20, Hindustan Times](https://www.hindustantimes.com/india-news/chennai-weather-live-updates-rain-diwali-waterlogging-airport-velachery-train-status-101760932755468.html) identifies affected neighbourhoods. The four Veerangal timestamps that day carry October 19 source dates.
- [October 21, reported October 22 by The New Indian Express](https://www.newindianexpress.com/cities/chennai/2025/Oct/22/chennai-receives-heavy-northeast-monsoon-showers-medavakkam-records-10-cm-rainfall) identifies AGS Colony 3rd Main Road and 6th Cross Street in Velachery. Confirm the colony and segment before matching generic road names. Neither water time field provides coverage that day.
- [December 2, reported December 3 by The Times of India](https://timesofindia.indiatimes.com/city/chennai/arterial-roads-of-south-chennai-largely-clear-of-inundation-interior-roads-on-omr-face-waterlogging/amp_articleshow/125725671.cms) describes a clear Vijaya Nagar depot in Velachery and minor edge pooling on Eswaran Koil Street in Madipakkam. A depot cannot establish adjacent road conditions. Edge pooling needs a defined outcome threshold.

Confirm the archive clock and rainfall accumulation interval with the data provider. Seek dated field logs or photographs for the same segments and hours, then apply the [independent review rules](PREDICTION_READINESS.md).
