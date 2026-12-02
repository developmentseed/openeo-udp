"""Endpoint configuration for the Copernicus Data Space openEO federation.

This module contains both connection configuration and the canonical->native
collection/band mapping table for the CDSE openEO federation (openEOfed), which
aggregates CDSE and other openEO backends behind one API. It currently serves the
CDSE collections under the same ids and band names, but the table is declared
here explicitly so the federation can diverge from ``copernicus_dataspace``
without affecting it. The actual mapping logic lives in
:func:`openeo_portable.collections.make_mapper`.
"""

import openeo

from openeo_portable.collections import Collection, make_mapper

# Endpoint configuration
ENDPOINT_CONFIG = {
    "name": "Copernicus Data Space - openEO Federation",
    "url": "https://openeofed.dataspace.copernicus.eu/",
    "auth_method": "oidc",
    "collection_id": "SENTINEL2_L2A",
    "reflectance_scale": 10000.0,
    "bands_dimension": "bands",
    "time_dimension": "t",
    "description": "Federated CDSE endpoint aggregating multiple openEO backends",
    "capabilities": [
        "load_collection",
        "apply_dimension",
        "save_result",
        "batch_processing",
    ],
    "cloud_cover_filter": True,
    "max_area_km2": 50000,
    "enabled": True,
}

# Canonical (lowercase STAC-style) -> federation-native collection ids and band
# names. Verified against the live collection metadata on 2026-12-02.
# fmt: off
COLLECTIONS = {
    # L2A has no B10 (cirrus): the band is dropped by atmospheric correction and
    # is not in the federation's SENTINEL2_L2A band list, so it is left unmapped.
    Collection.SENTINEL2_L2A: {
        "collection_id": "SENTINEL2_L2A",
        "bands": {
            "b01": "B01", "b02": "B02", "b03": "B03", "b04": "B04",
            "b05": "B05", "b06": "B06", "b07": "B07", "b08": "B08",
            "b8a": "B8A", "b09": "B09", "b11": "B11", "b12": "B12",
            "scl": "SCL",
            # Viewing-/sun-angle metadata bands (served under their original names).
            "viewzenithmean": "viewZenithMean",
            "viewazimuthmean": "viewAzimuthMean",
            "sunzenithangles": "sunZenithAngles",
            "sunazimuthangles": "sunAzimuthAngles",
        },
    },
    # Top-of-atmosphere L1C: same uppercase band names as L2A, plus B10, minus SCL.
    Collection.SENTINEL2_L1C: {
        "collection_id": "SENTINEL2_L1C",
        "bands": {
            "b01": "B01", "b02": "B02", "b03": "B03", "b04": "B04",
            "b05": "B05", "b06": "B06", "b07": "B07", "b08": "B08",
            "b8a": "B8A", "b09": "B09", "b10": "B10", "b11": "B11",
            "b12": "B12",
            "viewzenithmean": "viewZenithMean",
            "viewazimuthmean": "viewAzimuthMean",
            "sunzenithangles": "sunZenithAngles",
            "sunazimuthangles": "sunAzimuthAngles",
        },
    },
    Collection.SENTINEL1_GRD: {
        "collection_id": "SENTINEL1_GRD",
        "bands": {"vh": "VH", "vv": "VV"},
    },
    # Sentinel-3 SLSTR. s7-s9/f1/f2 are brightness temperature in KELVIN, not
    # reflectance — do not apply reflectance_scale to them.
    Collection.SENTINEL3_SLSTR: {
        "collection_id": "SENTINEL3_SLSTR",
        "bands": {
            "s1": "S1", "s2": "S2", "s3": "S3", "s4": "S4", "s5": "S5",
            "s6": "S6", "s7": "S7", "s8": "S8", "s9": "S9",
            "f1": "F1", "f2": "F2",
        },
    },
    # Sentinel-3 OLCI L1B, delivered as 0-1 reflectance (not 0-10000).
    Collection.SENTINEL3_OLCI_L1B: {
        "collection_id": "SENTINEL3_OLCI_L1B",
        "bands": {f"b{i:02d}": f"B{i:02d}" for i in range(1, 22)},
    },
    # Sentinel-5P L2 (TROPOMI atmospheric products). IMPORTANT: the
    # SENTINEL_5P_L2 collection "only supports loading one band at a time" --
    # request exactly one canonical band per `load_collection` call.
    Collection.SENTINEL5P_L2: {
        "collection_id": "SENTINEL_5P_L2",
        "bands": {
            "co": "CO", "hcho": "HCHO", "no2": "NO2", "o3": "O3",
            "so2": "SO2", "ch4": "CH4",
            "aer_ai_340_380": "AER_AI_340_380",
            "aer_ai_354_388": "AER_AI_354_388",
            "cloud_base_pressure": "CLOUD_BASE_PRESSURE",
            "cloud_top_pressure": "CLOUD_TOP_PRESSURE",
            "cloud_base_height": "CLOUD_BASE_HEIGHT",
            "cloud_top_height": "CLOUD_TOP_HEIGHT",
            "cloud_optical_thickness": "CLOUD_OPTICAL_THICKNESS",
            "cloud_fraction": "CLOUD_FRACTION",
            "datamask": "dataMask",
        },
    },
}
# fmt: on

map_parameters = make_mapper(ENDPOINT_CONFIG, COLLECTIONS)


def get_connection():
    """Create connection to the Copernicus Data Space openEO federation.

    Returns:
        Authenticated OpenEO connection
    """
    connection = openeo.connect(ENDPOINT_CONFIG["url"])

    # The federation uses the same CDSE identity provider (OIDC)
    connection.authenticate_oidc()

    return connection
