import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zlib

from backend.facade_atlas import store, survey_view


class SurveyViewTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        mock = patch.object(store,"HOME",home)
        mock.start()
        self.addCleanup(mock.stop)
        store.init()
        self.db = store.connect()
        self.addCleanup(self.db.close)
        self.db.execute("insert into jobs(id,dataset) values(1,'sample')")
        self.db.execute("insert into frames(job,idx,result_key) values(1,2,'key')")
        self.db.execute("insert into observations(key,label,osm,face,description) values('key',3,'osm_8',0,'{}')")
        self.archive = home/"complex"/"paired"/"215"
        self.archive.mkdir(parents=True)
        raw = json.dumps(dict(plan=[dict(idx=2,label=3,scene="key")])).encode()
        (home/"complex"/"paired206-manifest.json").write_bytes(raw)
        (self.archive/"method.json").write_text(json.dumps(dict(manifest=hashlib.sha256(raw).hexdigest())))
        (self.archive/"end.bin").write_bytes(zlib.compress(json.dumps(dict(
            rows=[dict(idx=2,label=3,status="modeled")])).encode()))

    def test_exact_scene_and_exclusions(self):
        self.assertIn((2,3),survey_view.choices(self.db,1,self.archive)[1])
        self.db.execute("update frames set result_key='other'")
        self.db.execute("update observations set key='other'")
        self.assertFalse(survey_view.choices(self.db,1,self.archive)[1])
        self.db.execute("insert into decisions(dataset,idx,action) values('sample',2,'exclude')")
        self.assertFalse(survey_view.choices(self.db,1,self.archive)[0])

    def test_manual_edit_outranks_archive(self):
        self.db.execute("insert into discoveries(id,scene,label,result) values(4,'key',3,x'01')")
        self.db.execute("insert into rule_edits(discovery,stamp) values(4,123)")
        for args in [(),(2,3)]:
            model=survey_view.choices(self.db,1,self.archive,*args)[1][2,3]
            self.assertEqual(model[2:],("Edited rules",4))
