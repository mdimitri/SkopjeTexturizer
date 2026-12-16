"""Cooperative cancellation for disconnected preview clients, scoped to one request."""

import asyncio
from contextvars import ContextVar
from threading import Event

from fastapi import HTTPException, Request

_stop: ContextVar[Event | None] = ContextVar("preview_stop", default=None)


def checkpoint():
    stop = _stop.get()
    if stop is not None and stop.is_set():
        raise HTTPException(499, "Preview cancelled")


async def monitor_preview(request: Request):
    # FastAPI copies this context into the synchronous generator's worker thread.
    stop = Event()
    token = _stop.set(stop)

    async def watch():
        while not await request.is_disconnected():
            await asyncio.sleep(0.08)
        stop.set()

    task = asyncio.create_task(watch())
    try:
        yield
    finally:
        stop.set()
        _stop.reset(token)
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

