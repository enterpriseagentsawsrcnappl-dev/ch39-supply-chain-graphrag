# Architecture: Supply Chain GraphRAG Assistant

This diagram shows the components of the service and how they relate. The FastAPI routes in `app/main.py` and the MCP server in `app/mcp_server.py` both call the same `RetrievalAgent` and `app/tools.py` functions. The Neptune and Bedrock adapters in `app/aws.py` are AWS stand-ins that are written but not imported by the running code, so the offline path uses the store-backed graph walk.

```mermaid
flowchart LR
    Client["HTTP client (X-Role header)"] --> API["app/main.py FastAPI routes"]
    MCPHost["MCP host (stdio)"] --> MCP["app/mcp_server.py FastMCP tools"]
    API --> Agent["app/agent.py RetrievalAgent"]
    MCP --> Agent
    API --> Tools["app/tools.py authorize, dependency_paths, passages_for"]
    MCP --> Tools
    Agent --> LLM["app/llm.py find_target"]
    Agent --> Tools
    Tools --> Store["app/store.py Store (MemoryStore or PostgresStore)"]
    Seed["app/seed.py synthetic graph and reports"] --> Store
    Tools -. "AWS stand-in, not imported" .-> AWS["app/aws.py Neptune and Bedrock adapters"]
```
