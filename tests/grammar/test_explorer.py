"""The data behind the explorer page."""
import json
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.grammar.api import router


class ExplorerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = FastAPI()
        app.include_router(router)
        cls.client = TestClient(app)
        cls.data = cls.client.get("/api/grammar/library").json()

    def test_the_library_is_part_of_the_app(self):
        from backend.main import app
        client = TestClient(app)
        self.assertEqual(client.get("/api/grammar/preview", params={"type": "mosque"}).status_code, 200)
        page = client.get("/").text
        self.assertIn('id="btn-library"', page)
        for path in ("panel.js", "explorer.html", "explorer.js", "stage.js"):
            self.assertEqual(client.get(f"/static/grammar/{path}").status_code, 200, path)

    def test_library_is_complete_and_its_links_exist(self):
        data = self.data
        self.assertEqual([len(data[k]) for k in ("types", "changes", "surroundings", "operations")], [2341, 1042, 1120, 150])
        types = {t["id"] for t in data["types"]}
        for name, part in data["parts"].items():
            self.assertLessEqual(set(part.get("used", [])), types, name)
        for options in data["choices"].values():
            self.assertLessEqual({o["type"] for o in options}, set(data["parts"]))

    def test_every_type_can_be_shown_with_changes_and_surroundings(self):
        for entry in self.data["types"]:
            reply = self.client.get("/api/grammar/preview", params={"type": entry["id"], "changes": 2, "around": True, "seed": 1})
            with self.subTest(entry["id"]):
                self.assertEqual(reply.status_code, 200)
                buildings = json.loads(reply.content)["buildings"]
                self.assertTrue(buildings and all(f["pieces"] for b in buildings for f in b["facades"]))

    def test_unusual_sizes_and_unknown_types(self):
        for name in ("blue_metal_crown_tower", "detached_family_house", "mosque", "glass_office_cube"):
            for levels, width, depth in ((1, 4, 4), (30, 140, 80), (3, 5, 60)):
                params = {"type": name, "levels": levels, "width": width, "depth": depth}
                with self.subTest(**params):
                    self.assertEqual(self.client.get("/api/grammar/preview", params=params).status_code, 200)
        self.assertEqual(self.client.get("/api/grammar/preview", params={"type": "nothing"}).status_code, 404)


if __name__ == "__main__":
    unittest.main()
