"""Recheck immutable results from the local 500 pilot against cached normal searches."""
import base64
from contextlib import closing
import json
import os


def run():
    os.environ["SKOPJE_ATLAS_PILOT"]="500"
    from fastapi.testclient import TestClient
    from tools.library_rtx import create_app
    from backend.facade_atlas import camera_check, store

    client=TestClient(create_app(),base_url="http://localhost")
    if store.HOME.name!="learning-500":
        raise RuntimeError("Run as a standalone pilot tool")

    def get(path):
        response=client.get("/atlas/"+path)
        response.raise_for_status()
        return response.json()

    def image(path,mime):
        response=client.get("/atlas/"+path)
        response.raise_for_status()
        return "data:image/"+mime+";base64,"+base64.b64encode(response.content).decode()

    task=get("learning/1")
    if task["state"]!="complete" or task["stale"]:
        raise RuntimeError("Finish the current learning pass before comparing")
    rows=get(f"learning-run/{task['id']}/walls")
    report=[]
    with closing(store.connect()) as db,closing(camera_check.Camera()) as camera:
        camera.start()
        for w in rows:
            if w["outcome"]!="improved":
                continue
            idx,label=w["idx"],w["label"]
            res=get(f"search/1/{idx}/{label}")
            data=res["result"]
            if not data or not data.get("candidates") or not data.get("learned"):
                print(f"#{idx} · needs Fit & propose or has been rejected")
                continue
            if data["learned"]["id"]!=w["refit"]:
                raise RuntimeError("Learning pass changed during the comparison")
            prefix=f"fit/{res['version']}/{res['scene']}/{label}/"
            n=len(data["candidates"])
            models=[get(prefix+str(i))["parts"] for i in range(n)]
            architecture=client.get("/atlas/"+prefix+str(n+1))
            if architecture.status_code==422:
                print(f"#{idx} · no architectural preview")
                continue
            architecture.raise_for_status()
            models+=[architecture.json()["parts"],get(prefix+"-"+str(w["refit"]))["parts"]]
            scores=camera.page.evaluate("v=>window.check(v)",dict(geometry=data["geometry"],models=models,
                source=image(f"image/1/{idx}/source","jpeg"),mask=image(f"surface/1/{idx}/valid?label={label}","png")))
            s=[round(v,4) for v in scores]
            if abs(w["camera"][1]-s[-1])>.01:
                raise RuntimeError(f"#{idx} · renderer changed since the learning pass")
            row=dict(frame=idx,discovery=w["camera"][0],library=min(s[:-4]),photo=s[-4],
                     hybrid=s[-3],architectural=s[-2],refit=s[-1])
            with db:
                db.execute("insert or replace into learning_comparisons values(?,?,?)",
                           (w["refit"],res["version"],json.dumps(row)))
            report.append(row)
            print(row,flush=True)
    (store.HOME/"comparison.json").write_text(json.dumps(report,indent=2),encoding="utf-8")


if __name__=="__main__":
    run()
