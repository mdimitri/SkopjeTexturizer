"""Compare both boundaries against every target in the requested capture."""
from tools.jane_inventory import inventory
from pathlib import Path
from shapely.geometry import Polygon, Point
import csv,json

source="skopje_region_20261218_171541_407309"
out=Path("photogrammetry/surveys/star_aerodrom")
if __name__=="__main__":
    with (Path("captures")/source/"manifest.csv").open(encoding="utf-8-sig") as f:
        targets={r["osm_building_id"] for r in csv.DictReader(f)}
    regions=["star-aerodrom-full","aerodrom-star-full"]
    rows=inventory(regions[0],out,source,targets)
    def score(region):
        area=Polygon(json.loads(Path(f"work/regions/{region}.json").read_bytes())["bounds"]["polygon"])
        return sum(area.covers(Point(rows[k]["center"])) for k in targets & rows.keys())
    print({r:score(r) for r in regions})
    if score(regions[1])>score(regions[0]):
        rows=inventory(regions[1],out,source,targets)
    missing=targets-rows.keys()
    print("Unresolved",len(missing),"rows",len(rows),"views",sum(len(r["views"]) for r in rows.values()))
    lines=["# Star Aerodrom | "+source,"","|OSM|Scope|Targeted|Views|Sectors|Status|","|---|---|---|---|---|---|"]
    for k,r in rows.items():
        lines.append(f"|{k}|{r['scope']}|{k in targets}|{len(r['views'])}|{r['sectors']}|Pending|")
    lines.extend(f"|{k}|Unknown|True|||Missing footprint|" for k in sorted(missing))
    dest=out/"register.md"
    if not dest.exists():dest.write_text("\n".join(lines)+"\n",encoding="utf8")
