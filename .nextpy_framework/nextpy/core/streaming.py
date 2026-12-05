"""Streaming SSR helpers.

Pages can opt into streaming in two ways:

1. Set ``streaming = True`` to flush the rendered HTML in chunks.
2. Define ``async def stream(context)`` (or a sync generator) to yield chunks
   directly.  This is useful for long-running data sources.

The router and server use these helpers; application code normally only needs
to declare one of the two options in a page module.
"""

from __future__ import annotations

import inspect
from typing import Any, AsyncIterator, Dict, Iterable, Optional


DEFAULT_CHUNK_SIZE = 4096


def chunk_html(html: str, chunk_size: int = DEFAULT_CHUNK_SIZE) -> Iterable[str]:
    """Split rendered HTML into chunks at safe boundaries.

    Chunks are aligned to line breaks when possible so partial tags are less
    likely to be flushed to the client.
    """
    if not html:
        return
    size = max(256, int(chunk_size or DEFAULT_CHUNK_SIZE))
    start = 0
    length = len(html)
    while start < length:
        end = min(start + size, length)
        if end < length:
            newline = html.rfind("\n", start, end)
            if newline > start + (size // 2):
                end = newline + 1
        yield html[start:end]
        start = end


async def stream_route(module: Any, context: Dict[str, Any], fallback_html: str) -> AsyncIterator[str]:
    """Yield page output from a module stream function or rendered HTML."""
    stream_fn = getattr(module, "stream", None) if module is not None else None
    if callable(stream_fn):
        result = stream_fn(context)
        if inspect.isawaitable(result):
            result = await result
        if hasattr(result, "__aiter__"):
            async for chunk in result:
                if chunk:
                    yield str(chunk)
            return
        if hasattr(result, "__iter__") and not isinstance(result, (str, bytes, dict)):
            for chunk in result:
                if chunk:
                    yield str(chunk)
            return
        if result:
            for chunk in chunk_html(str(result)):
                yield chunk
            return

    for chunk in chunk_html(fallback_html):
        yield chunk


# ---------------------------------------------------------------------------
# Server-Sent Events (SSE) streaming
# ---------------------------------------------------------------------------

def sse_frame(data: Any, event: Optional[str] = None, id: Optional[str] = None) -> str:
    """Format one SSE frame. ``data`` may be a string or any JSON-serializable."""
    import json as _json
    if not isinstance(data, str):
        data = _json.dumps(data)
    lines = []
    if event:
        lines.append(f"event: {event}")
    if id is not None:
        lines.append(f"id: {id}")
    for line in str(data).split("\n"):
        lines.append(f"data: {line}")
    return "\n".join(lines) + "\n\n"


async def sse_stream(source: Any) -> AsyncIterator[str]:
    """Wrap a sync/async iterable of chunks into SSE frames.

    Each item may be:
      * ``str``/``bytes`` — sent as a ``data:`` frame (raw text)
      * ``dict`` with ``data``/``event``/``id`` keys — sent as a full frame
      * ``tuple(event, data)`` — sent as ``event:`` + ``data:``
    A final ``[DONE]`` sentinel item ends the stream cleanly.
    """
    if source is None:
        return
    if inspect.isasyncgen(source) or hasattr(source, "__aiter__"):
        async for item in source:
            for frame in _sse_item_frames(item):
                yield frame
    else:
        for item in source:
            for frame in _sse_item_frames(item):
                yield frame


def _sse_item_frames(item: Any):
    if item is None:
        return
    if item == "[DONE]":
        yield "data: [DONE]\n\n"
        return
    if isinstance(item, tuple) and len(item) == 2:
        yield sse_frame(item[1], event=item[0])
        return
    if isinstance(item, dict) and ("data" in item or "event" in item):
        yield sse_frame(item.get("data", ""), event=item.get("event"), id=item.get("id"))
        return
    if isinstance(item, (bytes, bytearray)):
        item = item.decode("utf-8", errors="replace")
    yield sse_frame(str(item))


def sse_response(source: Any, *, headers: Optional[Dict[str, str]] = None):
    """Build a ``StreamingResponse`` serving ``source`` as ``text/event-stream``."""
    from fastapi.responses import StreamingResponse

    extra = {
        "Cache-Control": "no-cache",
        "X-Accel-Buffering": "no",
        "Connection": "keep-alive",
    }
    if headers:
        extra.update(headers)
    return StreamingResponse(sse_stream(source), media_type="text/event-stream", headers=extra)
