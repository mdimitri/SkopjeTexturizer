import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from backend import osm_roads
from backend.geometry import LocalProjection

PROJ = LocalProjection(42.0, 21.4)


def way(way_id, points, **tags):
    geometry = [dict(zip(("lat", "lon"), PROJ.to_latlon(x, z))) for x, z in points]
    return {"type": "way", "id": way_id, "tags": tags, "geometry": geometry}


class OsmRoadsTest(unittest.IsolatedAsyncioTestCase):
    extent = (-100, -100, 100, 100)

    def test_roads_are_classified_and_cut_to_the_extent(self):
        roads = osm_roads.parse_roads([
            way(1, [(-300, 10), (300, 10)], highway="tertiary", name="Main"),
            way(2, [(0, 0), (0, 50)], highway="footway"),
            way(3, [(500, 500), (600, 600)], highway="residential"),
            way(4, [(0, 0), (9, 0), (9, 9), (0, 0)], highway="pedestrian", area="yes"),
            way(5, [(0, 0), (9, 0)], highway="proposed"),
            way(6, [(-50, 0), (-50, 200), (50, 200), (50, 0)], highway="service"),
        ], PROJ, self.extent)
        self.assertEqual([(r["osm_id"], r["class"]) for r in roads], [("way/1", "major"), ("way/2", "path"), ("way/6", "service")])
        self.assertEqual(roads[0]["lines"], [[[-100, 10], [100, 10]]])
        self.assertEqual(len(roads[2]["lines"]), 2)  # leaves the area and comes back

    async def test_falls_through_failed_servers_then_reuses_the_file(self):
        calls = []

        def respond(request):
            calls.append(request.url.host)
            if len(calls) == 1:
                return httpx.Response(502)
            return httpx.Response(200, json={"elements": [way(1, [(0, 0), (9, 0)], highway="service")]})

        real = httpx.AsyncClient
        client = lambda **kw: real(transport=httpx.MockTransport(respond))
        with tempfile.TemporaryDirectory() as tmp, patch.object(osm_roads, "OSM_CACHE_DIR", Path(tmp)), \
                patch.object(osm_roads.httpx, "AsyncClient", client):
            first = await osm_roads.fetch_roads((41.9, 21.3, 42.0, 21.4))
            self.assertEqual(await osm_roads.fetch_roads((41.9, 21.3, 42.0, 21.4)), first)
            self.assertEqual(len(list(Path(tmp).iterdir())), 1)
        self.assertEqual(len(calls), 2)

    async def test_failure_is_not_cached(self):
        real = httpx.AsyncClient
        client = lambda **kw: real(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"elements": [], "remark": "timeout"})))
        with tempfile.TemporaryDirectory() as tmp, patch.object(osm_roads, "OSM_CACHE_DIR", Path(tmp)), \
                patch.object(osm_roads.httpx, "AsyncClient", client):
            with self.assertRaises(RuntimeError):
                await osm_roads.fetch_roads((41.9, 21.3, 42.0, 21.4))
            self.assertEqual(list(Path(tmp).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
