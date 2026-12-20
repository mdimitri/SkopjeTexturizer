import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from tools.novo_lighting import verify, tower_asset


class SurveyLighting(unittest.TestCase):
    def test_only_unlit_geometry_can_omit_channels(self):
        def boxes(tag):
            return [[0, 0, 0, 1, 2, 3, "#888888", tag]]
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "shell.glb"
            for tag in ("wall", "pane", "light"):
                asset = tower_asset.export(path, boxes(tag))
                raw = path.read_bytes()
                info = verify(raw, dict(asset=asset, boxes=boxes(tag)))
                self.assertEqual(info["count"], int(tag != "wall"))
                with self.assertRaises(AssertionError):
                    verify(raw, dict(asset=asset, boxes=boxes("pane" if tag == "wall" else "wall")))
