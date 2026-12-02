# License: CC-BY-SA-4.0
# Origin: Converted from Sentinel Hub evalscript
# Original evalscript: https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/fire_boundary/
# Source: Sentinel Hub Custom Scripts (CC-BY-SA-4.0)
# Conversion: Development Seed (openEO-UDP project)
"""Parameter definitions for Fire Boundary notebook.

This file defines parameter sets that can be used with the fire boundary algorithm.
"""

from openeo.api.process import Parameter


def get_parameters():
    """Return available parameter sets for the fire boundary algorithm.

    Returns:
        Dictionary mapping parameter set names to parameter dictionaries.
        Each parameter set includes:
        - location_name: Human-readable location identifier
        - bounding_box: Spatial extent as Parameter object
        - time: Temporal range as Parameter object
        - bands: Required Sentinel-2 bands as Parameter object
        - collection: Data collection identifier as Parameter object
        - cloud_cover: Maximum cloud cover percentage as Parameter object
    """

    # Bands required for the fire boundary algorithm:
    # B11 (SWIR 1), B12 (SWIR 2)
    fire_boundary_bands = ["B11", "B12"]

    parameter_sets = {
        "melbourne_fire": {
            "location_name": "Melbourne, Australia",
            "bounding_box": Parameter(
                "bounding_box",
                description="Spatial extent for Melbourne fire area",
                schema={"type": "object", "subtype": "bounding-box"},
                default={
                    "west": 146.55,
                    "south": -37.79,
                    "east": 146.90,
                    "north": -37.55,
                },
            ),
            "time": Parameter(
                "time",
                description="Temporal range for data acquisition",
                schema={"type": "array", "subtype": "temporal-interval"},
                default=["2019-03-04", "2019-03-07"],
            ),
            "bands": Parameter(
                "bands",
                description="Sentinel-2 bands required for fire boundary calculation",
                default=fire_boundary_bands,
            ),
            "collection": Parameter(
                "collection",
                description="Data collection identifier",
                default="SENTINEL2_L2A",
            ),
            "cloud_cover": Parameter(
                "cloud_cover",
                description="Maximum cloud cover percentage",
                schema={"type": "number"},
                default=30,
            ),
        },
        "california_wildfire": {
            "location_name": "California Wildfire, USA",
            "bounding_box": Parameter(
                "bounding_box",
                description="Spatial extent for California wildfire area",
                schema={"type": "object", "subtype": "bounding-box"},
                default={"west": -120.5, "south": 36.0, "east": -119.5, "north": 37.0},
            ),
            "time": Parameter(
                "time",
                description="Temporal range for data acquisition",
                schema={"type": "array", "subtype": "temporal-interval"},
                default=["2020-09-01", "2020-09-15"],
            ),
            "bands": Parameter(
                "bands",
                description="Sentinel-2 bands required for fire boundary calculation",
                default=fire_boundary_bands,
            ),
            "collection": Parameter(
                "collection",
                description="Data collection identifier",
                default="SENTINEL2_L2A",
            ),
            "cloud_cover": Parameter(
                "cloud_cover",
                description="Maximum cloud cover percentage",
                schema={"type": "number"},
                default=20,
            ),
        },
        "australia_bushfire": {
            "location_name": "Australia Bushfire",
            "bounding_box": Parameter(
                "bounding_box",
                description="Spatial extent for Australia bushfire area",
                schema={"type": "object", "subtype": "bounding-box"},
                default={"west": 149.0, "south": -37.0, "east": 150.0, "north": -36.0},
            ),
            "time": Parameter(
                "time",
                description="Temporal range for data acquisition",
                schema={"type": "array", "subtype": "temporal-interval"},
                default=["2019-12-01", "2019-12-15"],
            ),
            "bands": Parameter(
                "bands",
                description="Sentinel-2 bands required for fire boundary calculation",
                default=fire_boundary_bands,
            ),
            "collection": Parameter(
                "collection",
                description="Data collection identifier",
                default="SENTINEL2_L2A",
            ),
            "cloud_cover": Parameter(
                "cloud_cover",
                description="Maximum cloud cover percentage",
                schema={"type": "number"},
                default=25,
            ),
        },
    }

    return parameter_sets
