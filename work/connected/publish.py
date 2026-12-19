from combined import *
target=store.ROOT/"work"/"atlas-reviews"/"Skopje-194-Connected"
target.mkdir(parents=True,exist_ok=True)
ways=survey.scene(lambda p:(store.ROOT/p).read_bytes(),lambda x:None)
vs=mv.read(root/"views1.json")+mv.read(root/"views2.json")
frames=cameras()
models=mv.read(root/"models.json")
meta=mv.read(dest/"results.json")
fits=[]
for v in vs:
 if v["osm"] not in models:continue
 c=v["camera"]
 fits.append(dict(camera=[c["x"],c["z"],c["y"]],idx=v["idx"],label=v["label"],osm=v["osm"],face=v["face"],
                  frameNumber=v["idx"]%100000,survey="AB"[v["survey"]-1],source="District "+"AB"[v["survey"]-1],priority=0,quality=v["incidence"],pixels=v["pixels"]))
fits.sort(key=lambda v:-v["pixels"]*v["quality"])
def photo(i):
 image=store.ROOT/"captures"/frames[i]["dataset"]/frames[i]["file"]
 f=target/(str(i)+".jpg")
 if not f.exists():
  try:os.link(image,f)
  except OSError:shutil.copyfile(image,f)
with ThreadPoolExecutor(5) as pool:list(pool.map(photo,set(f["idx"] for f in fits)))
def shift(x):
 if isinstance(x,list):
  for row in x:shift(row)
 elif isinstance(x,dict):
  for key,val in x.items():
   if key in ("views","photos") and isinstance(val,list) and all(type(v)==int and v<100000 for v in val):
    x[key]=[i+100000 for i in val]
   else:shift(val)
info=dict(version=target.name,models={},total=len(fits),device="CUDA",status=dict(state="complete"))
for k,m in models.items():
 info["models"][k]=dict(support=m.get("support"),blindDonor=True,levels=m["grid"]["levels"],pitch=m["grid"]["pitch"],views=len(m["train"]),holdout=[])
 for prefix in ("","top-"):
  f=dest/(prefix+k+".jpg")
  shutil.copyfile(f,target/f.name)
 for prefix,folder in [("hidden-","hidden"),("","new"),("previous-","previous")]:
  model=mv.read(root/folder/(k+".json"))
  if meta[k]["district"]=="B" and folder!="hidden":
   shift(model)
   for pair in model["train"]:pair[0]+=100000
  model["hasTopReview"]=True
  mv.write(target/(prefix+k+".json"),model)
mv.write(target/"overview.json",dict(buildings=[[k,ways[k][2],ways[k][0]] for k in models],fits=fits))
mv.write(target/"models.json",info)
print(target,len(fits))