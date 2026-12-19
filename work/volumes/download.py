from pathlib import Path
import requests,hashlib,concurrent.futures as cf,time,json
base=Path("work/volumes/bench/weights")
base.mkdir(exist_ok=True,parents=True)
repos=["Marco333/segformer-b0-facade-mixed","IDEA-Research/grounding-dino-tiny","facebook/sam2.1-hiera-tiny","Marco333/segformer-b0-facade-cmp"]
def info(repo):
 r=requests.get("https://huggingface.co/api/models/"+repo+"?blobs=true",timeout=60)
 r.raise_for_status()
 data=r.json()
 fs=data["siblings"]
 print(repo,[f["rfilename"] for f in fs][:35],flush=True)
 (base/(repo.split('/')[-1]+'.json')).write_text(json.dumps(data),encoding="utf-8")
 return [(repo,data["sha"],f) for f in fs if f["rfilename"].split('/')[-1] in ["config.json","processor_config.json","preprocessor_config.json","model.safetensors","added_tokens.json","special_tokens_map.json","tokenizer.json","tokenizer_config.json","vocab.txt"] and not "checkpoint-" in f["rfilename"]]
def fetch(item):
 repo,commit,f=item
 name=f["rfilename"]
 path=base/repo.split("/")[-1]/name
 path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists() and path.stat().st_size==f.get("size"):return
 for trial in range(3):
  try:
   url=f"https://huggingface.co/{repo}/resolve/{commit if trial==0 else 'main'}/{name}"+("?download=true" if trial==2 else "")
   tmp=path.with_suffix(".part")
   h=hashlib.sha256()
   with requests.get(url,timeout=(20,90),stream=True) as resp:
    resp.raise_for_status()
    with tmp.open("wb") as stream:
     for block in resp.iter_content(2**19):
      h.update(block);stream.write(block)
   if f.get("size") and f["size"]!=tmp.stat().st_size:raise ValueError("size mismatch")
   if f.get("lfs") and h.hexdigest()!=f["lfs"]["sha256"]:raise ValueError("hash mismatch")
   tmp.replace(path)
   print("ready",path,path.stat().st_size,flush=True)
   return
  except Exception as e:print("retry",path,str(e)[:110],flush=True)
 raise RuntimeError(path)
with cf.ThreadPoolExecutor(5) as pool:
 files=[f for group in pool.map(info,repos) for f in group]
 list(pool.map(fetch,sorted(files,key=lambda q:-q[2].get("size",0))))
