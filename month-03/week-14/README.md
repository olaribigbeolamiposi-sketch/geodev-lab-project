# Week 14: Lagos Mainland GIS Analysis Pipeline

## Research question
How do mapped education-facility access and satellite-derived vegetation vary among small analysis grid cells within Lagos Mainland LGA?

## Run
From the **existing repository root**:

```powershell
uv run month-03/week-14/pipeline.py
```

The first run uses the locally generated Week 12 NDVI raster at
`data/processed/lagos_mainland_ndvi.tif` to create
`month-03/week-14/lagos_ndvi_source.npz`, a compact package of the *actual NDVI pixel values and georeferencing*.
**Commit the `.npz`** alongside the scripts. Subsequent runs (including a grader's fresh checkout)
will use the `.npz` file and do not require any `.tif`. The pipeline reconstructs an in-memory raster via Rasterio; it does not commit a GeoTIFF.
Do not commit any `.tif`, `.TIF`, or `.venv` files.

## Files and stages
- `ward_tools.py` provides documented, reusable functions for loading, cleaning, clipping a grid, spatially counting points, nearest distance, 1 km buffer coverage, raster reading, and NDVI zonal statistics.
- `pipeline.py` defines settings and five stages: `load()`, `prepare()`, `analyse()`, `check()`, `export()`.
- A 3×3 regular grid clipped to the Lagos Mainland boundary supplies **analysis polygons**. These are **not administrative wards**.

## Inputs
- `lagos_mainland_analysis_ready.gpkg` layer `boundary_utm31n`: Lagos Mainland boundary, EPSG:32631.
- `data/raw/education_points.csv`: 31 prepared education points, with metre-based `X`/`Y` coordinates in EPSG:32631.
- `month-03/week-12/my_zonal_stats.csv`: a separate **named table**, joined by the cleaned name `Lagos Mainland`. Its Week 12 mean NDVI is context for comparison, **not** a new NDVI observation in each grid cell.
- `month-03/week-14/lagos_ndvi_source.npz`: source for true Week 12 NDVI pixels and geo-transform. Generated from the local `data/processed/lagos_mainland_ndvi.tif` on the first run and committed thereafter. The original raster comes from Landsat 8 Collection 2 Level-2 imagery captured 17 January 2025.

## Indicators per clipped grid polygon
- `area_km2`: area of grid cell inside Lagos Mainland.
- `education_count`: number of mapped education records spatially within the cell.
- `nearest_km`: straight-line distance from cell's interior representative point to the nearest mapped education point.
- `pct_beyond_1km`: percentage of the cell's land area outside 1 km Euclidean buffers of all mapped education points.
- `mean_ndvi`: mean of valid (-1 to 1), unmasked raster NDVI pixels inside the cell.
- `valid_ndvi_px`: number of valid raster cells used in the mean.
- `week12_overall_ndvi`: an area-wide comparison value joined **by name** from Week 12, repeated for context and **not** a grid-cell mean.

## Checks and logging
The pipeline logs warnings if any education point is not counted exactly once, reach percentages are outside 0–100, cells lack valid NDVI, or the name join fails. The log also shows successful stages and execution duration.


## Outputs

The pipeline successfully generated the following files:

```text
month-03/week-14/outputs/
├── lagos_grid_indicators.gpkg
├── lagos_grid_indicators.csv
├── lagos_access_map.png
└── pipeline.log
```

- `lagos_grid_indicators.gpkg`: Contains the nine analysis polygons and their calculated indicators.
- `lagos_grid_indicators.csv`: Contains education counts, area measurements, accessibility percentages and NDVI statistics.
- `lagos_access_map.png`: Displays the Lagos Mainland education points and the percentage of land beyond 1 km, with legends.
- `pipeline.log`: Records execution stages, validation checks, warnings and processing time.

The pipeline successfully completed its analysis and validation checks.


## Findings and interpretation

The Week 14 pipeline successfully analysed Lagos Mainland LGA using nine clipped analysis-grid polygons in EPSG:32631.

The study area covers approximately **23.49 km²**, with **31 mapped education records**.

### Education facility distribution

- R2C2 contained the highest number of mapped education records, with **9**.
- R2C1 followed with **8** education records.
- R1C3 and R2C3 contained **0** mapped education records.
- All **31 education records** were successfully assigned exactly once.

### Education facility accessibility

- R1C3 had the highest percentage of land beyond 1 km reach, at **100%**.
- R2C2 had the lowest percentage beyond 1 km, at **3.72%**.
- R2C2 had the shortest representative-point-to-facility distance, at **0.080 km**.
- R1C1 had **49.63%** of its area beyond the 1 km straight-line reach.

These findings show differences in the distribution and proximity of mapped education records across Lagos Mainland.

### Vegetation analysis (NDVI)

- R3C2 had the highest mean NDVI, at **0.2478**.
- R1C3 had the lowest mean NDVI, at **0.0632**.
- The overall Week 12 mean NDVI was **0.149**, calculated from **7,890 valid pixels**.
- R1C3 contained only **21 valid NDVI pixels**, so its mean should be interpreted cautiously.

The NDVI differences suggest variation in vegetation-related reflectance across the study area.

### Pipeline validation

The pipeline completed successfully in **5.07 seconds**.

Its validation checks confirmed that:

- All 31 education records were counted exactly once.
- All reach percentages were between 0 and 100.
- The NDVI validation check passed.
- The GeoPackage, CSV, map PNG and pipeline log were generated successfully.

The pipeline demonstrates how multiple GIS analyses can be combined into one automated and reproducible Python workflow.

The results describe analytical grid cells, not official wards. Straight-line distances do not represent actual travel times, and mapped education records are not necessarily a complete inventory of schools.


## Limitations
- These polygons are analysis grid cells, **not wards**; results depend on the chosen grid size and placement.
- The 31 points are prepared OSM education records, not a verified full school inventory or a deduplicated institution census. Some labels may be inconsistent or missing.
- Distance measures are straight-line, not walking or driving distances. An interior representative point does not describe access for every resident.
- `pct_beyond_1km` refers to **area**, not population.
- Only pixels valid in the chosen Landsat scene contribute to `mean_ndvi`; some cells may have no data. NDVI is not vegetation coverage percentage.
- The Week 12 named table stores the **whole-LGA** NDVI reference, not grid-cell-specific observations.

## Reproducibility test
After a successful first run, confirm `lagos_ndvi_source.npz` is present. Delete **only** `month-03/week-14/outputs/`, then run the same command again. The four outputs should be recreated. GitHub submission must include the `.npz` for a checkout to run without the excluded original GeoTIFF.
