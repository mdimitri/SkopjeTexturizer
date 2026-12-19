from pathlib import Path
import json,re
base=Path("work/volumes/round3")
second=base.parent/"round2"
path=Path("photogrammetry/FACADE_REVIEW_194_ROUND_03.md")
order=json.loads((base.parent/"final/order.json").read_bytes())
read=lambda p: json.loads(p.read_bytes())
def commit():
 changes={int(k):v for k,v in read(base/"changes.json").items()}
 replacements={int(p.stem):p.read_text(encoding="utf-8").strip() for p in (base/"notes").glob("*.txt")}
 reviewed=len(order)-len(changes)+len(replacements)
 s=f"""# Skopje facade audit · third pass

Reviewed {reviewed} of 194 buildings. [First pass](FACADE_REVIEW_194.md) · [Second pass](FACADE_REVIEW_194_ROUND_02.md) · [Gallery](../work/volumes/round3/review/index.html)

I compared geometry against the published second pass, including the saved fallback for rejected candidates. {len(changes)} meshes changed. Revised entries show the photo, pass two and pass three. For identical geometry I kept the second inspection and its original strip, which shows the photo, pass one and pass two. The last panel is still current for these entries. The rejected chapel proposal is documented separately in the second inspection.

The gallery compares street and overhead views against the first pass and the frozen blind model. Lower pixel error is better for the skyline. A small skyline error does not establish architectural accuracy. The inspection includes nearby reference photos for buildings hidden from street view. Both districts informed these revisions.

"""
 for i,k in enumerate(order,1):
  if i==1:s+="## District A\n\n"
  if i==92:s+="## District B\n\n"
  r=read(second/"inspect"/("%03d.json"%i))
  first,*extra=r["views"]
  if i in changes:
   if i not in replacements:continue
   text=replacements[i]
   label="Revised"
   folder="facade_review_194_round_03"
  else:
   label="Retained from pass two"
   text=(second/"notes"/("%03d.md"%i)).read_text(encoding="utf-8").splitlines()[1].strip()
   folder="facade_review_194_round_02"
   if r.get("changes")==["inferred chapel"]:
    text="The published mesh still shows apartments. The inferred arch and belfry assembly was closer in type but missed the roof height. Preserve that proposal for a joint fit of the porch, nave and bell chamber."
    folder="facade_review_194"
  if r["weak"]:label+=" · **Weak or unverified street evidence**"
  s+=f'- **{i:03d} · {k} · {first["frame"]}** · {label}  \n  {text}\n\n'
  s+=f'  ![Photo and comparison for {k}]({folder}/{first["file"]})\n\n'
  s+=f'  [Full photograph]({first["path"]}) · [All angles](facade_review_194/{i:03d}-angles.jpg)'
  if extra:s+=f' · [Second angle, {extra[0]["frame"]}]({folder}/{extra[0]["file"]})'
  s+=f' · [Satellite and roof comparison](../work/volumes/round3/review/top-{k}.jpg) · [Blind, first and current](../work/volumes/round3/review/{k}.jpg)\n\n'
 tmp=path.with_suffix(".writing")
 tmp.write_text(s,encoding="utf-8")
 tmp.replace(path)
 print(reviewed,"reviewed",list(changes),flush=True)
if __name__=="__main__":
 (base/"notes").mkdir(exist_ok=True)
 changes={}
 for i,k in enumerate(order,1):
  a,b=[read(f/"trial/new"/(k+".json"))["boxes"] for f in (second,base)]
  if a!=b:changes[i]=k
 (base/"changes.json").write_text(json.dumps(changes))
 commit()
