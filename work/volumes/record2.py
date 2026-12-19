from pathlib import Path
import json,sys,os
base=Path("work/volumes/round2")
path=Path("photogrammetry/FACADE_REVIEW_194_ROUND_02.md")
out=base/"notes"
out.mkdir(exist_ok=True,parents=True)
def commit():
    entries=sorted(out.glob("*.md"))
    s=path.read_text(encoding="utf-8").split("## District A")[0].strip()
    import re
    s=re.sub("Reviewed [0-9]+ of",f"Reviewed {len(entries)} of",s)
    if len(entries)==194:s=s.replace("This is a live inspection log. ","").replace(" Unreviewed cases are omitted until inspected.","")
    for district in ["A","B"]:
        files=[p for p in entries if (int(p.stem)<=91)==(district=="A")]
        if not files:continue
        s+="\n\n## District "+district+"\n"
        for p in files:s+="\n"+p.read_text(encoding="utf-8")
    tmp=path.with_suffix(".writing")
    tmp.write_text(s+"\n",encoding="utf-8")
    import time
    for attempt in range(50):
        try:
            tmp.replace(path)
            break
        except PermissionError:
            time.sleep(.15)
    else:
        path.write_text(s+"\n",encoding="utf-8")
def entry(i,note):
    p=base/"inspect"/("%03d.json"%i)
    r=json.loads(p.read_bytes())
    k=r['k']
    first,*extra=r["views"]
    text=f'- **{i:03d} · {k} · {first["frame"]}**'
    if r["weak"]:text+=" · **Weak or unverified street evidence**"
    if r["changedMesh"]:text+=" · "+", ".join(r["changes"])
    else:text+=" · Mesh retained"
    text+="  \n  "+note+"\n\n"
    text+=f'  ![Photo, pass one and pass two for {k}](facade_review_194_round_02/{first["file"]})\n\n'
    text+=f'  [Full photograph]({first["path"]}) · [All angles](facade_review_194/{i:03d}-angles.jpg)'
    if extra:text+=f' · [Second angle, {extra[0]["frame"]}](facade_review_194_round_02/{extra[0]["file"]})'
    text+=f' · [Satellite and roof comparison](../work/volumes/round2/review/top-{k}.jpg) · [Blind, previous and refitted](../work/volumes/round2/review/{k}.jpg)\n'
    (out/("%03d.md"%i)).write_text(text,encoding="utf-8")
    commit()
if __name__=="__main__":
    for f in sorted((base/"batches").glob("*.txt")):
        for i,note in enumerate(f.read_text(encoding="utf-8-sig").strip().splitlines(),int(f.stem)):
            if not (out/("%03d.md"%i)).exists():entry(i,note)
    print(len(list(out.glob("*.md"))),"saved")
