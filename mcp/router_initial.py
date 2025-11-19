# mcp/router.py
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse
from mcp.registry import load_tools
import httpx
import asyncio
import uuid

mcp_router = APIRouter()

# Preload tools from Firestore
tool_map = {tool["name"]: tool for tool in load_tools()}

@mcp_router.get("/.well-known/openapi.json")
async def openapi_spec():
    spec = {
        "openapi": "3.0.1",
        "info": {"title": "Petstore MCP", "version": "1.0"},
        "paths": {},
        "components": {"schemas": {}}
    }
    for tool in tool_map.values():
        spec["components"]["schemas"][tool["name"]] = tool["parameters"]
        spec["paths"]["/runTool"] = {
            "post": {
                "summary": "Execute a tool",
                "requestBody": {"required": True},
                "responses": {"200": {"description": "OK"}}
            }
        }
    return JSONResponse(spec)

@mcp_router.post("/runTool")
async def run_tool(request: Request):
    body = await request.json()
    method = body.get("method")
    params = body.get("params", {})

    if not method or method not in tool_map:
        raise HTTPException(status_code=400, detail="Tool not found")

    tool = tool_map[method]
    run_url = tool.get("run_url")

    if params.get("stream"):
        async def proxy_stream():
            async with httpx.AsyncClient(timeout=None) as client:
                async with client.stream("POST", run_url, json=params) as response:
                    async for line in response.aiter_lines():
                        if line.strip():
                            yield f"data: {line}\n\n"
        return StreamingResponse(proxy_stream(), media_type="text/event-stream")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(run_url, json=params)
            response.raise_for_status()
            return JSONResponse(content=response.json())
    except httpx.RequestError as e:
        raise HTTPException(status_code=500, detail=str(e))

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
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "petstore-server",
                    "version": "1.0.0"
                }
            }
        })

    elif method == "tools/list":
        tools_list = []
        for tool in tool_map.values():
            tools_list.append({
                "name": tool["name"],
                "description": tool["description"],
                "inputSchema": tool["parameters"]
            })
        return JSONResponse({
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": tools_list}
        })

    elif method == "tools/call":
        name = params.get("name")
        args = params.get("arguments", {})
        if name not in tool_map:
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": "Tool not found"}
            })
        tool = tool_map[name]
        run_url = tool.get("run_url")

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(run_url, json=args)
                response.raise_for_status()
                result_data = response.json()
                return JSONResponse({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [
                            {"type": "text", "text": str(result_data)}
                        ]
                    }
                })
        except httpx.RequestError as e:
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32000, "message": str(e)}
            })

    else:
        return JSONResponse({
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": "Method not found"}
        })
