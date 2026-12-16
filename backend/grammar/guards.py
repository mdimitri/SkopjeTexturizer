"""Light-touch corrections after the grammar has generated physical fixtures."""

from ..models import FacadeElementPlacement


def returns(block):
    """Articulate blank cuts without turning service walls into rows of windows."""
    active = {
        e.facade_index
        for e in block.facade_elements
        if e.category not in ("Roof", "Surroundings")
    }
    count = 0
    for f in block.facades:
        if f.index in active or f.length < 0.55:
            continue
        n = max(1, round(block.levels or 1))
        for floor in range(n):
            for name, u, v, w, h, depth, c in [
                ("spandrel", 0.5, 0.92, 0.97, 0.055, 0.046, [166, 153, 133]),
                ("joint", 0.17, 0.45, 0.022, 0.88, 0.018, [92, 91, 85]),
                ("reveal", 0.56, 0.54, 0.42, 0.49, 0.034, [135, 139, 135]),
            ]:
                block.facade_elements.append(
                    FacadeElementPlacement(
                        id=f"{block.id}-return-{f.index}-{floor}-{name}",
                        model_id=f"return.{name}",
                        category="Trim",
                        family="trim",
                        facade_index=f.index,
                        u=u,
                        v=(floor + v) / n,
                        width=w * f.length,
                        height=h * block.height / n,
                        depth=depth,
                        rectangular=True,
                        color_rgb=c,
                        source="inferred",
                        surface_offset_m=0.01,
                    )
                )
        count += 1
    return count


def fixtures(block):
    """Keep opening frames on their host, remove coincident copies, retain layered trim."""
    lengths = {f.index: f.length for f in block.facades}
    seen = set()
    out = []
    fixed = 0
    for e in block.facade_elements:
        if e.category in ("Roof", "Surroundings") or e.mount == "roof":
            out.append(e)
            continue
        if (
            e.family in ("window", "door")
            and not e.outline_uv
            and 0 < e.u < 1
            and 0 < e.v < 1
        ):
            w = min(e.width, 2 * lengths[e.facade_index] * min(e.u, 1 - e.u))
            h = min(e.height, 2 * block.height * min(e.v, 1 - e.v))
            if w < e.width - 0.001 or h < e.height - 0.001:
                e.width, e.height = w, h
                fixed += 1
        key = (
            e.facade_index,
            e.model_id,
            e.variant,
            e.shape_code,
            e.u,
            e.v,
            e.width,
            e.height,
            e.depth,
            e.surface_offset_m,
            tuple(map(tuple, e.outline_uv)),
        )
        if key in seen:
            fixed += 1
            continue
        seen.add(key)
        out.append(e)
    block.facade_elements = out
    return fixed
