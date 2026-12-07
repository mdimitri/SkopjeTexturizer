"""Launcher script for SkopjeTexturizer web studio."""
from __future__ import annotations

import argparse
import os
import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(description="Run SkopjeTexturizer Web Studio")
    parser.add_argument("--host", default="0.0.0.0", help="Bind host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")
    parser.add_argument(
        "--data-dir",
        default=None,
        help=r"Street-view capture directory (default on Windows: D:\SkopjeTexturizer\points_skopje_height_10k)",
    )
    parser.add_argument(
        "--yolo-model",
        default=None,
        help="YOLO26 model checkpoint (e.g. yolo26s-sem.pt, yolo26n-sem.pt, yolo26s-seg.pt)",
    )
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload for development")
    args = parser.parse_args()

    if args.data_dir:
        os.environ["SKOPJE_DATA_DIR"] = args.data_dir
    if args.yolo_model:
        os.environ["SKOPJE_YOLO_MODEL"] = args.yolo_model

    uvicorn.run("backend.main:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
