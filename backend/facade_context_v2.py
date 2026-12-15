"""City-Scale Cross-Building Architectural Context & Sibling Recovery Engine (v2).

Mines rich structural, volumetric, and material context across neighboring similar
buildings in a scene/district so every building benefits from its clearest siblings:
1. Architectural DNA embedding (geometry, Lab palette, crown, parapets, 3D relief, grammar).
2. Weighted sibling graph linking buildings in the same complex / urban typology.
3. Five non-destructive cross-building recovery passes:
   - Occluded / tree-covered face sibling transplant (full relief + openings + trims).
   - Sparse-photo 3D volumetric relief inheritance (gives 1-photo buildings true 3D depth).
   - Sibling crown & vivid corner cladding recovery (fixes top-clipped / backlit towers).
   - Sibling sunlit palette & parapet harmonization (rescues shadowed / glare-washed blocks).
   - Full architectural replica synthesis for zero-observation neighbor buildings.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math

import cv2
import numpy as np

from .facade_relief import apply_relief_sections, outline_from_profiles
from .models import FacadeElementPlacement, FacadePiece, FacadeReliefSection


@dataclass
class _BuildingDNA:
    building: object
    height_m: float
    levels: int
    centroid: tuple[float, float]
    max_face_len: float
    wall_rgb: np.ndarray | None = None
    wall_lab: np.ndarray | None = None
    mean_coverage: float = 0.0
    crown: tuple[float, list[int]] | None = None  # (v0, rgb)
    corner_rgb: list[int] | None = None
    parapet_rgb: list[int] | None = None
    fitted_count: int = 0
    obs_faces: list = field(default_factory=list)


def _rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    arr = np.clip(np.asarray(rgb, dtype=np.float32), 0, 255).astype(np.uint8).reshape(1, 1, 3)
    return cv2.cvtColor(arr, cv2.COLOR_RGB2LAB)[0, 0].astype(np.float32)


def _extract_dna(b) -> _BuildingDNA:
    h = max(2.5, float(b.height))
    lvls = max(1, min(32, int(round(b.levels or h / 3.1))))
    faces = b.facades or []
    max_len = max((f.length for f in faces), default=10.0)
    covs = [float(f.coverage or 0.0) for f in faces]
    mean_cov = float(np.mean(covs)) if covs else 0.0

    # Wall color from well-observed faces.
    w_cols = [np.asarray(f.main_color_rgb, dtype=np.float32) for f in faces if f.main_color_rgb and (f.coverage or 0.0) >= 0.25]
    if not w_cols:
        w_cols = [np.asarray(f.main_color_rgb, dtype=np.float32) for f in faces if f.main_color_rgb]
    wall_rgb = np.median(w_cols, axis=0).astype(np.float32) if w_cols else None
    wall_lab = _rgb_to_lab(wall_rgb) if wall_rgb is not None else None

    # Crown signature.
    crown = None
    best_ccov = -1.0
    for f in faces:
        c_pcs = [p for p in (f.pieces or []) if p.v1 >= 0.99 and 0.58 <= p.v0 <= 0.94]
        if c_pcs and f.main_color_rgb:
            c_col = np.asarray(c_pcs[0].color_rgb, dtype=np.float32)
            m_col = np.asarray(f.main_color_rgb, dtype=np.float32)
            if float(np.linalg.norm(c_col - m_col)) >= 22.0 and (f.coverage or 0.0) > best_ccov:
                best_ccov = float(f.coverage or 0.0)
                crown = (float(c_pcs[0].v0), list(c_pcs[0].color_rgb))

    # Vivid corner pilaster signature.
    cp_cols = [
        np.asarray(e.color_rgb, dtype=np.float32)
        for e in (b.facade_elements or [])
        if "-cornerpil-" in e.id and float(np.ptp(e.color_rgb)) >= 22.0
    ]
    corner_rgb = np.clip(np.rint(np.median(cp_cols, axis=0)), 0, 255).astype(int).tolist() if cp_cols else None

    # Vivid balcony parapet signature.
    bal_cols = [
        np.asarray(e.color_rgb, dtype=np.float32)
        for e in (b.facade_elements or [])
        if "-balparapet" in e.id and e.source_camera_ids and float(np.ptp(e.color_rgb)) >= 20.0
    ]
    parapet_rgb = np.clip(np.rint(np.median(bal_cols, axis=0)), 0, 255).astype(int).tolist() if bal_cols else None

    fitted_elems = [e for e in (b.facade_elements or []) if e.source == "fitted" and e.family in ("window", "projection", "door")]
    obs_faces = []
    for f in faces:
        f_fit = [e for e in fitted_elems if e.facade_index == f.index]
        if (f.coverage or 0.0) >= 0.42 and len(f_fit) >= 4:
            obs_faces.append(f)

    return _BuildingDNA(
        building=b,
        height_m=h,
        levels=lvls,
        centroid=tuple(b.centroid_local),
        max_face_len=max_len,
        wall_rgb=wall_rgb,
        wall_lab=wall_lab,
        mean_coverage=mean_cov,
        crown=crown,
        corner_rgb=corner_rgb,
        parapet_rgb=parapet_rgb,
        fitted_count=len(fitted_elems),
        obs_faces=obs_faces,
    )


def _sibling_score(a: _BuildingDNA, b: _BuildingDNA) -> float:
    """Compute architectural sibling compatibility score (> 0 means valid sibling)."""
    dist = math.dist(a.centroid, b.centroid)
    if dist > 380.0:
        return -1.0
    lvl_ratio = a.levels / float(max(1, b.levels))
    h_ratio = a.height_m / float(max(2.0, b.height_m))
    if not (0.68 <= lvl_ratio <= 1.48) or not (0.68 <= h_ratio <= 1.48):
        return -1.0
    if (a.levels <= 3 and b.levels >= 6) or (a.levels >= 7 and b.levels <= 3):
        return -1.0

    # Chromatic Lab distance when both have meaningful coverage.
    color_pen = 0.0
    if a.wall_lab is not None and b.wall_lab is not None and a.mean_coverage >= 0.25 and b.mean_coverage >= 0.30:
        de = float(np.linalg.norm(a.wall_lab - b.wall_lab))
        if de > 32.0:
            return -1.0
        color_pen = 1.1 * de

    len_ratio = a.max_face_len / max(b.max_face_len, 1.0)
    aspect_bonus = 18.0 if 0.72 <= len_ratio <= 1.38 else 0.0
    score = (
        100.0
        - 0.14 * dist
        - 38.0 * abs(math.log(max(0.2, h_ratio)))
        - color_pen
        + aspect_bonus
        + 15.0 * min(1.0, b.mean_coverage)
    )
    return score


def _offset_at_pieces(pieces: list[FacadePiece], u: float, v: float) -> float:
    for p in pieces:
        if p.u0 - 1e-4 <= u <= p.u1 + 1e-4 and p.v0 - 1e-4 <= v <= p.v1 + 1e-4:
            return float(p.offset_m)
    return 0.0


OPENINGS = ("window", "projection", "door")


def _hidden(face, u, v, width, height):
    grid = getattr(face, "_visibility_v2", None)
    if grid is None:
        return False
    h,w = grid.shape
    sample = grid[max(0,int((1-v-height/2)*h)):math.ceil((1-v+height/2)*h),
                  max(0,int((u-width/2)*w)):math.ceil((u+width/2)*w)]
    return bool(sample.size and sample.mean() < .18)


def _fill_gaps(b, face, donor, df, full=False):
    occupied = [e for e in b.facade_elements if e.facade_index == face.index and e.mount == "facade"
                and (e.family in OPENINGS or e.source == "manual")]
    details = {}
    parent = None
    for part in donor.facade_elements:
        if part.family in OPENINGS:
            parent = part
        elif (parent and part.source == "inferred" and part.family == "trim"
              and part.facade_index == df.index and part.mount == "facade"
              and abs(part.u-parent.u)*df.length <= .6*parent.width
              and abs(part.v-parent.v)*donor.height <= .75*parent.height):
            details.setdefault(parent.id, []).append(part)
    count = 0
    for e in donor.facade_elements:
        if e.facade_index != df.index or e.mount != "facade" or e.source != "fitted" or e.family not in OPENINGS:
            continue
        # Repeat the observed sequence at physical scale and crop at end piers.
        ratio = face.length / df.length
        scale = ratio if .72 <= ratio <= 1.38 else 1.
        for tile in range(math.ceil(ratio/scale)):
            u = (tile+e.u)*scale/ratio
            width = e.width*scale
            height = e.height*b.height/donor.height
            if u+width/(2*face.length) > 1 or u-width/(2*face.length) < 0:
                continue
            if not full and not _hidden(face,u,e.v,width/face.length,height/b.height):
                continue
            if any(abs(u-o.u)*face.length < (width+o.width)/2+.08 and
                   abs(e.v-o.v)*b.height < (height+o.height)/2+.05 for o in occupied):
                continue
            for part in [e, *details.get(e.id, [])]:
                pu = (tile+part.u)*scale/ratio
                if not 0 <= pu <= 1:
                    continue
                item = part.model_copy(update=dict(id=f"{b.id}-gap-{face.index}-{len(b.facade_elements)}",
                    facade_index=face.index,u=pu,width=part.width*scale,height=part.height*b.height/donor.height,
                    outline_uv=[[(tile+x)*scale/ratio,y] for x,y in part.outline_uv],
                    source="inferred",source_camera_ids=[],fit_confidence=.35,
                    surface_offset_m=_offset_at_pieces(face.pieces,pu,part.v)))
                b.facade_elements.append(item)
                if part is e:
                    occupied.append(item)
            count += 1
    return count


def _transplant_face(
    target_b,
    target_face,
    donor_b,
    donor_face,
    scale_widths: bool = True,
) -> int:
    """Transplant a clear sibling face's full 3D relief, pieces, and architectural elements."""
    t_h = max(2.0, float(target_b.height))
    d_h = max(2.0, float(donor_b.height))
    len_ratio = target_face.length / max(donor_face.length, 0.5)
    h_ratio = t_h / d_h

    if not .72 <= len_ratio <= 1.38 or any(
        e.source == "manual" and e.facade_index == target_face.index for e in target_b.facade_elements
    ):
        added = _fill_gaps(target_b,target_face,donor_b,donor_face,full=True)
        if added and (not target_face.pieces or not target_face.coverage):
            target_face.main_color_rgb = donor_face.main_color_rgb
            target_face.pieces = [FacadePiece(u0=0,u1=1,v0=0,v1=1,offset_m=0,
                color_rgb=donor_face.main_color_rgb or [205,200,192],coverage=0)]
        return added

    # Remove old non-manual elements on target_face.
    target_b.facade_elements = [
        e for e in target_b.facade_elements
        if e.facade_index != target_face.index or e.source == "manual" or e.mount != "facade"
    ]

    if donor_face.main_color_rgb:
        target_face.main_color_rgb = list(donor_face.main_color_rgb)
    if donor_face.floor_edges_v:
        target_face.floor_edges_v = list(donor_face.floor_edges_v)

    target_face.pieces = [
        FacadePiece(
            u0=p.u0, u1=p.u1, v0=p.v0, v1=p.v1,
            offset_m=p.offset_m,
            color_rgb=list(p.color_rgb),
            coverage=target_face.coverage,
        )
        for p in (donor_face.pieces or [])
    ]
    target_face.relief_sections = [
        FacadeReliefSection(
            u0=s.u0, u1=s.u1, v0=s.v0, v1=s.v1,
            offset_m=s.offset_m,
            source_camera_ids=[],
        )
        for s in (donor_face.relief_sections or [])
    ]

    donor_elems = [
        e for e in (donor_b.facade_elements or [])
        if e.mount == "facade" and e.facade_index == donor_face.index
    ]
    seq = len(target_b.facade_elements)
    added = 0
    for e in donor_elems:
        new_w = e.width * (len_ratio if scale_widths else 1.0)
        new_h = e.height * h_ratio
        # Keep window/balcony widths realistic when length ratio differs moderately.
        if e.family in ("window", "projection", "door"):
            new_w = float(np.clip(new_w, 0.45, max(e.width * 1.25, 4.5)))
        off = e.surface_offset_m
        if off is None and target_face.pieces:
            off = _offset_at_pieces(target_face.pieces, e.u, e.v)
        target_b.facade_elements.append(e.model_copy(update={
            "id": f"{target_b.id}-ctx-{target_face.index}-{seq + added}",
            "facade_index": target_face.index,
            "width": round(float(new_w), 4),
            "height": round(float(new_h), 4),
            "surface_offset_m": off,
            "source_camera_ids": [],
            "source": "inferred",
            "fit_confidence": 0.42,
        }))
        added += 1
    return added


def _consensus(siblings, attribute):
    votes = [(getattr(s,attribute),max(.05,s.mean_coverage)) for s in siblings
             if getattr(s,attribute) is not None]
    if not votes:
        return None
    colors,weights = zip(*votes)
    rgb = np.asarray(colors,float)
    center = np.median(rgb,axis=0)
    good = np.linalg.norm(rgb-center,axis=1) <= 45
    if not good.any():
        return None
    return np.rint(np.average(rgb[good],axis=0,weights=np.asarray(weights)[good])).astype(int)


def city_wall_prior(dnas) -> np.ndarray | None:
    """City-wide prior: coverage-weighted Lab-median wall colour of well observed buildings."""
    votes = [(d.wall_lab, d.mean_coverage) for d in dnas if d.wall_lab is not None and d.mean_coverage >= .25]
    if len(votes) < 2:
        return None
    labs = np.asarray([v[0] for v in votes])
    med = np.median(labs, axis=0)
    good = np.linalg.norm(labs - med, axis=1) <= 30
    if good.sum() < 2:
        return None
    lab = np.average(labs[good], axis=0, weights=[max(.05, v[1]) for v, g in zip(votes, good) if g])
    rgb = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8).reshape(1, 1, 3), cv2.COLOR_LAB2RGB)[0, 0]
    return rgb.astype(int)


def apply_city_prior(b, prior) -> bool:
    """Give a never-observed, colourless building the city prior wall colour (inferred, flat)."""
    if prior is None or not b.facades or any(f.coverage or f.pieces or f.main_color_rgb for f in b.facades):
        return False
    for f in b.facades:
        f.main_color_rgb = prior.tolist()
        f.pieces = [FacadePiece(u0=0, u1=1, v0=0, v1=1, offset_m=0, color_rgb=prior.tolist(), coverage=0)]
    return True


def enrich_neighborhood_v2(buildings: list, target_ids: set[str] | None = None) -> list:
    """Run all 5 cross-building sibling context recovery passes across a v2 building scene.

    Returns the list of modified BuildingPrism objects.
    """
    if len(buildings) < 2:
        return []

    dnas = {b.id: _extract_dna(b) for b in buildings}
    donors = [d for d in dnas.values() if d.fitted_count >= 4 and len(d.obs_faces) >= 1]
    prior = city_wall_prior(list(dnas.values()))
    updated_ids: set[str] = set()
    for b in buildings:
        if (target_ids is None or b.id in target_ids) and apply_city_prior(b, prior):
            updated_ids.add(b.id)
    if not donors:
        return [b for b in buildings if b.id in updated_ids]

    for b in buildings:
        if target_ids is not None and b.id not in target_ids:
            continue
        if not b.facades:
            continue
        dna = dnas[b.id]

        # Find ranked architectural siblings for this building.
        sibs = []
        for cand in donors:
            if cand.building.id == b.id:
                continue
            sc = _sibling_score(dna, cand)
            if sc > 0:
                sibs.append((sc, cand))
        if not sibs:
            continue
        sibs.sort(key=lambda item: -item[0])
        top_sibs = [c for _, c in sibs[:4]]
        wall = _consensus(top_sibs,"wall_rgb")
        corner = _consensus(top_sibs,"corner_rgb")
        panel = _consensus(top_sibs,"parapet_rgb")

        modified = False

        # --- Pass 1: Zero-observation building full sibling synthesis ---
        if dna.fitted_count == 0 and not any(f.coverage for f in b.facades):
            for face in b.facades:
                if face.length < 3.0:
                    continue
                # Pick sibling face with closest length ratio.
                cand_faces = [
                    (abs(math.log(max(0.2, face.length / max(df.length, 0.5)))) - 0.35 * (df.coverage or 0.0), s.building, df)
                    for s in top_sibs
                    for df in s.obs_faces
                ]
                if not cand_faces:
                    continue
                cand_faces.sort(key=lambda item: item[0])
                _, d_bldg, d_face = cand_faces[0]
                if _transplant_face(b, face, d_bldg, d_face, scale_widths=True) > 0:
                    modified = True
            if modified:
                b.status = "reconstructed"
                profiles = [sorted((p.u0, p.u1, p.offset_m) for p in f.pieces if p.v1 >= 0.99) for f in b.facades]
                roof = outline_from_profiles(b.facades, profiles)
                if roof:
                    b.fitted_footprint_local = roof
                updated_ids.add(b.id)
            continue

        # --- Pass 2: Occluded / Tree-Covered Face Sibling Transplant ---
        for face in b.facades:
            if face.length < 3.5:
                continue
            f_cov = float(face.coverage or 0.0)
            f_obs = sum(
                1 for e in b.facade_elements
                if e.facade_index == face.index and e.source == "fitted" and e.family in ("window", "projection", "door")
            )
            # Only transplant onto heavily occluded / sparse faces (never overwrite well-observed faces!).
            if f_cov >= .97:
                continue
            best_df = None
            best_db = None
            best_fsc = -1e9
            for s in top_sibs:
                for df in s.obs_faces:
                    ratio = face.length / max(df.length, 0.5)
                    if not (.35 <= ratio <= 3):
                        continue
                    fsc = 100.0 * float(df.coverage or 0.0) - 45.0 * abs(1.0 - ratio)
                    if df.relief_sections:
                        fsc += 18.0
                    if fsc > best_fsc:
                        best_fsc, best_db, best_df = fsc, s.building, df
            if best_df is not None and best_db is not None:
                if f_cov or f_obs or any(e.source=="manual" and e.facade_index==face.index for e in b.facade_elements):
                    modified |= bool(_fill_gaps(b, face, best_db, best_df))
                elif _transplant_face(b, face, best_db, best_df, scale_widths=True) > 0:
                    modified = True

        # --- Pass 3: Sparse-Photo 3D Volumetric Relief Inheritance ---
        for face in b.facades:
            if face.relief_sections or face.length < 5.0:
                continue
            if len(face.source_camera_ids or []) > 2 and (face.coverage or 0.0) >= 0.55:
                continue
            # Look for a sibling face of matching length with strong measured 3D relief.
            for s in top_sibs:
                match_df = next(
                    (
                        df for df in s.obs_faces
                        if df.relief_sections
                        and 0.80 <= (face.length / max(df.length, 0.5)) <= 1.25
                        and max(abs(rs.offset_m) for rs in df.relief_sections) >= 0.50
                    ),
                    None,
                )
                if match_df is not None:
                    face.relief_sections = [
                        FacadeReliefSection(
                            u0=rs.u0, u1=rs.u1, v0=rs.v0, v1=rs.v1,
                            offset_m=rs.offset_m, source_camera_ids=[],
                        )
                        for rs in match_df.relief_sections
                    ]
                    if face.pieces:
                        face.pieces = apply_relief_sections(face.pieces, face.relief_sections)
                        for e in b.facade_elements:
                            if e.mount == "facade" and e.facade_index == face.index and e.source != "manual":
                                e.surface_offset_m = _offset_at_pieces(face.pieces, e.u, e.v)
                    modified = True
                    break

        # --- Pass 4: Sibling Crown & Vivid Corner Cladding Recovery ---
        if dna.crown is None:
            sib_crowns = [s.crown for s in top_sibs if s.crown is not None]
            if sib_crowns:
                ref_v0, ref_rgb = np.median([x[0] for x in sib_crowns]), np.median([x[1] for x in sib_crowns],axis=0).astype(int).tolist()
                for face in b.facades:
                    if not face.pieces:
                        continue
                    has_c = any(p.v1 >= 0.99 and 0.58 <= p.v0 <= 0.94 for p in face.pieces)
                    if not has_c:
                        new_pcs = []
                        for p in face.pieces:
                            if p.v1 <= ref_v0 + 1e-4:
                                new_pcs.append(p)
                            elif p.v0 >= ref_v0 - 1e-4:
                                new_pcs.append(p.model_copy(update={"color_rgb": list(ref_rgb)}))
                            else:
                                new_pcs.append(p.model_copy(update={"v1": ref_v0}))
                                new_pcs.append(p.model_copy(update={"v0": ref_v0, "color_rgb": list(ref_rgb)}))
                        face.pieces = new_pcs
                        modified = True

        if dna.corner_rgb is None and corner is not None:
            for e in b.facade_elements:
                if "-cornerpil-" in e.id and float(np.ptp(e.color_rgb)) < 20.0:
                    e.color_rgb = corner.tolist()
                    modified = True

        if panel is not None and dna.mean_coverage < .45:
            for e in b.facade_elements:
                if "-balparapet" in e.id and e.source != "manual" and np.ptp(e.color_rgb) < 16:
                    e.color_rgb = panel.tolist()
                    modified = True

        # --- Pass 5: Sunlit Sibling Palette Harmonization for Heavily Shadowed Buildings ---
        if dna.mean_coverage < 0.38 and dna.wall_rgb is not None and wall is not None:
            diff = float(np.linalg.norm(dna.wall_rgb - wall))
            if 14.0 <= diff <= 55.0:
                blended = np.clip(np.rint(0.55 * wall + 0.45 * dna.wall_rgb), 0, 255).astype(int).tolist()
                for face in b.facades:
                    if (face.coverage or 0.0) < 0.40 and face.main_color_rgb:
                        old_c = np.asarray(face.main_color_rgb, dtype=np.float32)
                        face.main_color_rgb = list(blended)
                        for p in (face.pieces or []):
                            if float(np.linalg.norm(np.asarray(p.color_rgb, dtype=np.float32) - old_c)) < 18.0:
                                p.color_rgb = list(blended)
                        modified = True

        if modified:
            profiles = [sorted((p.u0, p.u1, p.offset_m) for p in f.pieces if p.v1 >= 0.99) for f in b.facades]
            roof = outline_from_profiles(b.facades, profiles)
            if roof:
                b.fitted_footprint_local = roof
            updated_ids.add(b.id)

    return [b for b in buildings if b.id in updated_ids]
