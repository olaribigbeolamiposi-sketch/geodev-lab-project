"""Reusable tools for the Lagos Mainland education-access pipeline."""

from contextlib import contextmanager
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from affine import Affine
from rasterio.io import MemoryFile
from rasterio.mask import mask
from shapely.geometry import box


def load_layer(path, layer=None):
    """Load a nonempty vector layer with a known CRS."""
    data = gpd.read_file(path, layer=layer)
    if data.empty:
        raise ValueError(f"No features in {path}")
    if data.crs is None:
        raise ValueError(f"Missing CRS in {path}; verify its original CRS first")
    return data


def load_school_points(path, crs):
    """Convert an education CSV with projected X/Y columns to points."""
    table = pd.read_csv(path)
    missing = {"X", "Y"} - set(table.columns)
    if missing:
        raise ValueError(f"Missing coordinate columns: {sorted(missing)}")
    if table.empty:
        raise ValueError("The education CSV is empty")
    x = pd.to_numeric(table["X"], errors="coerce")
    y = pd.to_numeric(table["Y"], errors="coerce")
    if x.isna().any() or y.isna().any():
        raise ValueError("The education CSV has invalid X or Y coordinates")
    return gpd.GeoDataFrame(table, geometry=gpd.points_from_xy(x, y), crs=crs)


def clean_name(value):
    """Standardise area names before joining tables."""
    return str(value).strip().upper().replace("-", " ")


def prepare_layer(data, crs):
    """Reproject a layer and repair any invalid geometries."""
    projected = data.to_crs(crs).copy()
    projected["geometry"] = projected.geometry.make_valid()
    return projected[projected.geometry.notna() & ~projected.geometry.is_empty].copy()


def make_grid(boundary, rows=3, cols=3):
    """Clip a labelled regular grid to the Lagos Mainland boundary."""
    if rows < 1 or cols < 1:
        raise ValueError("Grid rows and columns must be positive")
    study = boundary.geometry.union_all()
    minx, miny, maxx, maxy = study.bounds
    width, height = (maxx-minx)/cols, (maxy-miny)/rows
    features = []
    for row in range(rows):
        for col in range(cols):
            cell = box(minx+col*width, miny+row*height,
                       minx+(col+1)*width, miny+(row+1)*height)
            part = study.intersection(cell)
            if part.is_empty or part.area < 1.0:
                continue
            features.append({
                "zone_name": f"R{row+1}C{col+1}",
                "area_name": "Lagos Mainland",
                "geometry": part
            })
    if not features:
        raise ValueError("No grid cells overlap the study boundary")
    return gpd.GeoDataFrame(features, geometry="geometry", crs=boundary.crs)


def count_points(zones, points):
    """Count school records within each nonoverlapping grid polygon."""
    joined = gpd.sjoin(points, zones[["zone_name", "geometry"]],
                       how="inner", predicate="within")
    counts = joined.groupby("zone_name").size().rename("education_count")
    out = zones.join(counts, on="zone_name")
    out["education_count"] = out["education_count"].fillna(0).astype(int)
    return out, len(joined)


def nearest_distance_km(zones, points):
    """Measure distance from each grid representative point to a school."""
    if points.empty:
        raise ValueError("No school points available for distance calculation")
    output = zones.copy()
    output["nearest_km"] = [
        round(float(points.distance(geom.representative_point()).min()) / 1000, 3)
        for geom in output.geometry
    ]
    return output


def percent_beyond(zones, points, distance_m):
    """Measure percent of each grid cell outside school reach buffers."""
    if distance_m <= 0:
        raise ValueError("Reach distance must be positive")
    output = zones.copy()
    footprint = points.geometry.buffer(distance_m).union_all()
    output["pct_beyond_1km"] = [
        round(100 * geom.difference(footprint).area / geom.area, 2)
        for geom in output.geometry
    ]
    return output


def bundle_local_raster(source_tif, output_npz):
    """Preserve actual NDVI pixels and georeferencing without committing a TIFF."""
    with rasterio.open(source_tif) as src:
        if src.count != 1 or src.crs is None:
            raise ValueError("Expected a single-band, georeferenced NDVI raster")
        transform = src.transform
        output_npz.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            output_npz,
            pixels=src.read(1),
            crs=src.crs.to_string(),
            transform=np.array([transform.a, transform.b, transform.c,
                                transform.d, transform.e, transform.f]),
            nodata=float(src.nodata) if src.nodata is not None else np.nan,
        )


@contextmanager
def open_ndvi_raster(local_tif, packed_npz):
    """Open real NDVI pixels from a portable non-TIFF bundle or local raster."""
    if not packed_npz.exists():
        if not local_tif.exists():
            raise FileNotFoundError(
                f"Missing raster: {local_tif}. Run the Week 12 NDVI script locally "
                f"to produce it; the first Week 14 run will create {packed_npz}."
            )
        bundle_local_raster(local_tif, packed_npz)

    with np.load(packed_npz, allow_pickle=False) as packed:
        pixels = packed["pixels"]
        crs = str(packed["crs"].item())
        transform = Affine(*packed["transform"].tolist())
        nodata = float(packed["nodata"].item())
    profile = dict(driver="GTiff", height=pixels.shape[0], width=pixels.shape[1],
                   count=1, dtype=str(pixels.dtype), crs=crs, transform=transform,
                   nodata=nodata)
    # The temporary in-memory GeoTIFF is never committed to GitHub.
    with MemoryFile() as memfile:
        with memfile.open(**profile) as dst:
            dst.write(pixels, 1)
        with memfile.open() as src:
            yield src


def zonal_ndvi(zones, raster_src):
    """Calculate average valid NDVI and valid-pixel count per grid cell."""
    projected = zones.to_crs(raster_src.crs)
    means, counts = [], []
    for geom in projected.geometry:
        try:
            pixels, _ = mask(raster_src, [geom], crop=True, filled=False)
            good = np.ma.masked_invalid(pixels[0]).compressed()
            good = good[(good >= -1) & (good <= 1)]
        except ValueError:  # No overlap with this raster extent
            good = np.array([], dtype=float)
        counts.append(int(good.size))
        means.append(round(float(good.mean()), 4) if good.size else np.nan)
    result = zones.copy()
    result["mean_ndvi"] = means
    result["valid_ndvi_px"] = counts
    return result
