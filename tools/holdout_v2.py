"""Random-split hold-out evaluation of the v2 fitter, by session, with +/-20% constant sensitivity.

Usage (from repo root, repo venv):
    python tools/holdout_v2.py                      # cached fits, 20 stratified 70/30 splits
    python tools/holdout_v2.py --sensitivity        # refit with perturbed constants, retune-on-train transfer
    python tools/holdout_v2.py --refit-baseline     # ignore exports/observed-upgrade, refit with current code
    python tools/holdout_v2.py --report docs/V2_HOLDOUT_REPORT.md

What "held out" means here. The v2 fitter has no learned parameters, so a split cannot change what is fitted.
The held-out unit is the evidence: for every building the clearest panorama location is reserved, all cameras
within 1 m of it are removed from the fit, and the model is scored against that unseen view (same rule as
tools/observed_v2.py). Sessions are then split 70/30 at random, stratified by height class; the test
sessions' scores are what a "tuned on train, applied to unseen sessions" workflow would see. In sensitivity
mode, constants are re-chosen per split from {x0.8, x1.0, x1.2} using train sessions only and scored on the
test sessions, which measures whether tuning on some areas transfers to others.

Per-building metrics are cached in cache/holdout_v2/ (reused across runs); the only output is the report.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from backend.facade_generalization_v2 import (LiteralTarget, height_class, literal_overrides,  # noqa: E402
                                              stratified_session_splits, summarize)

SESSIONS = ROOT / "saved_sessions"
UPGRADE = ROOT / "exports" / "observed-upgrade"
CACHE = ROOT / "cache" / "holdout_v2"
CACHE_ONLY = False  # set by --cache-only: never fit, treat missing cache entries as unavailable
METRICS = ("volume_iou", "delta_e", "edge_f")
HIGHER_IS_BETTER = {"volume_iou": True, "delta_e": False, "edge_f": True}
F = "backend.facade_fitter_v2"
D = "backend.facade_detail_v2"
V = "backend.facade_volumetrics_v2"
C = "backend.facade_context_v2"
S = "backend.facade_shell_v2"

# Named constants to perturb: name -> (class from docs/V2_CONSTANTS_AUDIT.md, [targets]).
# Targets are (module, function, float literal); every occurrence of the literal in that function is scaled.
TUNABLES: dict[str, tuple[str, list[LiteralTarget]]] = {
    "storey_default_3.1m": ("C", [LiteralTarget(F, "_infer_levels_v2", 3.1),
                                  LiteralTarget(F, "reconstruct_building_facades_v2", 3.1),
                                  LiteralTarget(C, "_extract_dna", 3.1)]),
    "recess_darkening_0.76": ("C", [LiteralTarget(D, "extract_material_palette", 0.76)]),
    "plinth_darkening_0.72": ("C", [LiteralTarget(F, "reconstruct_building_facades_v2", 0.72)]),
    "opening_prob_gate_0.38": ("B", [LiteralTarget(F, "reconstruct_building_facades_v2", 0.38)]),
    "semantic_opening_gate_0.30": ("B", [LiteralTarget(F, "_detect_irregular_semantic_openings", 0.3)]),
    "lsd_vertical_ratio_0.10": ("B", [LiteralTarget(F, "_extract_lsd_profiles", 0.1)]),
    "mullion_peak_height_0.60": ("B", [LiteralTarget(D, "divisions", 0.6)]),
    "symmetry_corr_0.42": ("B", [LiteralTarget(F, "_regularize_bays_symmetry_and_rhythm", 0.42)]),
    "cell_activity_gate_9": ("B", [LiteralTarget(F, "_instantiate_bay_openings", 9.0)]),
    "mono_scale_prior_2.8": ("C", [LiteralTarget(V, "estimate_volumetric_relief_v2", 2.8)]),
    "sibling_dist_weight_0.14": ("C", [LiteralTarget(C, "_sibling_score", 0.14)]),
    "balcony_proj_clip_1.85": ("A", [LiteralTarget(D, "extract_terraces_and_voids", 1.85)]),
}


# ----------------------------------------------------------------------------------------------- data
def load_inventory():
    """[(session_stem, building_id, height_m)] for the 22 observed buildings, from the manifests."""
    rows = []
    for manifest in sorted(UPGRADE.glob("*.txt")):
        stem = manifest.stem
        data = json.loads((SESSIONS / f"{stem}.json").read_text(encoding="utf8"))
        heights = {b["id"]: float(b["height"]) for b in data["buildings"]}
        for bid in manifest.read_text().split():
            if bid in heights:
                rows.append((stem, bid, heights[bid]))
    return rows


def session_strata(rows):
    heights: dict[str, float] = {}
    for stem, _, h in rows:
        heights[stem] = max(heights.get(stem, 0.0), h)
    lo, hi = np.quantile(list(heights.values()), [1 / 3, 2 / 3])  # tertiles: the saved areas are mostly tall
    return {stem: height_class(h, float(lo), float(hi)) for stem, h in heights.items()}


_session_cache: dict = {}


def _session(stem):
    if stem not in _session_cache:
        from backend.models import BuildingPrism, CameraCapture
        data = json.loads((SESSIONS / f"{stem}.json").read_text(encoding="utf8"))
        cams = {c["id"]: CameraCapture(**c) for c in data["cameras"]}
        bs = [BuildingPrism(**b) for b in data["buildings"]]
        _session_cache[stem] = (cams, bs)
    return _session_cache[stem]


def _held_camera(b, cams, bs):
    from audit_v2 import _load_views, _wall_samples
    views = _load_views(b, cams, bs, {}, 100.0)
    cand = [(s, cam) for f in b.facades for s, cam, _, _ in _wall_samples(f, views, b.height, (96, 112)) if f.length > 5]
    return max(cand, key=lambda x: x[0])[1] if cand else None


def evaluate(stem, bid, overrides=None, refit=False):
    """Held-out metrics for one building. `overrides` is {LiteralTarget: factor}; any override forces a refit."""
    key = "base-cached" if not (refit or overrides) else "x" + hashlib.md5(
        repr(sorted((t.module, t.function, t.value, f) for t, f in (overrides or {}).items())).encode()
    ).hexdigest()[:10]
    path = CACHE / f"{stem}-{bid}-{key}.json"
    if path.exists():
        return json.loads(path.read_text())
    if CACHE_ONLY:
        return dict(status="missing")
    from audit_v2 import render_building_3d
    from backend.facade_metrics_v2 import delta_e2000, edge_agreement, volume_silhouette_score
    from backend.facade_reconstructor import reconstruct_building_facades
    from backend.models import BuildingPrism
    cams, bs = _session(stem)
    b = next(x for x in bs if x.id == bid)
    held = _held_camera(b, cams, bs)
    if held is None:
        result = dict(status="no_held_view")
    else:
        held_ids = {k for k, c in cams.items() if math.dist((c.x, c.z), held.location) < 1.0}
        train = {k: c for k, c in cams.items() if k not in held_ids}
        t0 = time.monotonic()
        if refit or overrides:
            with literal_overrides(overrides or {}):
                out = reconstruct_building_facades(b, train, bs, {}, fitter_version="v2")
        else:
            out = BuildingPrism.model_validate_json((UPGRADE / f"{stem}-{bid}.json").read_text(encoding="utf8"))
        elapsed = time.monotonic() - t0
        render = render_building_3d(out, camera=held.params)
        mask = (held.support > 1.5) & (render.max(2) > 0)
        vol = volume_silhouette_score(out, {k: cams[k] for k in held_ids})
        if mask.any():
            de = delta_e2000(np.median(held.rgb[mask], axis=0), np.median(render[mask], axis=0))
            ef = edge_agreement(render, held.rgb, mask)
            result = dict(status="ok", volume_iou=vol, delta_e=de, edge_f=ef, pixels=int(mask.sum()),
                          held_cameras=len(held_ids), fit_seconds=round(elapsed, 1))
        else:
            result = dict(status="empty_mask", volume_iou=vol)
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result))
    return result


def session_scores(stem, rows, overrides=None, refit=False):
    """Mean of each metric over the session's buildings (NaN if none evaluable)."""
    res = [evaluate(s, b, overrides, refit) for s, b, _ in rows if s == stem]
    out = {}
    for m in METRICS:
        vals = [r[m] for r in res if r.get("status") == "ok" and m in r and math.isfinite(r[m])]
        out[m] = float(np.mean(vals)) if vals else float("nan")
    return out


# ------------------------------------------------------------------------------------------ analysis
def split_report(table, splits):
    """Mean/std across splits of the mean test-session metric; also the train-side mean."""
    out = {}
    for m in METRICS:
        test_means = [np.nanmean([table[s][m] for s in te]) for _, te in splits]
        train_means = [np.nanmean([table[s][m] for s in tr]) for tr, _ in splits]
        out[m] = dict(test=summarize(test_means), train=summarize(train_means))
    return out


def sensitivity(rows, splits, strata, factors=(0.8, 1.2)):
    """Per tunable: metric change at x0.8 / x1.2 versus refit baseline, and train-selected transfer."""
    stems = sorted(strata)
    base = {s: session_scores(s, rows, {}, True) for s in stems}
    per = {}
    for name, (cls, targets) in TUNABLES.items():
        table = {1.0: base}
        try:
            for factor in factors:
                ov = {t: factor for t in targets}
                table[factor] = {s: session_scores(s, rows, ov, True) for s in stems}
        except KeyError as exc:
            per[name] = dict(cls=cls, error=str(exc))
            continue
        delta = {}
        for factor in factors:
            delta[factor] = {m: float(np.nanmean([table[factor][s][m] - base[s][m] for s in stems])) for m in METRICS}
        # retune on train sessions only (score = silhouette IoU + edge F - dE/20), evaluate on test sessions
        def utility(sc):
            return sc["volume_iou"] + sc["edge_f"] - sc["delta_e"] / 20.0
        gains = []
        for tr, te in splits:
            best = max((1.0, *factors), key=lambda f: np.nanmean([utility(table[f][s]) for s in tr]))
            gains.append(float(np.nanmean([utility(table[best][s]) - utility(base[s]) for s in te])))
        per[name] = dict(cls=cls, delta=delta, transfer=summarize(gains),
                         chosen_nonbase=float(np.mean([g != 0.0 for g in gains])))
    return base, per


def fmt(x, d=3):
    return "nan" if x is None or not math.isfinite(x) else f"{x:.{d}f}"


def build_report(rows, strata, splits, rep, sens, args, elapsed):
    base, per = sens if sens else (None, None)
    L = ["# V2 hold-out report", "",
         f"Generated by `tools/holdout_v2.py` ({time.strftime('%Y-%m-%d')}, {elapsed:.0f} s). "
         f"{len(strata)} sessions, {len(rows)} buildings, {len(splits)} random splits "
         f"({int(round((1 - args.test_frac) * 100))}/{int(round(args.test_frac * 100))} by session, stratified by height class, seed {args.seed}).", "",
         "## What is held out", "",
         "The v2 fitter has no learned parameters, so a split cannot change the fit. The held-out unit is the evidence: "
         "for each building the clearest panorama location (all cameras within 1 m) is removed before fitting and the "
         "model is scored on that unseen view, as in `tools/observed_v2.py`. Sessions are then randomly split 70/30, "
         "stratified by height class (tertiles of each session's tallest observed building), and metrics are averaged over the test sessions of "
         "each split. The spread across splits is therefore the sampling variability a new set of areas would show, not "
         "a train/test generalisation gap. The sensitivity section is the closest thing to a genuine train/test test: "
         "constants are re-chosen on train sessions and scored on test sessions.", "",
         "Fits: " + ("refitted with the current code." if args.refit_baseline or args.sensitivity
                     else "cached `exports/observed-upgrade/*.json` (produced by earlier code, not refitted)."), "",
         ("Sensitivity coverage: aggregated with `--cache-only`; scale factors tried: " + args.factors +
          ". Evaluations that were not completed (time budget) are skipped, so sessions with no completed building "
          "drop out of that row's means (the vlae_piramidi session for three rows)." if args.cache_only else ""), "",
         "## Sessions", "", "| session | height class | buildings |", "|---|---|---|"]
    for s in sorted(strata):
        L.append(f"| {s} | {strata[s]} | {sum(r[0] == s for r in rows)} |")
    L += ["", "## Held-out metrics across splits (mean of test sessions; +/- std over splits)", "",
          "| metric | direction | test mean +/- std | test min..max | train mean +/- std |", "|---|---|---|---|---|"]
    for m in METRICS:
        t, tr = rep[m]["test"], rep[m]["train"]
        L.append(f"| {m} | {'higher' if HIGHER_IS_BETTER[m] else 'lower'} better | {fmt(t['mean'])} +/- {fmt(t['std'])} | "
                 f"{fmt(t['min'])}..{fmt(t['max'])} | {fmt(tr['mean'])} +/- {fmt(tr['std'])} |")
    L += ["", "`volume_iou` = `volume_silhouette_score` over the held-out cameras; `delta_e` = CIEDE2000 between median "
          "wall-region colours of render and photo; `edge_f` = `edge_agreement` (Canny F-score, 2 px).", ""]
    table = rep["_table"]
    L += ["## Per-session scores", "", "| session | volume_iou | delta_e | edge_f |", "|---|---|---|---|"]
    for s in sorted(table):
        L.append(f"| {s} | {fmt(table[s]['volume_iou'])} | {fmt(table[s]['delta_e'], 2)} | {fmt(table[s]['edge_f'])} |")
    if per:
        L += ["", "## Sensitivity to +/-20% constant perturbation", "",
              "Each row refits all buildings with the named literals scaled (mechanism: `literal_overrides` in "
              "`backend/facade_generalization_v2.py`, AST rewrite of the named function only). Delta = mean over sessions of "
              "(perturbed - baseline refit). Transfer = utility gain on test sessions when the scale among 1.0 and the tried factors is "
              "chosen on train sessions only (utility = volume_iou + edge_f - delta_e/20); mean +/- std over splits, "
              "positive means retuning on other areas helps unseen areas.", "",
              "| constant | class | d volume_iou (0.8 / 1.2) | d delta_e (0.8 / 1.2) | d edge_f (0.8 / 1.2) | transfer gain | non-baseline chosen |",
              "|---|---|---|---|---|---|---|"]
        for name, r in per.items():
            if "error" in r:
                L.append(f"| {name} | {r['cls']} | target not found: {r['error']} | | | | |")
                continue
            d = r["delta"]
            def both(m, nd):
                return " / ".join(fmt(d[f][m], nd) if f in d else "n/a" for f in (0.8, 1.2))
            L.append(f"| {name} | {r['cls']} | {both('volume_iou', 4)} | {both('delta_e', 3)} | {both('edge_f', 4)} | "
                     f"{fmt(r['transfer']['mean'], 4)} +/- {fmt(r['transfer']['std'], 4)} | {r['chosen_nonbase']:.0%} |")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--splits", type=int, default=20)
    ap.add_argument("--test-frac", type=float, default=0.3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--sensitivity", action="store_true")
    ap.add_argument("--refit-baseline", action="store_true")
    ap.add_argument("--factors", default="0.8,1.2", help="scale factors tried in sensitivity mode")
    ap.add_argument("--cache-only", action="store_true", help="aggregate cached evaluations only; skip missing ones")
    ap.add_argument("--only", help="comma separated TUNABLES names to run in sensitivity mode")
    ap.add_argument("--report", default="docs/V2_HOLDOUT_REPORT.md")
    args = ap.parse_args()
    global CACHE_ONLY
    CACHE_ONLY = args.cache_only
    t0 = time.monotonic()
    rows = load_inventory()
    strata = session_strata(rows)
    splits = stratified_session_splits(strata, args.splits, args.test_frac, args.seed)
    table = {s: session_scores(s, rows, None, args.refit_baseline or args.sensitivity) for s in strata}
    rep = split_report(table, splits)
    rep["_table"] = table
    if args.only:
        keep = set(args.only.split(","))
        for name in list(TUNABLES):
            if name not in keep:
                del TUNABLES[name]
    sens = sensitivity(rows, splits, strata, tuple(float(f) for f in args.factors.split(','))) if args.sensitivity else None
    text = build_report(rows, strata, splits, rep, sens, args, time.monotonic() - t0)
    Path(args.report).write_text(text, encoding="utf8")
    print(text)


if __name__ == "__main__":
    main()
