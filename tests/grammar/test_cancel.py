"""An aborted preview must stop its own CPU work without poisoning the next request."""

import asyncio
import time
import unittest
from unittest.mock import patch

from fastapi import FastAPI

from backend.grammar.api import router
from backend.grammar.cancellation import checkpoint


class CancelTest(unittest.IsolatedAsyncioTestCase):
    async def test_disconnect_reaches_worker(self):
        app = FastAPI()
        app.include_router(router)
        started = asyncio.Event()
        loop = asyncio.get_running_loop()
        statuses = []

        def expensive(**kwargs):
            loop.call_soon_threadsafe(started.set)
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                checkpoint()
                time.sleep(0.01)
            self.fail("Generator kept running after the request disconnected")

        async def receive():
            await started.wait()
            return {"type": "http.disconnect"}

        async def send(message):
            if message["type"] == "http.response.start":
                statuses.append(message["status"])

        scope = {
            "type": "http",
            "method": "GET",
            "path": "/api/grammar/preview",
            "query_string": b"type=garden_kindergarten",
            "headers": [],
        }
        with patch("backend.grammar.api.generate", expensive):
            await app(scope, receive, send)
        self.assertEqual(statuses, [499])
        checkpoint()
