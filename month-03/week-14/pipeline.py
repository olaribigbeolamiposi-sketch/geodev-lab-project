"""One-command Lagos Mainland education-access and NDVI analysis pipeline.

From the repository root: uv run month-03/week-14/pipeline.py
"""

import logging
import time
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import ward_tools as wt

# -------------------- SETTINGS --------------------
ROOT = Path(__file__).resolve().parents[2]
WEEK = ROOT / "month-03/week-14"
BOUNDARY_FILE = ROOT / "lagos_mainland_analysis_ready.gpkg"
BOUNDARY_LAYER = "boundary_utm31n"
EDUCATION_CSV = ROOT / "data/raw/education_points.csv"
NAME_JOIN_TABLE = ROOT / "month-03/week-12/my_zonal_stats.csv"
NDVI_LOCAL = ROOT / "data/processed/lagos_mainland_ndvi.tif"
NDVI_BUNDLE = WEEK / "lagos_ndvi_source.npz"
OUT_DIR = WEEK / "outputs"
WORKING_CRS = "EPSG:32631"
REACH_M = 1000
GRID_ROWS, GRID_COLS = 3, 3

OUT_DIR.mkdir(parents=True, exist_ok=True)
log = logging.getLogger("lagos_pipeline")
log.setLevel(logging.INFO)
log.handlers.clear()
fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
for handler in (logging.FileHandler(OUT_DIR / "pipeline.log", mode="w", encoding="utf-8"),
                logging.StreamHandler()):
    handler.setFormatter(fmt)
    log.addHandler(handler)
log.propagate = False


def load():
    """Load the Lagos Mainland polygon, school CSV and Week 12 named table."""
    boundary = wt.load_layer(BOUNDARY_FILE, BOUNDARY_LAYER)
    schools = wt.load_school_points(EDUCATION_CSV, WORKING_CRS)
    table = pd.read_csv(NAME_JOIN_TABLE)
    needed = {"area", "mean_ndvi", "valid_pixels"}
    if missing := needed - set(table.columns):
        raise ValueError(f"Week 12 name-join table missing: {sorted(missing)}")
    log.info("Loaded %d boundary feature(s), %d education records, %d joined-table row(s)",
             len(boundary), len(schools), len(table))
    return boundary, schools, table


def prepare(boundary, schools, table):
    """Repair projection and create nonadministrative analysis grid cells."""
    boundary = wt.prepare_layer(boundary, WORKING_CRS)
    schools = wt.prepare_layer(schools, WORKING_CRS)
    zones = wt.make_grid(boundary, rows=GRID_ROWS, cols=GRID_COLS)
    zones["area_key"] = zones["area_name"].map(wt.clean_name)
    reference = table.rename(columns={"mean_ndvi": "week12_overall_ndvi",
                                      "valid_pixels": "week12_valid_pixels"}).copy()
    reference["area_key"] = reference["area"].map(wt.clean_name)
    zones = zones.merge(reference[["area_key", "week12_overall_ndvi",
                                   "week12_valid_pixels"]],
                        on="area_key", how="left", validate="many_to_one")
    if zones["week12_overall_ndvi"].isna().any():
        log.warning("Some grid cells did not match the Week 12 name-join table")
    log.info("Prepared %d clipped grid polygons in %s", len(zones), WORKING_CRS)
    return zones, schools, boundary


def analyse(zones, schools):
    """Calculate area, facility count, distance, reach and genuine raster NDVI."""
    zones["area_km2"] = (zones.geometry.area / 1_000_000).round(3)
    zones, spatial_count = wt.count_points(zones, schools)
    zones = wt.nearest_distance_km(zones, schools)
    zones = wt.percent_beyond(zones, schools, REACH_M)
    with wt.open_ndvi_raster(NDVI_LOCAL, NDVI_BUNDLE) as ndvi:
        zones = wt.zonal_ndvi(zones, ndvi)
    log.info("Computed five indicators for %d grid cells", len(zones))
    return zones, spatial_count


def check(zones, schools, spatial_count):
    """Log warnings for missing facilities, invalid percentages and raster gaps."""
    if spatial_count != len(schools):
        log.warning("Facility count mismatch: %d spatial matches for %d records",
                    spatial_count, len(schools))
    else:
        log.info("Facility-count check passed: all %d assigned once", len(schools))
    if zones["pct_beyond_1km"].isna().any() or not zones["pct_beyond_1km"].between(0, 100).all():
        log.warning("Some 1 km reach percentages fall outside 0 to 100")
    else:
        log.info("Percentage check passed: all values between 0 and 100")
    if zones["mean_ndvi"].notna().sum() == 0:
        log.warning("No grid cells have a valid raster NDVI measurement")
    elif zones["mean_ndvi"].isna().any():
        log.warning("Some grid cells have no valid NDVI pixels")
    elif not zones["mean_ndvi"].dropna().between(-1, 1).all():
        log.warning("NDVI outside the valid -1 to +1 range")
    else:
        log.info("NDVI check passed for all cells")
    if zones["week12_overall_ndvi"].isna().any():
        log.warning("The name join to Week 12 results was incomplete")
    log.info("Checks finished")


def export(zones, schools, boundary):
    """Write a GeoPackage, CSV, classified map with legend, and log."""
    keep = ["zone_name", "area_name", "area_km2", "education_count",
            "nearest_km", "pct_beyond_1km", "mean_ndvi", "valid_ndvi_px",
            "week12_overall_ndvi", "week12_valid_pixels"]
    zones[keep + ["geometry"]].to_file(
        OUT_DIR / "lagos_grid_indicators.gpkg", layer="grid_indicators", driver="GPKG"
    )
    zones[keep].to_csv(OUT_DIR / "lagos_grid_indicators.csv", index=False)

    fig, ax = plt.subplots(figsize=(8, 7))
    zones.plot(column="pct_beyond_1km", cmap="OrRd", legend=True, ax=ax,
               edgecolor="white", linewidth=1,
               legend_kwds={"label": "Area beyond 1 km of a mapped facility (%)"},
               missing_kwds={"color": "lightgrey", "label": "No result"})
    boundary.boundary.plot(ax=ax, color="black", linewidth=1.5)
    schools.plot(ax=ax, color="navy", markersize=12, alpha=.65,
                 label="Mapped education record")
    ax.legend(loc="lower left")
    ax.set_title("Lagos Mainland: education access by clipped analysis grid")
    ax.set_xlabel("Easting (metres, UTM 31N)")
    ax.set_ylabel("Northing (metres, UTM 31N)")
    ax.set_aspect("equal")
    fig.savefig(OUT_DIR / "lagos_access_map.png", dpi=180, bbox_inches="tight")
    plt.close(fig)
    log.info("Saved GeoPackage, CSV, and map PNG to %s", OUT_DIR)
    return zones[keep]


def main():
    """Run all five GIS stages using one repeatable command."""
    t0 = time.perf_counter()
    log.info("Starting Lagos Mainland Week 14 pipeline")
    try:
        boundary, schools, reference = load()
        zones, schools, boundary = prepare(boundary, schools, reference)
        zones, spatial_count = analyse(zones, schools)
        check(zones, schools, spatial_count)
        report = export(zones, schools, boundary)
        log.info("Finished successfully in %.2f seconds", time.perf_counter()-t0)
        print("\n" + report.to_string(index=False))
        print("\nOutputs:", OUT_DIR)
        print("Portable NDVI source:", NDVI_BUNDLE)
    except Exception:
        log.exception("Pipeline failed")
        raise


if __name__ == "__main__":
    main()
