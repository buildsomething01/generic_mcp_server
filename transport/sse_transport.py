import json
import asyncio
import time
from fastapi.responses import StreamingResponse

class SSETransport:
    """
    Standard SSE Transport for MCP, similar to SSETransportServer in the MCP SDK.
    Handles JSON-RPC messages, heartbeats, and retries.
    """

    def __init__(self, request, heartbeat_interval=15, retry_interval=3000):
        self.request = request
        self.heartbeat_interval = heartbeat_interval
        self.retry_interval = retry_interval
        self.queue = asyncio.Queue()
        self.last_heartbeat = time.time()

    async def event_stream(self):
        # Initial SSE setup: retry interval for clients
        yield f"retry: {self.retry_interval}\n\n"

        try:
            while True:
                # Send any queued messages
                try:
                    message = await asyncio.wait_for(self.queue.get(), timeout=self.heartbeat_interval)
                    yield f"data: {json.dumps(message)}\n\n"
                except asyncio.TimeoutError:
                    # Send heartbeat if no message
                    yield ":\n\n"

                # Check client disconnect
                if await self.request.is_disconnected():
                    break
        except asyncio.CancelledError:
            pass

    async def send(self, jsonrpc_response):
        """Send a JSON-RPC response as SSE data."""
        await self.queue.put(jsonrpc_response)

    async def notify(self, method, params):
        """Send a JSON-RPC notification."""
        message = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params
        }
        await self.queue.put(message)

    def as_streaming_response(self):
        """Return FastAPI StreamingResponse for this SSE transport."""
        headers = {
            "Cache-Control": "no-cache",
            "Content-Type": "text/event-stream",
            "Connection": "keep-alive"
        }
        return StreamingResponse(self.event_stream(), headers=headers, media_type="text/event-stream")
