from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from mcp.registry import load_tools, load_prompts, load_resources
import httpx
import uuid
import asyncio
import json

mcp_router = APIRouter()

# Registry loading (can be replaced with Firestore or any dynamic backend)
tool_map = {tool["name"]: tool for tool in load_tools()}
prompt_map = {prompt["name"]: prompt for prompt in load_prompts()}
resource_map = {res["name"]: res for res in load_resources()}

# In-memory session store
sessions = {}

def create_session():
    return str(uuid.uuid4())

@mcp_router.post("/mcp")
async def mcp_handler(request: Request):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    method = body.get("method")
    params = body.get("params", {})
    req_id = body.get("id", str(uuid.uuid4()))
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
                    "capabilities": {
                        "tools": {"streaming": True},
                        "prompts": {"dynamic": True},
                        "resources": {"listable": True},
                        "elicitation": {"supported": True}
                    },
                    "serverInfo": {
                        "name": "petstore-server",
                        "version": "2.0.0"
                    }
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

    # Tool listing
    if method == "tools/list":
        tools_list = [
            {
                "name": tool["name"],
                "description": tool["description"],
                "inputSchema": tool["parameters"]
            }
            for tool in tool_map.values()
        ]
        return JSONResponse({"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools_list}})

    # Tool invocation
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments", {})
        stream = params.get("stream", False)

        if name not in tool_map:
            return JSONResponse({
                "jsonrpc": "2.0", "id": req_id,
                "error": {"code": -32601, "message": f"Tool '{name}' not found"}
            })

        run_url = tool_map[name]["run_url"]

        if stream:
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

        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(run_url, json=args)
                result_data = resp.json()
                return JSONResponse({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": json.dumps(result_data)}]}
                })
        except Exception as e:
            return JSONResponse({
                "jsonrpc": "2.0", "id": req_id,
                "error": {"code": -32000, "message": str(e)}
            })

    # Prompts listing
    if method == "prompts/list":
        prompt_list = [
            {
                "name": prompt["name"],
                "description": prompt.get("description", ""),
                "inputSchema": prompt.get("parameters", {})
            }
            for prompt in prompt_map.values()
        ]
        return JSONResponse({"jsonrpc": "2.0", "id": req_id, "result": {"prompts": prompt_list}})

    # Resources listing
    if method == "resources/list":
        resources_list = [
            {
                "name": res["name"],
                "description": res.get("description", ""),
                "metadata": res.get("metadata", {})
            }
            for res in resource_map.values()
        ]
        return JSONResponse({"jsonrpc": "2.0", "id": req_id, "result": {"resources": resources_list}})

    # Unknown method
    return JSONResponse({
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method '{method}' not supported"}
    })
