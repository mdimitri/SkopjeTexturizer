"""Joinery nested inside elements and coordinated alteration/streetscape finishes."""

from .node import Node, Provenance

# (position along width and height, width and height in metres; None spans the opening)
DETAILS = {
    "window": [
        ("drip", 0.5, 0.02, None, 0.035),
        ("meeting_rail", 0.5, 0.72, None, 0.038),
        ("glazing_bar", 0.5, 0.5, 0.036, None),
        ("latch", 0.46, 0.43, 0.045, 0.15),
        ("side_bead", 0.04, 0.5, 0.025, None),
        ("head_track", 0.5, 0.97, None, 0.05),
        ("weather_strip", 0.96, 0.5, 0.022, None),
        ("sash_stop", 0.63, 0.69, 0.08, 0.04),
    ],
    "door": [
        ("threshold", 0.5, 0.015, None, 0.044),
        ("pull", 0.81, 0.47, 0.038, 0.34),
        ("kick_plate", 0.5, 0.1, None, 0.14),
        ("transom", 0.5, 0.81, None, 0.052),
        ("lock", 0.8, 0.37, 0.075, 0.09),
        ("letter_slot", 0.5, 0.55, 0.31, 0.06),
        ("hinge_top", 0.04, 0.84, 0.042, 0.11),
        ("hinge_bottom", 0.04, 0.16, 0.042, 0.11),
    ],
    "projection": [
        ("handrail", 0.5, 0.97, None, 0.045),
        ("shoe", 0.5, 0.05, None, 0.065),
        ("baluster", 0.33, 0.5, 0.036, None),
        ("baluster_pair", 0.67, 0.5, 0.036, None),
        ("bracket", 0.16, 0.11, 0.08, 0.12),
        ("edge_return", 0.96, 0.5, 0.04, None),
        ("midrail", 0.5, 0.49, None, 0.035),
        ("base_fixing", 0.83, 0.11, 0.08, 0.12),
    ],
}
FINISH = {
    "original": (1.0, 1.0, [220, 219, 206]),
    "anodised": (0.83, 0.72, [92, 99, 104]),
    "timber": (1.24, 1.35, [127, 88, 58]),
    "bronze": (1.15,1.22,[139,103,68]),
    "enamel": (1.07, 1.15, [222, 228, 230]),
}
TREATMENTS = {"baseline": (1.0, 1.0), "lightweight": (0.69, 1.14), "weathered": (1.16, 0.79), "retrofit": (1.42, 0.97)}


def section(tree, style, library):
    """Use a coordinated construction section for volumes, elements and site pieces."""
    if not style:
        return
    from .atlas import FINISHES

    factor, offset, _ = FINISHES[style]
    for node in tree.walk():
        if node.provenance.source == "observed":
            continue
        variant = node.type + "_" + style
        if node.level not in ("element", "volume", "surroundings") or variant not in library.types:
            continue
        node.type = variant
        if node.level == "element":
            node.thickness *= factor
            node.depth += offset * 0.15
        elif node.level == "volume":
            node.params["section"] = style
            for wall in node.children:
                if wall.level == "face":
                    for cell in wall.walk():
                        if cell.level == "cell" and cell.provenance.source != "observed":
                            cell.depth += offset if cell.children else 0
        else:
            for child in node.walk():
                if child.level == "element":
                    child.thickness *= factor
                    child.depth += offset * 0.5


def trim(tree, detail, finish, site_finish):
    gauge, projection, color = FINISH[finish]
    for part in list(tree.walk()):
        if part.level == "surroundings" and site_finish != "baseline" and part.type.startswith("around."):
            apply_finish(part, site_finish)
        if part.level != "element":
            continue
        family = part.params.get("family")
        if not detail or family not in DETAILS or part.provenance.source == "observed":
            continue
        if min(part.size) < 0.45:
            continue
        for tag, x, y, w, h in DETAILS[family][: detail * 2]:
            if finish!='original':tag+='_'+finish
            width, height = part.size
            dims = [min(width, w * gauge) if w else width, min(height, h * gauge) if h else height]
            anchors = ["start" if w else "stretch", "start" if h else "stretch"]
            inset = [max(0, min(s - a, s * r - a / 2)) for s, a, r in zip(part.size, dims, (x, y))]
            part.children.append(
                Node(
                    "detail." + tag,
                    "detail",
                    size=dims,
                    anchor=anchors,
                    inset=inset,
                    depth=part.thickness + 0.002,
                    thickness=0.027 * projection,
                    paint="hardware",
                    palette={"hardware": color},
                    params={"family": "trim", "model_id": "detail." + tag, "rectangular": True},
                    provenance=Provenance("generated"),
                )
            )


def apply_finish(node, name, recursive=True):
    scale, tint = TREATMENTS[name]
    for part in node.walk() if recursive else [node]:
        part.thickness *= scale
        part.palette = {
            k: [min(255, round(v * tint)) for v in c] if isinstance(c, list) else c for k, c in part.palette.items()
        }
        part.params["treatment"] = name
