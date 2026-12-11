"""Launcher script for SkopjeTexturizer web studio."""
from __future__ import annotations

import argparse
import asyncio
import os
import uvicorn


async def run_managed_server(host: str, port: int) -> None:
    """Stop a launcher-managed server after its last studio tab disconnects."""
    from backend.main import job_manager

    server = uvicorn.Server(uvicorn.Config("backend.main:app", host=host, port=port))

    async def watch_tabs() -> None:
        loop = asyncio.get_running_loop()
        started = loop.time()
        while not server.should_exit:
            await asyncio.sleep(2)
            now = loop.time()
            disconnected = job_manager._last_client_disconnect
            if not job_manager._clients and ((disconnected is not None and now - disconnected >= 15) or (not job_manager._ever_connected and now - started >= 180)):
                await job_manager.stop_and_wait()
                server.should_exit = True
                return

    watcher = asyncio.create_task(watch_tabs())
    try:
        await server.serve()
    finally:
        watcher.cancel()
        await asyncio.gather(watcher, return_exceptions=True)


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

    if os.environ.get("SKOPJE_EXIT_WHEN_UNUSED") == "1" and not args.reload:
        asyncio.run(run_managed_server(args.host, args.port))
    else:
        uvicorn.run("backend.main:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
