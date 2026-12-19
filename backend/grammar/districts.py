"""District programmes, neighbourhood placement and public space assembly."""

from shapely.geometry import Polygon
from shapely.ops import unary_union

from .cancellation import checkpoint, publish_blocks
from .commons import pilotis
from .node import Node

# Uppercase residential ensembles; lowercase programme or public space.
PLANS = {
    "lisice_green_axis": "TgT/RsR/PbP",
    "aerodrom_pairs": "PgP/TkT/RfR",
    "school_spine": "RsR/EpE/TbT",
    "twin_nurseries": "PkR/gTg/RkP",
    "central_sports": "RThR/PbfP/EsTE",
    "park_fingers": "TgRgT/PsPbk",
    "tower_gates": "TgT/PsP/TfT",
    "civic_belt": "RRR/sgh/TPP",
    "boulevard_schools": "TsPkT/RgfbR",
    "garden_courts": "EgE/PkP/EpE",
    "perimeter_islands": "EgP/EbE/PsE",
    "corner_towers": "TRT/gsg/TbT",
    "open_commons": "PgR/gbg/RkP",
    "stepped_edges": "SgS/PsP/SfS",
    "parallel_frames": "RgR/RhR/RbR",
    "court_chain": "EEg/Pks/gbE",
    "gateway_square": "TpT/EgE/RmR",
    "civic_corners": "sRT/Pgp/Thk",
    "split_forum": "PpR/Tug/RbP",
    "shared_threshold": "EmT/pgs/TRE",
    "linear_park": "RTE/ggg/ksP",
    "orchard_edge": "ogo/RkR/TbT",
    "sports_green": "TgP/bgf/RhT",
    "diagonal_gardens": "gPk/TgP/bRg",
    "school_meadow": "skg/ggP/RTR",
    "transit_grove": "TmT/ogo/PsP",
    "long_green": "PTgRP/RsgkT/PbgPR",
    "market_green": "PmR/ogp/RsT",
    "field_chain": "TbfR/PghP",
    "protected_play": "RkR/EyE/TgT",
    "campus_walk": "TuT/pxg/RhR",
    "library_axis": "PlP/TgT/RpR",
    "workshop_row": "Ruw/PxT/gfP",
    "garden_steps": "SgP/Sok/SbT",
    "hill_courts": "SoS/EgE/PsP",
    "arcade_lane": "Rmx/pgP/TsT",
    "courts_and_decks": "ExE/Pgp/TuT",
    "terrace_market": "SmS/PgP/RhR",
    "crossing_park": "PxT/pgp/TsP",
    "faculty_green": "uTw/pgx/PhP",
}
LOCAL = {
    "T": "tower_park_paired",
    "P": "shared_green_parallel",
    "R": "market_walk_ribbon",
    "S": "slope_terraced",
    "E": "shared_green_enclave",
}
CIVIC = {
    "s": "primary_school_court",
    "k": "garden_kindergarten",
    "u": "university_forum",
    "h": "sports_hall_gallery",
    "m": "terrace_mall",
    "l": "reading_rotunda",
    "w": "faculty_workshops",
}
OPEN = {
    "g": "garden",
    "o": "orchard",
    "p": "forum",
    "b": "basketball",
    "f": "futsal",
    "x": "passage",
    "y": "playground",
}


from .constellations import OUTLINES, plans

PLANS.update(plans())
ZONES = LOCAL | CIVIC | OPEN


def valid_zones(plan, zones):
    if not zones:
        return True
    if not plan:
        return False
    rows = zones.split("/")
    return (
        len(rows) == len(PLANS[plan].split("/"))
        and all(len(r) == len(PLANS[plan].split("/")[0]) for r in rows)
        and all(k in ZONES for r in rows for k in r)
        and any(k in LOCAL or k in CIVIC for r in rows for k in r)
    )


def generate_district(opts):
    from .urban_fit import assemble, place
    from .estates import estate

    plan = opts.pop("district")
    rows = (opts.pop("zones") or PLANS[plan]).split("/")
    nx, ny = len(rows[0]), len(rows)
    regular = plan not in OUTLINES
    sites = OUTLINES.get(plan) or [
        (i - nx / 2 + .5, j - ny / 2 + .5, 0, 1) for j in range(ny) for i in range(nx)
    ]
    root = Node("generic_district", "district",
                params=dict(district=plan, plan=rows, lots=0, exposed_m2=0, layout=[]))
    cells = assemble(opts, rows, sites, LOCAL, CIVIC, OPEN, regular)
    blocks, records, parks = [], [], []
    for c in cells:
        checkpoint()
        key = c["key"]
        root.params["layout"].append(dict(zone=key, centre=c["position"], rotation=c["angle"],
                                         mirrored=c["mirror"], buildings=len(c["parts"])))
        if key in OPEN:
            use = opts["amenity"] if key=="g" and opts["amenity"] not in ("","off") else OPEN[key]
            parks.append((*c["position"],opts["yard_scale"],use))
            continue
        place(c,nx)
        publish_blocks(c["k"], c["parts"])
        root.children.append(c["child"])
        for k in ("lots","exposed_m2"):
            root.params[k]+=c["child"].params[k]
        opts["adjustments"].extend(c["fixes"])
        blocks.extend(c["parts"])
        records.extend(c["edits"])
    housing = [p for c in cells if c["key"] in LOCAL for p in c["parts"]]
    site = estate(blocks,dict(opts,urban_grid=regular,housing=housing),parks,True)
    if opts["lift"]:
        pilotis(site,blocks,opts["lift"])
    body = unary_union([Polygon(b.footprint_local).buffer(0) for b in blocks])
    ground = sum(Polygon(r[0],r[1:]).area for r in site["grass"])
    root.params.update(site=site, centres=[c["position"] for c in cells],
                       coverage=round(body.area/max(1,ground),4),area_m2=round(ground),
                       skyline=opts["skyline"],district_fit=opts["district_fit"])
    return root,blocks,records
