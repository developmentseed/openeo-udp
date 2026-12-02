"""
Unit tests for OpenEO UDP parameter management and widgets.

This test suite covers:
- ParameterManager functionality
- Widget creation and behavior
- Endpoint configuration loading
- Parameter validation
"""

import os
import tempfile
from unittest.mock import Mock, patch

import pytest
from openeo.api.process import Parameter

# Import the modules to test
from openeo_portable import ParameterManager
from openeo_portable.collections import (
    UnsupportedBandError,
    UnsupportedCollectionError,
)
from openeo_portable.endpoints import get_all_endpoints


@pytest.fixture
def sample_params_content():
    """Sample parameter file content for testing."""
    return """
from openeo.api.process import Parameter

def get_parameters():
    return {
        'venice_lagoon': {
            'location_name': 'Venice Lagoon',
            'bounding_box': Parameter('bounding_box', description='Spatial extent for Venice Lagoon', default={'west': 12.0, 'south': 45.3, 'east': 12.6, 'north': 45.6}),
            'time': Parameter('time', description='Temporal range for data acquisition', default=['2023-06-01', '2023-06-30']),
            'bands': Parameter('bands', description='Sentinel-2 bands for analysis', default=['b02', 'b03', 'b04', 'b05', 'b08', 'b8a', 'b11']),
            'collection': Parameter('collection', description='Data collection identifier', default='sentinel-2-l2a'),
            'cloud_cover': Parameter('cloud_cover', description='Maximum cloud cover percentage', default=30),
        },
        'lake_victoria': {
            'location_name': 'Lake Victoria',
            'bounding_box': Parameter('bounding_box', description='Spatial extent for Lake Victoria', default={'west': 31.5, 'south': -3.0, 'east': 34.5, 'north': 0.5}),
            'time': Parameter('time', description='Temporal range for data acquisition', default=['2023-07-01', '2023-07-31']),
            'bands': Parameter('bands', description='Sentinel-2 bands for analysis', default=['b02', 'b03', 'b04', 'b05', 'b08', 'b8a', 'b11']),
            'collection': Parameter('collection', description='Data collection identifier', default='sentinel-2-l2a'),
            'cloud_cover': Parameter('cloud_cover', description='Maximum cloud cover percentage', default=20),
        }
    }
"""


@pytest.fixture
def temp_params_file(sample_params_content):
    """Create a temporary params file for testing."""
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(sample_params_content)
        params_file = f.name

    yield params_file

    # Cleanup
    if os.path.exists(params_file):
        os.unlink(params_file)


class TestParameterManager:
    """Test cases for ParameterManager class."""

    def test_parameter_manager_initialization(self, temp_params_file):
        """Test ParameterManager can be initialized with a valid params file."""
        manager = ParameterManager(temp_params_file)
        assert str(manager.param_file) == temp_params_file
        assert hasattr(manager, "list_parameter_sets")

    def test_parameter_manager_missing_file(self):
        """Test ParameterManager handles missing file gracefully."""
        with pytest.raises(FileNotFoundError):
            ParameterManager("nonexistent_file.py")

    def test_list_parameter_sets(self, temp_params_file):
        """Test listing available parameter sets."""
        manager = ParameterManager(temp_params_file)
        sets = manager.list_parameter_sets()
        assert "venice_lagoon" in sets
        assert "lake_victoria" in sets
        assert len(sets) == 2

    def test_get_parameter_set(self, temp_params_file):
        """Test getting a specific parameter set."""
        manager = ParameterManager(temp_params_file)
        params = manager.get_parameter_set("venice_lagoon")
        assert params["location_name"] == "Venice Lagoon"
        assert hasattr(params["bounding_box"], "default")
        assert params["bounding_box"].default["west"] == 12.0

    def test_use_parameter_set(self, temp_params_file):
        """Test switching to a different parameter set."""
        manager = ParameterManager(temp_params_file)

        # Switch to lake_victoria
        manager.use_parameter_set("lake_victoria")
        params = manager.get_parameter_set()
        assert params["location_name"] == "Lake Victoria"

        # Switch to venice_lagoon
        manager.use_parameter_set("venice_lagoon")
        params = manager.get_parameter_set()
        assert params["location_name"] == "Venice Lagoon"

    def test_get_parameter(self, temp_params_file):
        """Test getting a specific parameter from the current set."""
        manager = ParameterManager(temp_params_file)
        manager.use_parameter_set("venice_lagoon")

        bbox = manager.get_parameter("bounding_box")
        assert hasattr(bbox, "default")
        assert bbox.default == {
            "west": 12.0,
            "south": 45.3,
            "east": 12.6,
            "north": 45.6,
        }

        time_param = manager.get_parameter("time")
        assert hasattr(time_param, "default")
        assert time_param.default == ["2023-06-01", "2023-06-30"]

    def test_parameter_set_not_found(self, temp_params_file):
        """Test handling of non-existent parameter set."""
        manager = ParameterManager(temp_params_file)

        with pytest.raises(ValueError):
            manager.use_parameter_set("nonexistent_set")

    def test_parameter_not_found(self, temp_params_file):
        """Test handling of non-existent parameter."""
        manager = ParameterManager(temp_params_file)
        manager.use_parameter_set("venice_lagoon")

        with pytest.raises(ValueError):
            manager.get_parameter("nonexistent_parameter")


class TestEndpointConfiguration:
    """Test cases for Python-based endpoint configuration loading."""

    def test_get_all_endpoints(self):
        """Test loading endpoint configuration from Python modules."""
        all_endpoints = get_all_endpoints()

        # Should have at least our three configured endpoints
        assert "eopf_explorer" in all_endpoints
        assert "copernicus_dataspace" in all_endpoints
        assert "copernicus_federation" in all_endpoints
        assert "openeo_titiler" in all_endpoints

        # Check structure of endpoint config
        for config in all_endpoints.values():
            assert "url" in config
            assert "collection_id" in config
            assert "reflectance_scale" in config

    def test_endpoint_config_structure(self):
        """Test that endpoint configurations have the expected structure."""
        all_endpoints = get_all_endpoints()

        # Test EOPF Explorer endpoint specifically
        explorer_config = all_endpoints.get("eopf_explorer")
        assert explorer_config is not None
        assert (
            explorer_config["url"] == "https://api.explorer.eopf.copernicus.eu/openeo"
        )
        assert explorer_config["collection_id"] == "sentinel-2-l2a"

        # Test Copernicus Data Space endpoint
        cdse_config = all_endpoints.get("copernicus_dataspace")
        assert cdse_config is not None
        assert "dataspace.copernicus.eu" in cdse_config["url"]
        assert cdse_config["collection_id"] == "SENTINEL2_L2A"


class TestParameterManagerMethods:
    """Test cases for ParameterManager widget and helper methods."""

    @pytest.fixture
    def mock_param_manager(self, temp_params_file):
        """Create a real ParameterManager for testing."""
        return ParameterManager(temp_params_file)

    def test_print_options(self, mock_param_manager, capsys):
        """Test print_options helper method."""
        mock_param_manager.print_options("Test Algorithm")

        # Capture printed output
        captured = capsys.readouterr()
        output = captured.out

        # Should contain algorithm name and parameter sets
        assert "Test Algorithm" in output
        assert "venice_lagoon" in output
        assert "lake_victoria" in output
        assert "Available parameter sets" in output

    def test_interactive_parameter_selection_creation(self, mock_param_manager):
        """Test that interactive parameter selection creates widgets properly."""
        result = mock_param_manager.interactive_parameter_selection()

        # Should return a callable function
        assert callable(result)

    @patch("openeo.connect")
    def test_quick_connect_success(self, mock_connect, mock_param_manager):
        """Test successful quick connection."""
        # Mock successful connection
        mock_connection = Mock()
        mock_connect.return_value = mock_connection
        mock_connection.authenticate_oidc_authorization_code = Mock()

        connection, params = mock_param_manager.quick_connect(
            param_set="venice_lagoon", endpoint="eopf_explorer", silent=True
        )

        assert connection == mock_connection
        assert "location_name" in params
        assert params["location_name"] == "Venice Lagoon"

    @patch("openeo_portable.endpoints.get_endpoint_connection")
    def test_quick_connect_with_defaults(self, mock_get_connection, mock_param_manager):
        """Test quick connection with default parameters."""
        mock_connection = Mock()
        mock_get_connection.return_value = mock_connection

        connection, params = mock_param_manager.quick_connect(silent=True)

        assert connection == mock_connection
        # Should use first available parameter set
        assert params["location_name"] in ["Venice Lagoon", "Lake Victoria"]
        mock_get_connection.assert_called_once()

    @patch("openeo_portable.endpoints.get_endpoint_connection")
    def test_quick_connect_failure(self, mock_get_connection, mock_param_manager):
        """Test quick connection failure handling."""
        # Mock connection failure
        mock_get_connection.side_effect = Exception("Connection failed")

        with pytest.raises(Exception, match="Connection failed"):
            mock_param_manager.quick_connect(silent=True)


class TestParameterValidation:
    """Test cases for parameter validation."""

    def test_parameter_object_validation(self):
        """Test that Parameter objects are created correctly."""
        bbox_param = Parameter(
            "bounding_box",
            description="Test bounding box parameter",
            default={"west": 12.0, "south": 45.3, "east": 12.6, "north": 45.6},
        )

        assert bbox_param.name == "bounding_box"
        assert isinstance(bbox_param.default, dict)
        assert "west" in bbox_param.default
        assert "south" in bbox_param.default
        assert "east" in bbox_param.default
        assert "north" in bbox_param.default

    def test_parameter_set_structure(self, temp_params_file):
        """Test that parameter sets have the expected structure."""
        manager = ParameterManager(temp_params_file)
        param_set = manager.get_parameter_set("venice_lagoon")

        expected_keys = [
            "location_name",
            "bounding_box",
            "time",
            "bands",
            "collection",
            "cloud_cover",
        ]

        for key in expected_keys:
            assert key in param_set

            if key != "location_name":
                # All parameters except location_name should be Parameter objects
                assert hasattr(param_set[key], "default")


class TestParameterMapping:
    """Test cases for endpoint parameter mapping."""

    def test_eopf_explorer_mapping(self, temp_params_file):
        """Test parameter mapping for EOPF Explorer endpoint."""
        param_manager = ParameterManager(temp_params_file)
        param_manager.use_parameter_set("venice_lagoon")
        raw_params = param_manager.get_parameter_set()

        # Apply EOPF Explorer mapping
        mapped_params = param_manager.apply_endpoint_mapping(
            raw_params, "eopf_explorer"
        )

        # Check collection mapping
        assert mapped_params["collection"].default == "sentinel-2-l2a"

        # Check band mapping (should have reflectance prefix and lowercase)
        expected_bands = [
            "reflectance|b02",
            "reflectance|b03",
            "reflectance|b04",
            "reflectance|b05",
            "reflectance|b08",
            "reflectance|b8a",
            "reflectance|b11",
        ]
        assert mapped_params["bands"].default == expected_bands

    def test_copernicus_dataspace_mapping(self, temp_params_file):
        """Test parameter mapping for Copernicus Data Space endpoint."""
        param_manager = ParameterManager(temp_params_file)
        param_manager.use_parameter_set("venice_lagoon")
        raw_params = param_manager.get_parameter_set()

        # Apply CDSE mapping
        mapped_params = param_manager.apply_endpoint_mapping(
            raw_params, "copernicus_dataspace"
        )

        # Check collection mapping (should map to native SENTINEL2_L2A)
        assert mapped_params["collection"].default == "SENTINEL2_L2A"

        # CDSE serves Sentinel-2 with uppercase B-numbers.
        assert mapped_params["bands"].default == [
            "B02",
            "B03",
            "B04",
            "B05",
            "B08",
            "B8A",
            "B11",
        ]

    def test_copernicus_federation_mapping(self, temp_params_file):
        """Test parameter mapping for the CDSE openEO federation endpoint."""
        param_manager = ParameterManager(temp_params_file)
        param_manager.use_parameter_set("venice_lagoon")
        raw_params = param_manager.get_parameter_set()

        mapped = param_manager.apply_endpoint_mapping(
            raw_params, "copernicus_federation"
        )

        assert mapped["collection"].default == "SENTINEL2_L2A"
        assert mapped["bands"].default == [
            "B02",
            "B03",
            "B04",
            "B05",
            "B08",
            "B8A",
            "B11",
        ]
        assert mapped["reflectance_scale"] == 10000.0
        assert mapped["bands_dimension"] == "bands"
        assert mapped["time_dimension"] == "t"

    @pytest.mark.parametrize(
        "endpoint", ["copernicus_dataspace", "copernicus_federation"]
    )
    def test_cdse_l2a_has_no_b10(self, temp_params_file, endpoint):
        """L2A has no B10 on CDSE or the federation; L1C does."""
        param_manager = ParameterManager(temp_params_file)
        l2a = {
            "collection": Parameter.string(
                "collection", description="collection", default="sentinel-2-l2a"
            ),
            "bands": Parameter.array("bands", description="bands", default=["b10"]),
        }
        with pytest.raises(UnsupportedBandError):
            param_manager.apply_endpoint_mapping(l2a, endpoint)

        l1c = {
            "collection": Parameter.string(
                "collection", description="collection", default="sentinel-2-l1c"
            ),
            "bands": Parameter.array("bands", description="bands", default=["b10"]),
        }
        mapped = param_manager.apply_endpoint_mapping(l1c, endpoint)
        assert mapped["bands"].default == ["B10"]

    def test_openeo_titiler_mapping(self, temp_params_file):
        """Test parameter mapping for Development Seed endpoint."""
        param_manager = ParameterManager(temp_params_file)
        param_manager.use_parameter_set("venice_lagoon")
        raw_params = param_manager.get_parameter_set()

        # Apply DS development mapping
        mapped_params = param_manager.apply_endpoint_mapping(
            raw_params, "openeo_titiler"
        )

        # Check collection mapping
        assert mapped_params["collection"].default == "sentinel-2-l2a"

        # DS development maps each canonical band to a resolution-suffixed
        # native name (e.g. b02 -> B02_10m) via its COLLECTIONS table.
        expected_bands = [
            "B02_10m",
            "B03_10m",
            "B04_10m",
            "B05_20m",
            "B08_10m",
            "B8A_20m",
            "B11_20m",
        ]
        assert mapped_params["bands"].default == expected_bands

    def test_unknown_endpoint_mapping(self, temp_params_file):
        """Test parameter mapping for unknown endpoint uses default mapper."""
        param_manager = ParameterManager(temp_params_file)
        param_manager.use_parameter_set("venice_lagoon")
        raw_params = param_manager.get_parameter_set()

        # Apply mapping for unknown endpoint
        mapped_params = param_manager.apply_endpoint_mapping(
            raw_params, "unknown_endpoint"
        )

        # Should return original parameters unchanged
        assert mapped_params == raw_params

    def test_legacy_uppercase_collection_alias(self, temp_params_file):
        """Legacy uppercase collection ids still resolve via the alias map."""
        param_manager = ParameterManager(temp_params_file)
        params = {
            "collection": Parameter(
                "collection", description="c", default="SENTINEL2_L2A"
            ),
            "bands": Parameter("bands", description="b", default=["b04"]),
        }
        mapped = param_manager.apply_endpoint_mapping(params, "openeo_titiler")
        assert mapped["collection"].default == "sentinel-2-l2a"
        assert mapped["bands"].default == ["B04_10m"]

    def test_sentinel1_mapping(self, temp_params_file):
        """Sentinel-1 GRD canonical ids map to native collection + bands."""
        param_manager = ParameterManager(temp_params_file)
        params = {
            "collection": Parameter(
                "collection", description="c", default="sentinel-1-grd"
            ),
            "bands": Parameter("bands", description="b", default=["vh", "vv"]),
        }

        ds = param_manager.apply_endpoint_mapping(params, "openeo_titiler")
        assert ds["collection"].default == "sentinel-1-grd"
        assert ds["bands"].default == ["vh", "vv"]

        cdse = param_manager.apply_endpoint_mapping(params, "copernicus_dataspace")
        assert cdse["collection"].default == "SENTINEL1_GRD"
        assert cdse["bands"].default == ["VH", "VV"]

    def test_sentinel3_mapping(self, temp_params_file):
        """Sentinel-3 SLSTR and OLCI canonical ids map to native names on CDSE."""
        param_manager = ParameterManager(temp_params_file)

        slstr = param_manager.apply_endpoint_mapping(
            {
                "collection": Parameter(
                    "collection", description="c", default="sentinel-3-slstr"
                ),
                "bands": Parameter("bands", description="b", default=["s8", "s9"]),
            },
            "copernicus_dataspace",
        )
        assert slstr["collection"].default == "SENTINEL3_SLSTR"
        assert slstr["bands"].default == ["S8", "S9"]

        olci = param_manager.apply_endpoint_mapping(
            {
                "collection": Parameter(
                    "collection", description="c", default="sentinel-3-olci-l1b"
                ),
                "bands": Parameter(
                    "bands", description="b", default=["b06", "b08", "b17"]
                ),
            },
            "copernicus_dataspace",
        )
        assert olci["collection"].default == "SENTINEL3_OLCI_L1B"
        assert olci["bands"].default == ["B06", "B08", "B17"]

    def test_sentinel3_slstr_rejects_olci_bands(self, temp_params_file):
        """SLSTR and OLCI have disjoint band namespaces and must not cross-map."""
        param_manager = ParameterManager(temp_params_file)
        params = {
            "collection": Parameter(
                "collection", description="c", default="sentinel-3-slstr"
            ),
            "bands": Parameter("bands", description="b", default=["b08"]),
        }
        with pytest.raises(UnsupportedBandError):
            param_manager.apply_endpoint_mapping(params, "copernicus_dataspace")

    def test_sentinel2_l1c_mapping(self, temp_params_file):
        """Sentinel-2 L1C canonical ids map to native collection + bands."""
        param_manager = ParameterManager(temp_params_file)
        params = {
            "collection": Parameter(
                "collection", description="c", default="sentinel-2-l1c"
            ),
            "bands": Parameter(
                "bands", description="b", default=["b02", "b04", "b08", "b11"]
            ),
        }

        cdse = param_manager.apply_endpoint_mapping(params, "copernicus_dataspace")
        assert cdse["collection"].default == "SENTINEL2_L1C"
        assert cdse["bands"].default == ["B02", "B04", "B08", "B11"]

        # L1C on the DS backend has no resolution suffix, unlike its L2A.
        ds = param_manager.apply_endpoint_mapping(params, "openeo_titiler")
        assert ds["collection"].default == "sentinel-2-l1c"
        assert ds["bands"].default == ["B02", "B04", "B08", "B11"]

    def test_sentinel2_l1c_has_no_scl(self, temp_params_file):
        """L1C carries no scene classification layer, so `scl` must not map."""
        param_manager = ParameterManager(temp_params_file)
        params = {
            "collection": Parameter(
                "collection", description="c", default="sentinel-2-l1c"
            ),
            "bands": Parameter("bands", description="b", default=["scl"]),
        }
        with pytest.raises(UnsupportedBandError):
            param_manager.apply_endpoint_mapping(params, "copernicus_dataspace")

    def test_sentinel3_openeo_titiler_mapping(self, temp_params_file):
        """The DS backend serves the raw ESA products, with view/grid suffixes."""
        param_manager = ParameterManager(temp_params_file)

        slstr = param_manager.apply_endpoint_mapping(
            {
                "collection": Parameter(
                    "collection", description="c", default="sentinel-3-slstr"
                ),
                "bands": Parameter("bands", description="b", default=["s8", "s1"]),
            },
            "openeo_titiler",
        )
        assert slstr["collection"].default == "sentinel-3-sl-1-rbt-ntc"
        # Thermal is nadir brightness temperature; reflective is nadir radiance.
        assert slstr["bands"].default == ["S8_BT_in", "S1_radiance_an"]

        olci = param_manager.apply_endpoint_mapping(
            {
                "collection": Parameter(
                    "collection", description="c", default="sentinel-3-olci-l1b"
                ),
                "bands": Parameter(
                    "bands", description="b", default=["b06", "b08", "b17"]
                ),
            },
            "openeo_titiler",
        )
        assert olci["collection"].default == "sentinel-3-olci-1-efr-ntc"
        assert olci["bands"].default == [
            "Oa06_radianceData",
            "Oa08_radianceData",
            "Oa17_radianceData",
        ]

    def test_sentinel3_unmapped_endpoint_raises(self, temp_params_file):
        """Endpoints with no verified Sentinel-3 table raise rather than guessing."""
        param_manager = ParameterManager(temp_params_file)
        params = {
            "collection": Parameter(
                "collection", description="c", default="sentinel-3-slstr"
            ),
            "bands": Parameter("bands", description="b", default=["s8"]),
        }
        with pytest.raises(UnsupportedCollectionError):
            param_manager.apply_endpoint_mapping(params, "eopf_explorer")

    def test_sentinel2_l1c_unmapped_endpoint_raises(self, temp_params_file):
        """Endpoints with no verified L1C table raise rather than guessing."""
        param_manager = ParameterManager(temp_params_file)
        params = {
            "collection": Parameter(
                "collection", description="c", default="sentinel-2-l1c"
            ),
            "bands": Parameter("bands", description="b", default=["b04"]),
        }
        with pytest.raises(UnsupportedCollectionError):
            param_manager.apply_endpoint_mapping(params, "eopf_explorer")

    def test_unsupported_collection_raises(self, temp_params_file):
        """An unknown canonical collection raises rather than passing through."""
        param_manager = ParameterManager(temp_params_file)
        params = {
            "collection": Parameter(
                "collection", description="c", default="landsat-8-l2"
            ),
        }
        with pytest.raises(UnsupportedCollectionError):
            param_manager.apply_endpoint_mapping(params, "openeo_titiler")

    def test_unsupported_band_raises(self, temp_params_file):
        """A band absent from the collection's band map raises."""
        param_manager = ParameterManager(temp_params_file)
        params = {
            "collection": Parameter(
                "collection", description="c", default="sentinel-2-l2a"
            ),
            "bands": Parameter("bands", description="b", default=["b04", "b99"]),
        }
        with pytest.raises(UnsupportedBandError):
            param_manager.apply_endpoint_mapping(params, "openeo_titiler")

    def test_band_name_map_resolves_canonical_to_native(self, temp_params_file):
        """band_name_map zips canonical bands to their endpoint-native names."""
        param_manager = ParameterManager(temp_params_file)
        param_manager.use_parameter_set("venice_lagoon")
        raw_params = param_manager.get_parameter_set()

        mapped = param_manager.apply_endpoint_mapping(raw_params, "openeo_titiler")
        bands = param_manager.band_name_map(mapped)

        assert bands["b04"] == "B04_10m"
        assert bands["b8a"] == "B8A_20m"


class TestParameterResolution:
    """Test cases for resolve_parameters / resolve (graph parameter materialization)."""

    def test_resolve_parameters_substitutes_user_refs(self, temp_params_file):
        """A from_parameter ref whose name is in current_params is replaced by .default."""
        manager = ParameterManager(temp_params_file)
        current = manager.get_parameter_set("venice_lagoon")

        graph = {
            "loadcollection1": {
                "process_id": "load_collection",
                "arguments": {
                    "spatial_extent": {"from_parameter": "bounding_box"},
                    "temporal_extent": {"from_parameter": "time"},
                    "bands": ["B02"],
                },
            }
        }

        resolved = manager.resolve_parameters(graph, current)
        args = resolved["loadcollection1"]["arguments"]
        assert args["spatial_extent"] == current["bounding_box"].default
        assert args["temporal_extent"] == current["time"].default
        # Unchanged literal passes through.
        assert args["bands"] == ["B02"]

    def test_resolve_parameters_preserves_callback_refs(self, temp_params_file):
        """Placeholders like 'data'/'value'/'x' are NOT in current_params and must be preserved."""
        manager = ParameterManager(temp_params_file)
        current = manager.get_parameter_set("venice_lagoon")

        graph = {
            "n1": {
                "process_id": "apply_dimension",
                "arguments": {
                    "data": {"from_parameter": "data"},  # callback-scoped
                    "process": {
                        "process_graph": {
                            "n2": {
                                "process_id": "multiply",
                                "arguments": {
                                    "x": {"from_parameter": "x"},  # callback-scoped
                                    "y": {"from_parameter": "cloud_cover"},  # user
                                },
                                "result": True,
                            }
                        }
                    },
                },
            }
        }

        resolved = manager.resolve_parameters(graph, current)
        args = resolved["n1"]["arguments"]
        # Callback placeholders untouched.
        assert args["data"] == {"from_parameter": "data"}
        inner = args["process"]["process_graph"]["n2"]["arguments"]
        assert inner["x"] == {"from_parameter": "x"}
        # User ref substituted even inside nested child process graphs.
        assert inner["y"] == current["cloud_cover"].default

    def test_resolve_parameters_defaults_to_current_set(self, temp_params_file):
        """When current_params is None, the method uses the manager's active set."""
        manager = ParameterManager(temp_params_file)
        manager.use_parameter_set("lake_victoria")

        graph = {
            "n1": {
                "process_id": "noop",
                "arguments": {"bbox": {"from_parameter": "bounding_box"}},
            }
        }

        resolved = manager.resolve_parameters(graph)  # no current_params
        expected = manager.get_parameter_set("lake_victoria")["bounding_box"].default
        assert resolved["n1"]["arguments"]["bbox"] == expected

    def test_resolve_parameters_handles_plain_scalars(self, temp_params_file):
        """Non-Parameter values in current_params (e.g. reflectance_scale) must also be substitutable."""
        manager = ParameterManager(temp_params_file)
        current = {"reflectance_scale": 10000.0}  # plain scalar, no .default

        graph = {
            "n1": {
                "process_id": "divide",
                "arguments": {"x": 1, "y": {"from_parameter": "reflectance_scale"}},
            }
        }
        resolved = manager.resolve_parameters(graph, current)
        assert resolved["n1"]["arguments"]["y"] == 10000.0

    def test_resolve_returns_cube_from_flat_graph(self, temp_params_file):
        """resolve(datacube) calls datacube_from_flat_graph with a parameter-free graph."""
        manager = ParameterManager(temp_params_file)
        current = manager.get_parameter_set("venice_lagoon")

        mock_cube = Mock()
        mock_cube.flat_graph.return_value = {
            "n1": {
                "process_id": "load_collection",
                "arguments": {"spatial_extent": {"from_parameter": "bounding_box"}},
            }
        }
        returned_cube = Mock()
        mock_cube.connection.datacube_from_flat_graph.return_value = returned_cube

        result = manager.resolve(mock_cube, current)

        mock_cube.flat_graph.assert_called_once()
        mock_cube.connection.datacube_from_flat_graph.assert_called_once()
        passed_graph = mock_cube.connection.datacube_from_flat_graph.call_args[0][0]
        assert (
            passed_graph["n1"]["arguments"]["spatial_extent"]
            == current["bounding_box"].default
        )
        assert result is returned_cube


class TestIntegration:
    """Integration tests for the complete workflow."""

    @patch("openeo_portable.endpoints.get_endpoint_connection")
    def test_complete_workflow_simulation(self, mock_get_connection, temp_params_file):
        """Test a complete workflow from parameter loading to connection."""
        # Mock external dependencies
        mock_connection = Mock()
        mock_get_connection.return_value = mock_connection

        # Test complete workflow
        param_manager = ParameterManager(temp_params_file)

        # Test parameter loading
        sets = param_manager.list_parameter_sets()
        assert "venice_lagoon" in sets

        # Test parameter set selection
        param_manager.use_parameter_set("venice_lagoon")
        params = param_manager.get_parameter_set()
        assert params["location_name"] == "Venice Lagoon"

        # Test individual parameter access
        bbox = param_manager.get_parameter("bounding_box")
        assert bbox.default["west"] == 12.0

        # Test quick connect
        connection, current_params = param_manager.quick_connect(
            param_set="venice_lagoon", endpoint="eopf_explorer", silent=True
        )

        assert connection == mock_connection
        assert current_params["location_name"] == "Venice Lagoon"


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v"])
