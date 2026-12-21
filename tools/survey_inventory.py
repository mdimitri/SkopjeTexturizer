"""Generic survey inventory: one capture, one region, one output folder.

Usage: python -m tools.survey_inventory <capture> <region> <survey_dir> <title>
Writes inventory.json and, only if absent, a starting register.md.
Never touches another survey's folder.
"""
import csv, json, sys
from pathlib import Path
from shapely.geometry import Polygon, Point
from tools.jane_inventory import inventory


def run(source, region, out, title):
    out = Path(out)
    with (Path("captures")/source/"manifest.csv").open(encoding="utf-8-sig") as f:
        targets = {r["osm_building_id"] for r in csv.DictReader(f)}
    rows = inventory(region, out, source, targets)
    missing = targets - rows.keys()
    area = Polygon(json.loads(Path(f"work/regions/{region}.json").read_bytes())["bounds"]["polygon"])
    print("targets", len(targets), "inside", sum(area.covers(Point(rows[k]["center"])) for k in targets & rows.keys()),
          "unresolved", len(missing), "rows", len(rows), "views", sum(len(r["views"]) for r in rows.values()))
    lines = [f"# {title} | {source}", "", "|OSM|Scope|Targeted|Views|Sectors|Status|", "|---|---|---|---|---|---|"]
    for k, r in rows.items():
        lines.append(f"|{k}|{r['scope']}|{k in targets}|{len(r['views'])}|{r['sectors']}|Pending|")
    lines.extend(f"|{k}|Unknown|True|||Missing footprint|" for k in sorted(missing))
    dest = out/"register.md"
    if not dest.exists():
        dest.write_text("\n".join(lines)+"\n", encoding="utf8")
    return rows


if __name__ == "__main__":
    run(*sys.argv[1:5])
