"""Parametric add-ons. Local x/y fractions are relative to the host bay, depth is in metres."""

from functools import lru_cache

from .node import Node, Provenance

# type, host, width, height, bottom, projection, horizontal centre
FAMILIES = {
    "shade": ("window", 0.86, 0.13, 0.81, 0.41, 0.5),
    "guard": ("balcony", 0.94, 0.27, 0.12, 0.12, 0.5),
    "sill": ("window", 0.74, 0.09, 0.19, 0.19, 0.50),
    "screen": ("balcony", 0.22, 0.84, 0.06, 0.18, 0.16),
    "vent": ("wall", 0.30, 0.16, 0.71, 0.05, 0.67),
    "planter": ("balcony", 0.63, 0.19, 0.08, 0.28, 0.45),
    "service": ("wall", 0.21, 0.38, 0.16, 0.17, 0.19),
    "hood": ("entrance", 0.89, 0.12, 0.80, 0.62, 0.50),
    "shutter": ("window", 0.26, 0.62, 0.21, 0.08, 0.79),
    "transom": ("window", 0.68, 0.17, 0.68, 0.07, 0.50),
    "kickplate": ("entrance", 0.61, 0.14, 0.025, 0.035, 0.50),
    "awning": ("ground", 0.96, 0.14, 0.71, 0.55, 0.50),
    "rail": ("stair", 0.77, 0.23, 0.17, 0.095, 0.50),
    "relief": ("blind", 0.67, 0.66, 0.18, 0.13, 0.50),
    "cornice": ("top", 1, 0.14, 0.85, 0.25, 0.50),
}
SYSTEMS = (
    "fins",
    "louvres",
    "cassette",
    "lattice",
    "steps",
    "frame",
    "comb",
    "perforated",
)
PROFILES = ("slim", "deep", "paired", "offset", "split", "dense", "wide", "taper")
KITS = {
    f"{system}_{family}": (system, family) for family in FAMILIES for system in SYSTEMS
}
PALETTE = (
    [196, 192, 178],
    [103, 116, 124],
    [150, 78, 50],
    [224, 214, 177],
    [67, 98, 107],
    [150, 148, 136],
    [191, 157, 86],
    [72, 76, 80],
)


@lru_cache(None)
def panels(kit, profile):
    system, family = KITS[kit]
    _, w, h, y, d, c = FAMILIES[family]
    idx = PROFILES.index(profile)
    n = (3, 4, 2, 5, 6, 9, 7, 8)[idx]
    d *= (0.62, 1.35, 1, 0.85, 1.1, 0.94, 1.18, 1.22)[idx]
    w = min(0.99, w * (0.88, 0.95, 0.98, 0.79, 0.96, 0.93, 1.08, 0.91)[idx])
    x = min(1 - w, max(0, c - w / 2 + (0.105 if idx == 3 else 0)))
    out = []

    def add(a, b, l, t, z=1):
        out.append((x + a * w, y + b * h, l * w, t * h, d * z))

    if system == "frame":
        add(0, 0, 1, 0.12)
        add(0, 0.88, 1, 0.12)
        for i in range(n):
            add(i * 0.94 / (n - 1), 0.12, 0.06, 0.76)
    elif system == "cassette":
        for i in range(n):
            add((i + 0.025) / n, 0, 0.95 / n, 1, 1 if i % 2 else 0.65)
    elif system == "louvres":
        for i in range(n):
            add(0, (i + 0.18) / n, 1, 0.52 / n)
    elif system == "lattice":
        for i in range(n):
            add((i + 0.4) / n, 0, 0.2 / n, 1)
        for i in range(3):
            add(0, i * 0.47, 1, 0.06, 0.72)
    elif system == "steps":
        for i in range(n):
            add(i / n, 0, 1 / n, 0.45 + 0.55 * (i + 1) / n)
    elif system == "comb":
        add(0, 0.81, 1, 0.19)
        for i in range(n):
            add(i / n, 0, 0.36 / n, 0.81)
    elif system == "perforated":
        for i in range(n):
            for j in range(3):
                if (i + j) % 2 == 0:
                    add(i / n, j / 3, 0.88 / n, 0.3)
    else:
        for i in range(n):
            add((i + 0.25) / n, 0, 0.36 / n, 1, 0.6 + 0.4 * (i + 1) / n)
    return tuple(out)


def components(kit, profile):
    for i, (x, y, w, h, d) in enumerate(panels(kit, profile)):
        yield {
            "type": kit + "." + profile,
            "uv": [x, y, w, h],
            "size": [1, 1],
            "x": ["start", 0],
            "y": ["start", 0],
            "thick": d,
            "out": 0.018,
            "color": list(PALETTE[(PROFILES.index(profile) + i % 2) % 8]),
        }


@lru_cache(None)
def extras():
    # Keep one rate per family during sampling. The catalogue also supports direct picks.
    result = {}
    for kit, (_, family) in KITS.items():
        host = FAMILIES[family][0]
        if host not in (
            "window",
            "wall",
            "balcony",
            "ground",
            "entrance",
            "stair",
            "blind",
        ):
            continue
        for profile in PROFILES:
            result[f"10.9.{kit}_{profile}"] = {
                "on": host,
                "scope": "flat",
                "rate": 0.08,
                "one_of": "resident_fixture",
                "parts": list(components(kit, profile)),
                "kit": kit,
            }
    return result


def register(lib):
    for kit in KITS:
        for profile in PROFILES:
            lib.types[kit + "." + profile] = {
                "level": "element",
                "title": profile.title() + " " + kit.replace("_", " "),
            }
        lib.lists["operations"].append(
            {"id": "mount_" + kit, "title": "Mount " + kit.replace("_", " ")}
        )
    for name in extras():
        short = name[5:]
        lib.lists["modifications"].append(
            {"id": short, "section": "10.9", "title": short.replace("_", " ")}
        )


def mount(tree, kit, profile="slim", interval=1, allowed=None):
    """Attach the kit only to compatible cells, with one active kit per cell."""
    family = KITS[kit][1]
    host = FAMILIES[family][0]
    count = placed = 0
    for cell in list(tree.walk()):
        if (
            cell.level != "cell"
            or cell.provenance.source == "observed"
            or any(c.provenance.source == "observed" for c in cell.children)
        ):
            continue
        kinds = {c.params.get("family") for c in cell.children}
        eligible = (
            host in ("top", "ground")
            or host == "wall"
            or (host == "window" and "window" in kinds)
            or (
                host == "balcony"
                and ("projection" in kinds or cell.type.startswith("balcony."))
            )
            or (host == "entrance" and "door" in kinds)
            or (host == "blind" and "window" not in kinds)
            or (host == "stair" and "window" in kinds)
        )
        if allowed is not None and id(cell) not in allowed:
            continue
        if "hosts" in cell.params:
            eligible = host in cell.params["hosts"]
        if not eligible or min(cell.size) < 0.45:
            continue
        count += 1
        if (count - 1) % max(1, interval):
            continue
        placed += 1
        cell.children = [n for n in cell.children if not n.params.get("kit")]
        for part in components(kit, profile):
            x, y, w, h = part["uv"]
            W, H = cell.size
            cell.children.append(
                Node(
                    part["type"],
                    "element",
                    size=[w * W, h * H],
                    anchor=["start", "start"],
                    inset=[x * W, y * H],
                    depth=0.018,
                    thickness=part["thick"],
                    paint="infill",
                    palette={"infill": part["color"]},
                    params={
                        "kit": kit,
                        "rectangular": True,
                        "model_id": part["type"],
                        "family": "trim",
                    },
                    provenance=Provenance("generated"),
                )
            )
    return placed


def install(operation):
    def make(kit):
        def apply(root, path, profile="slim", interval=1):
            from .modifications import survey, unroll

            target = root.at(path)
            # Locate the actual top and bottom floors before mounting on repeated bays.
            for face in [n for n in target.walk() if n.level == "face"]:
                width, height = face.size
                if min(width, height) <= 0:
                    continue
                resolved = unroll(face, width, height)
                face.children = resolved.children
                index = face.params.setdefault("index", 0)
                volume = Node("generic_volume", "volume", children=[face])
                for spot in survey(
                    volume, {index: width}, height, max(1, round(height / 3))
                ):
                    spot.cell.params["hosts"] = sorted(spot.kinds)
            mount(target, kit, profile, interval)

        apply.__name__ = "mount_" + kit
        apply.__doc__ = (
            "Fit "
            + kit.replace("_", " ")
            + " to compatible bays at the selected spacing."
        )
        operation(apply)

    for kit in KITS:
        make(kit)
