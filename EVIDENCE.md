# Chennai flood evidence review

## 13 December 2026

The register now contains 22 location leads from 10 URLs across four rainfall windows. A lead is a place mentioned in a report. Multiple streets from one article share a source. The current road extract yields 108 candidate matches across seven leads. Seven other names have no exact match and eight leads identify only a neighbourhood or wider area.

### New leads and their limits

| Window | Source and location | What to check |
| --- | --- | --- |
| January 2021 | [The New Indian Express](https://www.newindianexpress.com/cities/chennai/2021/Jan/07/velachery-under-water-battered-roads-add-to-woes-2246577.html) names Ram Nagar North Extension Second Street, Venkateshwara Street and First Cross Street in its Velachery coverage. | This extends the existing Kalki Nagar article. It describes recurring drainage problems. Confirm the actual date and location, especially for the generic First Cross Street name. |
| November 2021 | [The New Indian Express](https://www.newindianexpress.com/cities/chennai/2021/Nov/11/parts-of-chennai-inundated-due-to-overnight-rains-despite-officials-working-through-the-night-to-dr-2382208.html) reports flooding in AGS Colony, Velachery. | Keep this at neighbourhood level until a street and time are documented. |
| December 2023 | [The New Indian Express](https://www.newindianexpress.com/states/tamil-nadu/2023/dec/05/cyclone-michaung-water-levels-yet-to-recede-in-several-localities-in-chennai-2638840.html) reports water on part of the Velachery–Tambaram corridor and flooding in parts of Pallikaranai. | The corridor crosses neighbourhoods. Locate the affected stretch before choosing a segment. A nearby rescue time cannot establish a road observation time. |
| December 2023 | [News Today](https://newstodaynet.com/2023/12/05/madipakkam-in-a-shambles-after-heavy-rain/) reports water on Lakshmi Nagar First Street and Main Road in Madipakkam. | Confirm whether Main Road refers to Lakshmi Nagar Main Road. Depth figures for other neighbourhoods do not apply here. |
| October 2024 | [The New Indian Express](https://www.newindianexpress.com/amp/story/states/tamil-nadu/2024/Oct/15/heavy-rains-lash-chennai-disrupts-public-life-as-northeast-monsoon-sets-in) identifies Tansi Nagar 16th and 19th Streets in Velachery and interior roads in Madipakkam. | The article describes Tuesday afternoon, 15 October, and was updated on 16 October. The two named streets yield three and nine candidate segments respectively. Check photographs or field logs for the exact location and time. |

### Dry evidence

[The Times of India](https://timesofindia.indiatimes.com/city/chennai/arterial-roads-of-south-chennai-largely-clear-of-inundation-interior-roads-on-omr-face-waterlogging/articleshow/125725671.cms) describes a clear bus depot in Velachery in December 2025. This falls outside the four baseline windows and does not establish a dry road segment. It was excluded. Unreported streets remain unknown.

### Reproduce the queue

Run `python history.py` with the three pilot extracts, then `python features.py --events events.csv`. Counts depend on the map snapshot. Inspect candidate IDs in `data/review.json`. The report date indexes the source, never an observation hour. Only submit independently documented observations through the review workflow. No new lead provides a verified street-hour label.
