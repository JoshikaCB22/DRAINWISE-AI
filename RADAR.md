# Chennai radar change review · October 2024

![Map of dual-channel changes, with missing and mixed signals separated](radar-change.png)

The strongest cluster of reduced radar return is within the Pallikaranai pilot box. Water is one possible explanation. The analysis cannot identify flooded roads or determine water depth. Both acquisitions were around 06:02 IST, on 7 and 19 October. Neither captured the 14–16 October event. A temporary flood could have disappeared before the second acquisition.

## Reading the map

Each block represents approximately 50 × 50 m. Counts below use block centres inside the discovery windows. Windows may overlap and leave gaps. The full map includes the space between them.

| Window | Blocks | Both decreased | Both increased | Mixed | Below threshold | Missing |
|---|---:|---:|---:|---:|---:|---:|
| Velachery | 2754 | 2 | 40 | 529 | 2183 | 0 |
| Pallikaranai | 3591 | 266 | 102 | 935 | 2266 | 22 |
| Madipakkam | 2376 | 4 | 74 | 944 | 1354 | 0 |
| Full map | 16280 | 311 | 325 | 4093 | 11351 | 200 |

The script checks the grid and mask on each image. Any invalid, nonpositive or missing input excludes the entire 5 × 5 block. For each polarization it compares the median linear gamma naught in October 19 and October 7 using 10 log10(later / earlier). Blue and orange require VV and VH to cross the same directional threshold. Mixed covers a single channel crossing or opposite directions. Below threshold does not establish dry conditions.

The 3 dB cutoff is exploratory. Requiring a decrease in both channels yields 434 blocks at 2 dB, 311 at 3 dB and 232 at 4 dB. The median full-map changes are +1.52 dB VV and +0.74 dB VH, with no offset correction. Signal changes can reflect permanent water, surface roughness, vegetation, buildings or radar shadow. No baseline water mask, subpixel registration checks or ground validation were applied. The output stays separate from the observation register and training data.

## Reproduce

Run from the project root with Python 3.12.

    python -m pip install numpy==2.3.5 rasterio==1.5.2 matplotlib==3.10.8
    python radar_change.py
    python -m unittest test_radar_change

The script uses the full-coverage RTC entries in [the inventory](radar-inventory.csv) on descending relative orbit 92. It caches four cropped rasters from the Microsoft Planetary Computer data API in `data/radar-oct` and prints their SHA-256 hashes. Remove cached files to fetch fresh copies. The output includes `change.png` and a WGS84 GeoTIFF named `changes.tif` with VV change, VH change and category bands. Category values 1–4 mean below threshold, mixed, decrease and increase respectively. Missing blocks are NaN.

Contains modified Copernicus Sentinel data (2024), [7 October](https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc/items/S1A_IW_GRDH_1SDV_20241007T003159_20241007T003224_055989_06D8D1_rtc) and [19 October](https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-1-rtc/items/S1A_IW_GRDH_1SDV_20241019T003159_20241019T003224_056164_06DFBD_rtc), via Microsoft Planetary Computer.

## Inspect the layer in the dashboard

Open GIS map, choose a pilot area and enable **Radar change · 7–19 Oct 2024**. Adjust opacity to see roads underneath. Select a point to read its block category. The current road layer remains selectable. The overlay is off by default and resets when the pilot area changes. It always compares the two October acquisitions, independently of the selected rainfall event or scenario.

The dashboard bundles the reviewed grid in `ui/radar-grid.json`. No satellite credentials or Python raster packages are needed to view it. To check a regenerated grid, run `python radar_change.py` and compare `data/radar-oct/radar-grid.json` against the bundled copy. Review any differences before replacing the bundled file and running `npm run build`.
