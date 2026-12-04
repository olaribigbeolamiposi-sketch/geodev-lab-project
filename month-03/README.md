
### Week 14: Pipeline findings

The Week 14 pipeline successfully analysed Lagos Mainland using nine clipped grid polygons in EPSG:32631. It processed 31 mapped education records and generated five spatial and raster indicators for each grid cell.

**1. Education facility distribution**

- R2C2 had the highest number of mapped education records, with 9.
- R2C1 followed with 8 education records.
- R1C3 and R2C3 had no mapped education records.
- All 31 education records were assigned exactly once.

**2. Education facility accessibility**

- R1C3 had the largest percentage of land beyond 1 km straight-line reach, at 100%.
- R2C2 had the smallest percentage beyond 1 km, at 3.72%.
- R2C2 also had the shortest centroid-to-facility distance, at 0.080 km.
- These findings show differences in mapped education accessibility across the nine grid cells.

**3. Vegetation analysis (NDVI)**

- R3C2 recorded the highest mean NDVI, at 0.2478.
- R1C3 recorded the lowest mean NDVI, at 0.0632.
- NDVI was calculated using valid raster pixels within each grid cell.
- R1C3 had only 21 valid NDVI pixels, so its mean should be interpreted cautiously.

**4. Pipeline validation**

The pipeline completed successfully in 5.07 seconds.

The validation checks confirmed that:
- All 31 education records were counted exactly once.
- Every calculated reach percentage was between 0 and 100.
- The NDVI validation check passed.
- The GeoPackage, CSV, map PNG and execution log were generated successfully.

These findings demonstrate that one Python command can reproduce a complete geospatial analysis for Lagos Mainland.

The nine grid cells are analytical zones rather than official wards. The results describe mapped facilities, straight-line accessibility and valid satellite observations, not verified school availability or actual travel times.
