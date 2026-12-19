"""Compile independently editable metric recipes from the frozen survey exports."""
from collections import Counter
import json, math
from concurrent.futures import ProcessPoolExecutor
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely.affinity import rotate
from backend.grammar.novo import MEMBERS, HERE, EXPORTS

OUT = EXPORTS
MASS = {"wall", "structure", "wing", "court corner", "corner mass", "stair bridge", "landing", "low hall"}
GLASS = {"pane", "window", "side window", "end window", "stair glazing", "end glazing"}
DECK = {"deck","balcony","end slab","balcony soffit","rail"}

def plan(rows,s):
    solids=[]
    for r in rows:
        x,y,z,w,h,d,_,tag=r[:8]
        if tag in MASS and min(w,d)>1 and h>s["height"]*.3:
            solids.append(rotate(box(x-w/2,-z-d/2,x+w/2,-z+d/2),r[10] if len(r)>10 else 0,use_radians=True))
    if not solids:
        for r in rows:
            if r[7]=="roofMesh":
                xyz=r[11]["xyz"]
                for i in range(0,len(xyz),9):
                    tri=Polygon([(xyz[j],-xyz[j+2]) for j in range(i,i+9,3)])
                    if tri.area>.001: solids.append(tri)
    body=unary_union(solids) if solids else box(-1,-1,1,1)
    for gap in (.15,.9,2,4,8):
        closed=body.buffer(gap,join_style=2).buffer(-gap,join_style=2)
        if closed.geom_type=="Polygon" and not closed.is_empty:
            body=closed
            break
    body=body.simplify(.65)
    if body.geom_type!="Polygon":body=body.convex_hull
    a,b,c,d=body.bounds
    return [[round((x-a)/(c-a)-.5,6),round((z-b)/(d-b)-.5,6)] for x,z in list(body.exterior.coords)[:-1]]

def compile_one(key):
    s=MEMBERS[key]
    stem=s["stem"]
    rows=json.loads((EXPORTS/stem/(stem+".json")).read_bytes())["boxes"]
    family=s["family"][3:]
    home=s["residential"]
    tags=Counter(r[7] for r in rows)
    def paint(names, fallback):
        totals=Counter()
        for r in rows:
            if r[7] in names:
                totals[r[6]]+=max(r[3:6])*sorted(r[3:6])[1]
        return list(bytes.fromhex(totals.most_common(1)[0][0][1:])) if totals else fallback
    wall=paint(MASS,[211,204,192])
    accent=paint({"blue cladding","brick","brick course","coloured wall","metal crown","panel","fascia","infill","spandrel"},wall)
    colors=dict(wall=wall,accent=accent,wall2=accent,parapet=paint({"parapet","precast panel","opaque infill","end parapet"},accent),
                frame=paint({"frame","mullion"},[100,95,89]),glass=paint(GLASS,[85,102,113]),
                rail=paint({"rail","picket"},[76,76,79]),roof=paint({"sheet","roof","metal crown","coping"},[117,106,98]))
    # Use upward-facing area rather than seam count for the roof finish.
    facets=Counter()
    for r in rows:
        if r[7]!="roofMesh":continue
        xyz=r[11]["xyz"]
        for i,col in enumerate(r[11]["colors"]):
            a,_,b,c,_,d,e,_,f=xyz[i*9:i*9+9]
            facets[col]+=abs((c-a)*(f-b)-(d-b)*(e-a))
    if facets:
        colors["roof"]=list(bytes.fromhex(facets.most_common(1)[0][0][1:]))
    colors["tile"]=colors["metal"]=colors["roof"]
    def elevation(axis,sign):
        cells=Counter()
        for r in rows:
            if r[7] not in GLASS|DECK:continue
            u,v=r[0]-s["centre"][0],r[2]-s["centre"][1]
            side=(u,v)[axis]
            if side*sign<s["native"][axis]*.14:continue
            if (r[5]>r[3]) != (axis==0):continue
            t=(v,u)[axis]
            cells[round(t/2.5),r[7] in DECK]+=1
        windows=sum(v for (_,deck),v in cells.items() if not deck)
        decks=sum(v for (_,deck),v in cells.items() if deck)
        if not home:
            strip={"fuel":"gallery_access_deck_strip","portal":"curtain_wall_strip","restaurant":"storefront_strip",
                   "market":"storefront_strip","wash":"curtain_wall_strip","chapel":"tall_narrow_window_strip",
                   "station":"ribbon_window_strip"}.get(family,"window_wing")
            seq=[strip,"inner_pier" if family!="chapel" else "pilaster"]
        else:
            window="window.twin" if windows/max(1,s["levels"])>s["size"][1-axis]/5 else "window.single"
            balcony="recessed_terrace_loggia_strip" if tags["enclosure"] else "cantilever_balcony_strip"
            if tags["planter"] and decks>windows:balcony="planter_terrace_strip"
            seq=[window]
            if decks:seq.append(balcony)
            if windows>decks*1.6 and decks:seq.append(window)
            if not windows and not decks:seq=["blind_wall_strip","tall_narrow_window_strip"]
            if tags["brick course"] or family.startswith("brick"):seq.append("brick_strip_with_slab_lines")
            elif tags["blue cladding"] or tags["metal crown"]:seq.append("metal_clad_strip")
            elif tags["flute"]:seq.append("divider_fin")
        return {"pattern":"("+" ".join(seq)+")*","observed":[windows,decks]}
    front=elevation(1,1)
    front["ground"]=("storefront_row" if family.startswith("shop") or family=="notch" else "residential_entrance_windows") if home else {
        "fuel":"pilotis_open_ground","chapel":"arcade_of_arches","portal":"glazed_showroom",
        "wash":"garage_doors_row","restaurant":"storefront_with_awnings","market":"storefront_row"
    }.get(family,"lobby_with_canopy_portal")
    roof="flat_parapet_coping"
    if tags["ridge"]:roof="hip"
    if tags["attic"] or tags["setback attic"]:roof="terraced_setback_roof"
    if tags["metal crown"] or tags["blue cladding"]:roof="sloped_metal_crown_roof"
    if family=="chapel":roof="dome"
    if family=="fuel":roof="flat_metal_fascia"
    # Retain actual assembly sizes and finish frequencies, independent of plot dimensions.
    def typical(tag, measure, default):
        samples=Counter(round(measure(r),3) for r in rows if r[7]==tag)
        return samples.most_common(1)[0][0] if samples else default
    def finishes(tags):
        count=Counter(r[6] for r in rows if r[7] in tags)
        return [list(bytes.fromhex(c[1:])) for c,_ in count.most_common(6)]
    signature=dict(
        reveal=typical("reveal",lambda r:min(r[3],r[5]),.08),
        sill=typical("sill",lambda r:r[4],.06),
        frame=typical("frame",lambda r:min(r[3],r[4],r[5]),.06),
        rail=typical("rail",lambda r:r[4],.055),
        bar=typical("picket",lambda r:min(r[3],r[5]),0),
        bar_height=typical("picket",lambda r:r[4],.56),
        bars_per_bay=round(tags["picket"]/max(1,tags["deck"] or tags["balcony"])),
        bay=typical("deck",lambda r:max(r[3],r[5]),3.2),
        glass=finishes(GLASS),infills=finishes({"planter","parapet","precast panel","infill","panel"}),
        sill_color=paint({"sill"},colors["frame"]),reveal_color=paint({"reveal"},wall),
        pane_width=typical("pane",lambda r:max(r[3],r[5]),1.2),
        divisions=max(1,round(tags["mullion"]/max(1,tags["pane"]))-1))
    # Measure repeat distances per axis, keeping balcony stacks separate
    # from ordinary lights. End walls and cores are never repeat candidates.
    def axis_layout(axis):
        lanes={}
        for r in rows:
            if r[7] not in GLASS|{"deck","balcony"}:continue
            yaw=r[10] if len(r)>10 else 0
            quarter=round(yaw/(math.pi/2))
            if abs(yaw-quarter*math.pi/2)>.045:continue
            if (r[3]>=r[5]) != ((axis==0) != bool(quarter%2)):continue
            lane=(r[8],round(r[2-axis],1),round(r[1],1),r[7])
            lanes.setdefault(lane,set()).add(round(r[axis],2))
        pitches=Counter()
        for row in lanes.values():
            xs=sorted(row)
            pitches.update(round(b-a,2) for a,b in zip(xs,xs[1:]) if 1.15<b-a<6)
        pitch=pitches.most_common(1)[0][0] if pitches else signature["bay"]
        return dict(pitch=pitch, maxGap=round(max(2.5,min(6,pitch*1.65)),3),
                    cadence=[v for v,_ in pitches.most_common(4)], laneCount=len(lanes))
    src=OUT/stem/"source"
    if not home:
        pitch=max((r[4] for r in rows if r[7]=="wall"),default=3.6)/s["levels"]
    elif s["kind"]=="bato":
        n=int(s["address"].split()[1])
        params=json.loads((src/"bato_review"/f"{n}-pose.json").read_bytes())["reg"]["params"]
        pitch=(params[6]-params[7])/(s["levels"]-1)
    else:
        n=json.loads((src/"settings.json").read_bytes())["address"]
        pitch=json.loads((src/f"fit{n}.json").read_bytes())["pitch"]
    layout=dict(width=axis_layout(0),depth=axis_layout(2),
        storeys=dict(generator=s["kind"],original=s["levels"],pitch=round(pitch,5)),
        balcony=dict(nominalWidth=signature["bay"],barPitch=round(signature["bay"]/max(4,signature["bars_per_bay"]-1),3)),
        roofParts=sorted(set(tags)&{"roof","eaves","ridge","chimney","roof flue","flue","coping","roof edge","sheet","roof seam","tile seam","standing seam","vent gap","flashing","gutter","exhaust","roof screen","outlet","stair head","hatch"}),
        interventions=dict(retainParent=True,inheritAnnex=True,hostOverlap=.015,returnDepth=round(max(1.0,signature["bay"]*.8),3)))
    recipe=dict(layout=layout,assembly=signature,id=key,number=10000+s["number"],title=s["address"],osm=s["osm"],era="late_socialist",
                size=s["size"],levels=[s["levels"]]*2,storey=round(min(4.5,max(2.85,(s["height"]-1)/s["levels"])),3),
                outline=plan(rows,s),colors=colors,front=front,back=elevation(1,-1),side=elevation(0,1),left=elevation(0,-1),roof=roof)
    recipe["class"]=("point_tower" if s["size"][0]<1.4*s["size"][1] else "long_slab_block") if home else "public_building"
    (OUT/stem/"recipe.json").write_text(json.dumps(recipe,indent=2,ensure_ascii=False),encoding="utf8")

if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(5) as pool:list(pool.map(compile_one,MEMBERS))
    print(len(MEMBERS),"address recipes")
