import sys,os,sqlite3,csv,json,time,shutil
from pathlib import Path
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parents[1]))
from backend.facade_atlas import store
store.HOME=out/"isolated"
src=out.parent/"diverse_8"
datasets=["skopje_region_20261218_120750_345353","skopje_region_20261218_152913_324959"]
def manifest(ds):
 return list(csv.DictReader(open(store.ROOT/"captures"/ds/"manifest.csv",encoding="utf-8-sig")))
def setup():
 store.HOME.mkdir(exist_ok=True)
 dbfile=store.HOME/"atlas.sqlite"
 if not dbfile.exists():
  with sqlite3.connect("file:"+(src/"isolated/atlas.sqlite").as_posix()+"?mode=ro",uri=True) as original, sqlite3.connect(dbfile) as copy:
   original.backup(copy)
 store.init()
 from backend.facade_atlas import worker,survey
 db=store.connect()
 ds=datasets[1]
 job=store.latest(db)
 if job["dataset"]==ds and job["state"]=="complete":return
 now=time.time()
 jid=db.execute("""insert into jobs(dataset,scope,workers,batch,started,updated,state,message,pid,info)
    values(?,?,?,?,?,?,?,?,?,?)""",(ds,len(manifest(ds)),6,3,now,now,'starting','Adjoining district',os.getpid(),json.dumps(dict(foreground=False,fullSurvey=True)))).lastrowid
 db.commit()
 survey.select=lambda rows,*_: ([(r,"Evaluation") for r in rows],[])
 worker.main(jid)
 job=store.latest(db)
 print("JOB",jid,job["state"],job["message"],flush=True)
 if job["state"]!="complete":raise RuntimeError(job["message"])
if __name__=="__main__":setup()