from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from mcp.registry import load_tools
import httpx
import uuid
import asyncio
import json

mcp_router = APIRouter()

# Load tools from Firestore registry
tool_map = {tool["name"]: tool for tool in load_tools()}

# In-memory session store (extend to Firestore for persistence)
sessions = {}

# Utility: Generate Session ID
def create_session():
    return str(uuid.uuid4())

# Build capabilities based on loaded tools
def build_capabilities():
    return {
        "tools": {
            "list": list(tool_map.keys()),
            "streaming": True
        },
        "resources": {},
        "prompts": {}
    }

# Core MCP handler
@mcp_router.post("/mcp")
async def mcp_handler(request: Request):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    method = body.get("method")
    params = body.get("params", {})
    req_id = body.get("id", str(uuid.uuid4()))

    # Accept case-insensitive header
    session_id = request.headers.get("mcp-session-id") or request.headers.get("Mcp-Session-Id")

    if method == "initialize":
        session_id = create_session()
        sessions[session_id] = {"history": []}
        return Response(
            content=json.dumps({
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": build_capabilities(),
                    "serverInfo": {"name": "petstore-server", "version": "1.1.0"}
                }
            }),
            headers={"Mcp-Session-Id": session_id},
            media_type="application/json"
        )

    if not session_id or session_id not in sessions:
        return JSONResponse({
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32001, "message": "Invalid or missing session"}
        })

    # tools/list
    if method == "tools/list":
        tools_list = [
            {
                "name": tool["name"],
                "description": tool["description"],
                "inputSchema": tool["parameters"]
            }
            for tool in tool_map.values()
        ]
        return JSONResponse({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": tools_list}
        })

    # tools/call
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments", {})
        stream = params.get("stream", False)

        if name not in tool_map:
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Tool '{name}' not found"}
            })

        tool = tool_map[name]
        run_url = tool["run_url"]

        if stream:
            # Streamable HTTP response
            async def stream_response():
                yield f'data: {json.dumps({"event": "start", "tool": name})}\n\n'
                try:
                    async with httpx.AsyncClient(timeout=None) as client:
                        async with client.stream("POST", run_url, json=args) as response:
                            async for line in response.aiter_lines():
                                if line.strip():
                                    yield f"data: {line}\n\n"
                    yield f'data: {json.dumps({"event": "complete"})}\n\n'
                except Exception as e:
                    yield f'data: {json.dumps({"event": "error", "message": str(e)})}\n\n'

            return StreamingResponse(stream_response(), media_type="text/event-stream")

        # Sync mode
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(run_url, json=args)
                result_data = resp.json()
                return JSONResponse({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps(result_data)}]
                    }
                })
        except Exception as e:
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32000, "message": str(e)}
            })

    # Unknown method
    return JSONResponse({
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": "Method not found"}
    })
