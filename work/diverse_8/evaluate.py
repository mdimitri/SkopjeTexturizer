import sys,os,time,json,runpy,csv
from pathlib import Path
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parents[1]))
from backend.facade_atlas import store
store.HOME=out/"isolated"
store.init()
ds="skopje_region_20261218_120750_345353"
def run():
 from backend.facade_atlas import survey,worker,multiview
 db=store.connect()
 job=store.latest(db)
 if not job or job["state"]!="complete":
  count=len(list(csv.DictReader(open(store.ROOT/"captures"/ds/"manifest.csv",encoding="utf-8-sig"))))
  now=time.time()
  jid=db.execute("""insert into jobs(dataset,scope,workers,batch,started,updated,state,message,pid,info)
    values(?,?,?,?,?,?,?,?,?,?)""",(ds,count,6,3,now,now,'starting','Isolated evaluation',os.getpid(),json.dumps(dict(foreground=False)))).lastrowid
  db.commit()
  survey.select=lambda rows,*_: ([(r,"Evaluation") for r in rows],[])
  worker.main(jid)
  job=store.latest(db)
 print("JOB",job["id"],job["state"],flush=True)
 if job["state"] not in ("complete","partial"):raise RuntimeError(job["message"])
 multiview.run(job["id"])
if __name__=="__main__":run()
