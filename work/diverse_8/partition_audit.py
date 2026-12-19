from pathlib import Path
import csv,json,collections,re
d=Path(__file__).parent/"partition"
data=json.loads((d/"results.json").read_bytes())
counts=collections.Counter()
with open(d/"camera-errors.csv","w",newline="") as stream:
 w=csv.writer(stream)
 w.writerow(["building","frame","blind_px","previous_px","direct_px","change_px_lower_better"])
 for k,m in data.items():
  for idx,row in m["scores"].items():
   diff=round(row["direct"]-row["previous"],2)
   counts[(diff>0)-(diff<0)]+=1
   w.writerow([k,idx,row["blind"],row["previous"],row["direct"],diff])
print("per view",counts)
support=collections.defaultdict(list)
with open(d/"elements.csv") as f:
 for k,mode,kind,ident,score,views in list(csv.reader(f))[1:]:
  support[k,mode,kind].append(float(score))
with open(d/"parts.csv","w",newline="") as stream:
 w=csv.writer(stream)
 w.writerow(["building","class","pass","count","mean_support_higher_better"])
 for k in data:
  for kind in ("window","balcony","entry","material"):
   for mode in ("blind","previous","direct"):
    a=support[k,mode,kind]
    w.writerow([k,kind,mode,len(a),round(sum(a)/len(a),5) if a else ""])
for kind in ("window","balcony","entry","material"):
 print(kind,sum(bool(support[k,"direct",kind]) for k in data))
links=re.findall('(?:src|href)="([^"]+)"',(d/"index.html").read_text(encoding="utf-8"))
print(len(links),"links, missing",[p for p in links if not (d/p).exists()][:5])