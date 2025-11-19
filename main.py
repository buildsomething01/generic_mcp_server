from fastapi import FastAPI
from mcp.router import mcp_router

app = FastAPI(title="Petstore MCP Server", description="Tools for managing MCP operations", version="1.0.0")
app.include_router(mcp_router)