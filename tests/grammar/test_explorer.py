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

    def test_catalog_refresh_skips_unchanged_payload(self):
        path = "/api/grammar/library"
        first = self.client.get(path)
        unchanged = self.client.get(path, headers={"If-None-Match": first.headers["etag"]})
        self.assertEqual(unchanged.status_code, 304)
        self.assertFalse(unchanged.content)
        changed = self.client.get(path, headers={"If-None-Match": '"older"'})
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.content, first.content)

    def test_library_is_complete_and_its_links_exist(self):
        data = self.data
        self.assertEqual([len(data[k]) for k in ("types", "changes", "surroundings", "operations")], [206, 1042, 1120, 150])
        self.assertEqual(data["configurationCount"], 2417)
        types = {t["id"] for t in data["types"]}
        self.assertEqual(len(types),206)
        families = [t for t in data["types"] if t["group"] == "from_v1"]
        self.assertEqual(len(families), 52)
        self.assertTrue(all(t["source"] == "novo" and t["neighbourhood"] == "Novo Lisice" for t in families))
        members = [m for t in families for m in t["members"]]
        self.assertEqual(len(members), 93)
        self.assertEqual(len({m["osm"] for m in members}), 93)
        self.assertEqual(len({m["id"] for m in members}), 93)
        self.assertIn("beacon",types)
        self.assertNotIn("beacon_oriel_crest",types)
        for name, part in data["parts"].items():
            self.assertLessEqual(set(part.get("used", [])), types, name)
        for options in data["choices"].values():
            self.assertLessEqual({o["type"] for o in options}, set(data["parts"]))

    def test_family_variants_round_trip(self):
        from backend.grammar.compose import recipes, preset
        from backend.grammar.ensembles import ensembles
        from backend.grammar.atlas import extensions
        from backend.grammar.families import FAMILIES, family_id, representatives
        catalogue = recipes()
        legacy = {**extensions(catalogue.base), **ensembles(catalogue.base)}
        self.assertEqual(len(legacy),2225)
        self.assertEqual({key for f in FAMILIES.values() for key in f.variants()},set(legacy))
        for key, spec in legacy.items():
            self.assertEqual(catalogue[key],spec,key)
        self.assertEqual(len({family_id(k) for k in representatives()}),154)
        for key in ("beacon_oriel_crest","beacon_buttress_vault","garden_fork_street_in_air_light","plaza_attic_tower_split"):
            result = self.client.get("/api/grammar/configuration",params={"id":key}).json()
            self.assertEqual(result["front"],preset(key)["front"])
            self.assertEqual(result["family"],family_id(key))
            self.assertEqual(self.client.get("/api/grammar/preview",params={"type":key}).status_code,200)
        self.assertEqual(self.client.get("/api/grammar/configuration?id=beacon_unknown_vault").status_code,404)

    def test_refine_bays_and_sections_without_duplicate_family_votes(self):
        from backend.grammar.families import default_id, refine_candidates
        base = default_id("beacon")
        designs = {base: "original", "other": "keep"}
        scores = {base: 0, "other": 1}
        tried = []
        def evaluate(key):
            tried.append(key)
            return int("oriel" in key) + int("crest" in key), key
        refine_candidates(designs, scores, evaluate)
        self.assertEqual(scores, {"beacon_oriel_crest": 2, "other": 1})
        self.assertEqual(len(tried), 14 + 8)
        self.assertEqual(set(designs), set(scores))

    def test_every_type_can_be_shown_with_changes_and_surroundings(self):
        for entry in self.data["types"]:
            reply = self.client.get("/api/grammar/preview", params={"type": entry["id"], "changes": 2, "around": True, "seed": 1})
            with self.subTest(entry["id"]):
                self.assertEqual(reply.status_code, 200)
                buildings = json.loads(reply.content)["buildings"]
                self.assertTrue(buildings and all(f["pieces"] for b in buildings for f in b["facades"]))
                if entry.get("source") == "novo":
                    self.assertEqual(reply.json()["summary"]["survey_models"][entry["id"]], "edited")

    def test_survey_full_and_edited_geometry(self):
        path = "/api/grammar/preview"
        for key in ("nl_silver", "nl_screen", "nl_campus"):
            def preview(**params):
                return self.client.get(path, params=dict(type=key, **params)).json()["buildings"][0]
            self.assertTrue(preview()["novo"]["boxes"])
            self.assertNotIn("novo", preview(simplified=True))
            self.assertTrue(preview(width=30, depth=20, levels=7)["novo"]["boxes"])
            for params in (dict(adaptive_recipe=True),
                           dict(mode="wing", revision=1, register="folded_loggias")):
                block = preview(**params)
                self.assertTrue(block["novo"]["boxes"])
                if "mode" in params:
                    self.assertTrue(block["novo"]["splice"]["faces"])
                    self.assertTrue(block["facade_elements"])
                self.assertTrue(all(face["pieces"] for face in block["facades"]))

    def test_survey_annex_keeps_parent_and_limits_cut_height(self):
        from backend.grammar.studio import generate
        def edit(mode):
            tree,blocks,_=generate("nl_asnom_wings",10,73,26,0,False,1,mode=mode,revision=1)
            self.assertEqual(tree.params["survey_models"]["nl_asnom_wings"],"edited")
            return blocks
        parent,*wings=edit("annex_bow")
        self.assertTrue(wings)
        self.assertEqual(parent._novo,("nl_asnom_wings",10))
        self.assertEqual([x["height"] for x in parent._splice["contacts"]],[w.height for w in wings])
        self.assertTrue(all(w.facade_elements for w in wings))
        recess=edit("recess")[0]
        self.assertTrue(recess._splice["cut"] and recess._splice["faces"])
        self.assertEqual(parent._splice["frame"],recess._splice["frame"])

    def test_plot_assignment_and_suggested_layout(self):
        params = dict(type="blue_metal_crown_tower", secondary="detached_family_house",
                      pattern="narrow_lane_cascade_stairs", placement="interleave", simplified=True, mix=.5)
        path = "/api/grammar/preview"
        summary = self.client.get(path, params=params).json()["summary"]
        self.assertEqual(summary["secondary_plots"], self.data["suggestedSecondary"]["cascade_stairs"])
        mask = "1" * (len(summary["plot_rings"]) - 1) + "2"
        result = self.client.get(path, params=dict(params, plot_types=mask)).json()
        self.assertEqual(result["summary"]["secondary_plots"], [len(mask)-1])
        for invalid in ("12", mask[:-1]+"3"):
            self.assertEqual(self.client.get(path, params=dict(params, plot_types=invalid)).status_code, 422)

    def test_unusual_sizes_and_unknown_types(self):
        for name in ("blue_metal_crown_tower", "detached_family_house", "mosque", "glass_office_cube"):
            for levels, width, depth in ((1, 4, 4), (30, 140, 80), (3, 5, 60)):
                params = {"type": name, "levels": levels, "width": width, "depth": depth}
                with self.subTest(**params):
                    self.assertEqual(self.client.get("/api/grammar/preview", params=params).status_code, 200)
        self.assertEqual(self.client.get("/api/grammar/preview", params={"type": "nothing"}).status_code, 404)


if __name__ == "__main__":
    unittest.main()
