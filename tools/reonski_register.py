"""Reonski Centar register: one row per OSM ID, resumable JSON ledger plus Markdown view.

Usage: python -m tools.reonski_register   (rewrites register.md from ledger.json, seeding the ledger if absent)
"""
import json, math
from pathlib import Path
from shapely.geometry import Polygon

OUT = Path("photogrammetry/surveys/reonski_centar")
SOURCE = "skopje_region_20261220_234607_990088"

# Provisional families. Membership of 204-206 is revisited when each family is inventoried.
FAMILIES = {
    201: ("South towers, terracotta and cream, G+9/G+10, flat roof", ["osm_1563928778", "osm_1563928777", "osm_1563928774", "osm_284497964", "osm_1563928775"]),
    202: ("Mid-rise G+5 blocks with commercial base and garage ramps", ["osm_1563928776", "osm_284497966", "osm_284497962", "osm_565112381"]),
    203: ("ASNOM ochre banded point blocks, hipped roofs, open undercroft", ["osm_284497953", "osm_284497952", "osm_284497949", "osm_284497950"]),
    204: ("Contemporary two-tone point blocks (brown/grey and white)", ["osm_284497957", "osm_284497951", "osm_284497948", "osm_284497956"]),
    205: ("Red-brick point blocks with glazed stair strips", ["osm_284497958", "osm_284497959", "osm_284497961", "osm_284497954"]),
    206: ("Light-render point blocks with dark corner bands", ["osm_284497960", "osm_284497955"]),
    207: ("Commercial: shopping hall and filling-station canopy", ["osm_284497908", "osm_519407228"]),
    208: ("White G+10 tower with brick upper storeys and side balcony stacks", ["osm_284497971"]),
}
ANCHORS = {201: "osm_1563928778", 202: "osm_284497966", 203: "osm_284497949", 204: "osm_284497957",
           205: "osm_284497958", 206: "osm_284497960", 207: "osm_284497908", 208: "osm_284497971"}
NOTES = {
    "osm_1563928775": "G+10 variant: central recessed loggia stack, no glazed stair strip seen. Shares rules with the G+9 towers.",
    "osm_1563928776": "Cameras 1, 8 and 11 are dominated by tower 20 in the foreground; ownership checked before use.",
    "osm_284497962": "26A/26B are the two halves of one 53 m slab standing 11-13 m north of the mapped outlines (which lie on the garage deck); registered with the offset free.",
    "osm_565112381": "See 26A. West half of the slab; party wall at its east end.",
    "osm_284497953": "Seen only from the west street, through cypresses; the east-side cameras look at it through block 9.",
    "osm_284497952": "Seen only from the west street; the east-side cameras look at it through blocks 7 and 9.",
    "osm_519407228": "Filling station. Brand marks excluded. Camera 0 is black.",
    "osm_284497908": "Shopping hall. Signage and brand names excluded.",
}


def plan(r):
    lat0, lon0 = r["center"]
    p = [((b-lon0)*82727, (a-lat0)*111319) for a, b in r["polygon"]]
    P = Polygon(p)
    mr = list(P.minimum_rotated_rectangle.exterior.coords)
    e1, e2 = math.dist(mr[0], mr[1]), math.dist(mr[1], mr[2])
    return round(P.area, 1), round(max(e1, e2), 2), round(min(e1, e2), 2), round(P.area/P.minimum_rotated_rectangle.area, 3)


def seed():
    inv = json.loads((OUT/"inventory.json").read_bytes())["buildings"]
    rows = {}
    for fid, (_, ids) in FAMILIES.items():
        for k in ids:
            r = inv[k]
            area, L, D, fill = plan(r)
            frames = sorted({v[0].split("/")[-1][:4] for v in r["views"]})
            panos = sorted({(round(v[1], 5), round(v[2], 5)) for v in r["views"]})
            rows[k] = dict(address=f"{r['tags'].get('addr:street','')} {r['tags'].get('addr:housenumber','')}".strip(),
                           family=fid, anchor=ANCHORS[fid] == k, area=area, length=L, depth=D, rect_fill=fill,
                           frames=len(frames), distinct_positions=len(panos), sectors=r["sectors"],
                           useful_views={}, occlusions=NOTES.get(k, ""), roof="satellite L0 0.3 m, relief displacement NW",
                           donors=[], best_stage=0, issues=[], status="Pending")
    missing = set(inv) - rows.keys()
    assert not missing, missing
    return rows


def write_md(rows):
    lines = [f"# Reonski Centar | {SOURCE}", "",
             "Boundary `work/regions/reonski-centar.json`. 26 targets, 26 resolved footprints, 343 street frames, all inside the boundary.",
             "The ledger `ledger.json` is the machine-readable source. This table is regenerated from it.", "",
             "|OSM|Address|Family|Anchor|Plan m|Frames|Positions|Sectors|Best stage|Status|Notes|", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in sorted(rows.items(), key=lambda x: (x[1]["family"], not x[1]["anchor"], -x[1]["frames"])):
        lines.append(f"|{k}|{r['address']}|{r['family']}|{'yes' if r['anchor'] else ''}|{r['length']} x {r['depth']}|{r['frames']}|"
                     f"{r['distinct_positions']}|{r['sectors']}|{r['best_stage']}|{r['status']}|{r['occlusions']}|")
    lines += ["", "## Families", ""]
    for fid, (title, ids) in FAMILIES.items():
        lines.append(f"* **{fid}** {title}. Anchor {ANCHORS[fid]}. Members {', '.join(ids)}.")
    (OUT/"register.md").write_text("\n".join(lines)+"\n", encoding="utf8")


if __name__ == "__main__":
    led = OUT/"ledger.json"
    rows = json.loads(led.read_bytes()) if led.exists() else seed()
    led.write_text(json.dumps(rows, ensure_ascii=False, indent=1)+"\n", encoding="utf8")
    write_md(rows)
    print(len(rows), "rows")
