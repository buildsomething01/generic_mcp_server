from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from mcp.registry import load_tools
from mcp.router_sse import SSETransport
import httpx
import uuid

mcp_router = APIRouter()
tool_map = {tool["name"]: tool for tool in load_tools()}

@mcp_router.get("/sse")
async def sse_endpoint(request: Request):
    transport = SSETransport(request)
    return transport.as_streaming_response()

@mcp_router.post("/")
async def mcp_root(request: Request):
    body = await request.json()
    method = body.get("method")
    params = body.get("params", {})
    req_id = body.get("id", str(uuid.uuid4()))

    if method == "initialize":
        return JSONResponse({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {},
                    "streaming": {"sse": True}
                },
                "serverInfo": {"name": "petstore-server", "version": "1.0.0"}
            }
        })

    elif method == "tools/list":
        tools_list = []
        for tool in tool_map.values():
            tools_list.append({
                "name": tool["name"],
                "description": tool["description"],
                "inputSchema": tool["parameters"],
                "outputSchema": tool.get("output_schema", {})
            })
        return JSONResponse({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": tools_list}
        })

    elif method == "tools/call":
        name = params.get("name")
        args = params.get("arguments", {})
        stream = params.get("stream", False)

        if name not in tool_map:
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": "Tool not found"}
            })

        run_url = tool_map[name]["run_url"]

        if stream:
            # Use SSETransport for progressive updates
            transport = SSETransport(request)
            asyncio.create_task(stream_tool_execution(transport, run_url, args, req_id))
            return transport.as_streaming_response()

        # Normal synchronous call
        async with httpx.AsyncClient() as client:
            response = await client.post(run_url, json=args)
            result_data = response.json()
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": str(result_data)}]}
            })

async def stream_tool_execution(transport, run_url, args, req_id):
    async with httpx.AsyncClient(timeout=None) as client:
        async with client.stream("POST", run_url, json=args) as response:
            async for line in response.aiter_lines():
                if line.strip():
                    await transport.notify("tools/stream", {"id": req_id, "chunk": line})

    await transport.notify("tools/stream_end", {"id": req_id})
