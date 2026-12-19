"""Run one frozen list of independent walls. Commit each result before advancing."""
import hashlib
import json
import sys
import traceback
from pathlib import Path
from . import store


def version():
    root = store.ROOT/"backend"
    from . import massing
    digest = hashlib.sha256(massing.revision().encode())
    for path in sorted([Path(__file__),root/"geometry.py",root/"models.py",Path(__file__).with_name("roof_skin.py"),Path(__file__).with_name("massing.py"),Path(__file__).with_name("foreground.py"),
                        *(p for p in (root/"grammar").glob("*.py") if p.stem not in {"api","studio","districts","massing"}),*(root/"grammar"/"data").rglob("*.json")]):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def run(db, sid):
    task = db.execute("select * from searches where id=?",(sid,)).fetchone()
    import cv2
    import numpy as np
    from ..grammar.discovery import propose
    if version()!=task["version"]:
        raise RuntimeError("Fitter changed. Start a fresh search.")
    cv2.setNumThreads(1)
    workers = db.execute("select workers from jobs where id=?",(task["job"],)).fetchone()[0]
    for i,(idx,key,label) in enumerate(json.loads(task["queue"])):
        if db.execute("select state from searches where id=?",(sid,)).fetchone()[0]=="pausing":
            with db:
                db.execute("update searches set state='paused',message='Paused at wall checkpoint' where id=?",(sid,))
            return
        def report(msg):
            with db:
                db.execute("update searches set message=? where id=?",(f"#{idx} · {msg}",sid))
        failed = 0
        try:
            row = db.execute("""select metadata,description,crop,valid from scenes join observations using(key)
                                where key=? and label=?""",(key,label)).fetchone()
            def decode(name,mode):
                return cv2.imdecode(np.frombuffer(row[name],np.uint8),mode)
            from . import massing
            wall=json.loads(row["description"])
            mask=decode("valid",0)
            massing.observe(db,key,wall,mask,report,"cuda",json.loads(row["metadata"]))
            result = propose(json.loads(row["metadata"]),wall,decode("crop",1),mask,report,workers)
            payload = json.dumps(result,allow_nan=False)
        except Exception:
            failed=1
            print(idx,label,flush=True)
            traceback.print_exc()
        with db:
            if not failed:
                db.execute("insert or replace into drafts values(?,?,?,?)",(task["version"],key,label,payload))
            db.execute("update searches set done=?,failed=failed+? where id=?",(i+1,failed,sid))
    with db:
        db.execute("""update searches set state='complete',message=case when failed>0 then
            'Some walls failed. Repeat to retry missing walls.' else 'Finished' end where id=?""",(sid,))


if __name__=="__main__":
    db=store.connect()
    sid=int(sys.argv[1])
    try:
        run(db,sid)
    except Exception as exc:
        with db:
            db.execute("update searches set state='failed',message=? where id=?",(str(exc),sid))
        raise
