"""Project API routes — mounted automatically under /api.

Demo SSE streaming endpoint consumed by ``window.nextpy.stream``:

    GET /api/stream?text=Hello+world
"""

import asyncio

from nextpy.api import api
from nextpy.core.streaming import sse_response


@api.get("/stream")
async def stream_demo(text: str = "Hello from NextPy SSE streaming!"):
    async def gen():
        for word in text.split():
            yield word + " "
            await asyncio.sleep(0.05)
        yield "[DONE]"

    return sse_response(gen())
