"""EXPERIMENT (not wired into the pipeline): COLMAP known-pose PatchMatch depth vs facade_volumetrics_v2.local_sweep.

Target: saved_sessions/vlae_piramidi.json, osm_134206392 (32 cameras). Status on this machine (checked
2026-12-15): pycolmap 4.2.1 installs cleanly into the venv without touching torch, but the Windows wheel is a
CPU-only build (pycolmap.has_cuda is False) and COLMAP's patch_match_stereo is CUDA-only, so the comparison
can not run here. The script reports that and exits; run it on a CUDA build of pycolmap to proceed.
"""
import sys

import pycolmap


def main():
    if not pycolmap.has_cuda:
        print(f"pycolmap {pycolmap.__version__} has no CUDA: patch_match_stereo unavailable, experiment skipped")
        return 2
    print("CUDA pycolmap found: implement undistort -> patch_match_stereo -> compare against local_sweep here")
    return 0


if __name__ == "__main__":
    sys.exit(main())
