"""Cooperative cancellation for disconnected preview clients, scoped to one request."""

import asyncio
from contextvars import ContextVar
from threading import Event, Lock
import re

from fastapi import HTTPException, Request

_stop: ContextVar[Event | None] = ContextVar("preview_stop", default=None)


_preview = ContextVar("preview_status",default=None)
_live = {}
_drafts = {}
_mutex = Lock()


def report(stage,done=0,total=0):
    checkpoint()
    token=_preview.get()
    if token:
        with _mutex:
            _live[token]=dict(_live.get(token, {}), stage=stage,done=done,total=total)


def preview_extent(lots):
    """Provide one stable camera frame for all plots before any meshes appear."""
    token = _preview.get()
    if not token or not lots:
        return
    xs, ys = zip(*(p for lot in lots for p in lot.footprint_local))
    extent = [min(xs), min(ys), max(xs), max(ys), max(b.height for b in lots)]
    with _mutex:
        if token in _live:
            _live[token] = dict(_live[token], extent=extent)


def publish_blocks(key, blocks, *, offset=(0, 0), prefix="", rotation=0):
    """Send only footprints and heights while the detailed model is still being built."""
    token = _preview.get()
    if not token or not blocks:
        return
    checkpoint()
    dx, dy = offset
    if rotation:
        from math import cos, sin, radians
        co, si = cos(radians(rotation)), sin(radians(rotation))
    else:
        co, si = 1, 0
    shapes = [[prefix + str(b.id), b.height,
               [[round(co*x - si*y + dx, 3), round(si*x + co*y + dy, 3)] for x, y in b.footprint_local]]
              for b in blocks]
    with _mutex:
        if token in _live:
            _drafts.setdefault(token, []).append(dict(key=key, shapes=shapes))


def latest_progress(token, since=0):
    with _mutex:
        changes = _drafts.get(token, [])
        status = _live.get(token, {})
        if not changes:
            return status
        return dict(status, revision=len(changes), groups=changes[since:])


def checkpoint():
    stop = _stop.get()
    if stop is not None and stop.is_set():
        raise HTTPException(499, "Preview cancelled")


async def monitor_preview(request: Request):
    # FastAPI copies this context into the synchronous generator's worker thread.
    stop = Event()
    token = _stop.set(stop)
    key=request.headers.get("x-preview-id","")
    status_token=_preview.set(key if re.fullmatch("[0-9a-f]{32}",key) else None)
    report("Preparing geometry")

    async def watch():
        while not await request.is_disconnected():
            await asyncio.sleep(0.08)
        stop.set()

    task = asyncio.create_task(watch())
    try:
        yield
    finally:
        stop.set()
        with _mutex:
            _live.pop(key,None)
            _drafts.pop(key,None)
        _preview.reset(status_token)
        _stop.reset(token)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

