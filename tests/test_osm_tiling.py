import math
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from backend import osm_client
from backend.geometry import LocalProjection


class _Response:
    content = b"<osm></osm>"

    def raise_for_status(self):
        pass

    def json(self):
        return {"elements": []}


class _CachedTileClient:
    requests = []

    def __init__(self, **_kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def get(self, _url, params=None, **_kwargs):
        self.requests.append(params["bbox"])
        return _Response()

    async def post(self, *_args, **_kwargs):
        raise AssertionError("Overpass fallback should not be needed")


class OsmTilingTest(unittest.IsolatedAsyncioTestCase):
    def _large_bounds(self):
        lat, lon, side_m = 42.0, 21.43, 11000.0
        half_lat = side_m / 111320 / 2
        half_lon = side_m / (111320 * math.cos(math.radians(lat))) / 2
        return lat-half_lat, lon-half_lon, lat+half_lat, lon+half_lon

    def test_large_bounds_tile_deterministically_with_small_overlap(self):
        bounds = self._large_bounds()
        tiles = osm_client._tile_region_bounds(bounds)
        self.assertEqual(tiles, osm_client._tile_region_bounds(bounds))
        self.assertGreater(len(tiles), 25)
        for south, west, north, east in tiles:
            lat_span_m = (north - south) * 111320
            lon_span_m = (east - west) * 111320 * math.cos(math.radians((south + north) / 2))
            self.assertLessEqual(lat_span_m, 1832)
            self.assertLessEqual(lon_span_m, 1832)

    async def test_tiled_download_reuses_tile_cache(self):
        _CachedTileClient.requests = []
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(osm_client, "OSM_CACHE_DIR", Path(temp_dir)), \
                 patch.object(osm_client.httpx, "AsyncClient", _CachedTileClient):
                seen_batches = []

                async def receive(buildings):
                    seen_batches.append(buildings)

                first = await osm_client.fetch_osm_buildings_in_bounds(
                    self._large_bounds(), LocalProjection(42.0, 21.43), incremental_cb=receive,
                )
                requested = len(_CachedTileClient.requests)
                second = await osm_client.fetch_osm_buildings_in_bounds(
                    self._large_bounds(), LocalProjection(42.0, 21.43), incremental_cb=receive,
                )
                third = await osm_client.fetch_osm_buildings_in_bounds(
                    self._large_bounds(), LocalProjection(42.0, 21.43), force_refresh=True,
                )
        self.assertGreater(requested, 25)
        self.assertEqual(len(_CachedTileClient.requests), requested * 2)
        self.assertEqual(first, second)
        self.assertEqual(first, third)
        self.assertEqual(first.tile_count, requested)
        self.assertEqual(first.completed_tiles, requested)
        self.assertFalse(seen_batches)

    async def test_large_tiled_download_streams_all_available_buildings(self):
        _CachedTileClient.requests = []
        parsed_tile = iter(range(1000))

        def fake_parse(_data, _projection):
            tile_id = next(parsed_tile)
            return [
                SimpleNamespace(
                    id=f"{tile_id}-{i}",
                    centroid_local=[float(i % 10), float(i // 10)],
                    footprint_local=[[0, 0], [1, 0], [1, 1], [0, 1]],
                    footprint_latlon=[],
                )
                for i in range(60)
            ]

        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(osm_client, "OSM_CACHE_DIR", Path(temp_dir)), \
                 patch.object(osm_client.httpx, "AsyncClient", _CachedTileClient), \
                 patch.object(osm_client, "parse_overpass_buildings", fake_parse):
                streamed = []

                async def receive(buildings):
                    streamed.extend(buildings)

                result = await osm_client.fetch_osm_buildings_in_bounds(
                    self._large_bounds(), LocalProjection(42.0, 21.43), incremental_cb=receive,
                )
        self.assertEqual(len(result), 60 * result.completed_tiles)
        self.assertEqual(len(streamed), len(result))
        self.assertEqual(result.source_count, len(result))
        self.assertEqual(result.completed_tiles, result.tile_count)


if __name__ == "__main__":
    unittest.main()
