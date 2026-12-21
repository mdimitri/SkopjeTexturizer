"""Pre-export audit of an approved Reonski Centar family at each tower's reviewed stage.

For every tower: the reviewed stage rebuilds byte-identical to its reviewed GLB, the earlier stages
all differ from it and from each other, the 16 width/depth/levels/changes extremes build and verify,
and every survey camera preview of the reviewed stage is current. Writes
family<fid>_stage<s>_checks.json (one file per reviewed stage) for tools.publish_surveys.
python -m tools.reonski_audit 201
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from tools.family_cycle import family, location, review_base, review_stage
from tools.family_review import variants, check_survey_frames
from tools.verify_paired_towers import test_model


def audit(fid):
    model = family(fid)
    out = {}
    for num in model.PLANS:
        s = review_stage(fid, num)
        jobs = [(num, s, {})]+[(num, s, dict(width=w, depth=d, levels=n, changes=c))
                               for w, d, n, c in variants(fid, num)]
        with ThreadPoolExecutor(4) as pool:
            rows = list(pool.map(lambda j: test_model(j, model.build, location(fid, num)), jobs))
        # earlier stages: geometry must change every round (reviewed GLBs of earlier rounds may predate
        # later shared-rule fixes, so they are hashed fresh rather than compared byte for byte)
        earlier = [test_model((num, k, dict(width=None)), model.build) for k in range(1, s)]
        hashes = {r["sha256"] for r in earlier} | {rows[0]["sha256"]}
        if len(hashes) != s:
            raise ValueError(f"{num}: a round left the model unchanged")
        out.setdefault(s, []).extend(rows)
        print(num, "stage", s, "triangles", rows[0]["triangles"], "channels", rows[0]["channels"],
              "variants", len(rows)-1, flush=True)
    for s, rows in out.items():
        check_survey_frames(fid, model, rows, s)
        (review_base(fid)/f"family{fid}_stage{s}_checks.json").write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    audit(int(sys.argv[1]))
