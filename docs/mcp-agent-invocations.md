# MCP and Agent Invocations

This sequence shows how an MCP host calls the tools exposed by `app/mcp_server.py` over stdio. Each tool takes a `role`, and the shared `authorize` check in `app/tools.py` denies any action that the role does not hold, so a denied call returns a tool error without reading the store. The `risk.ask` tool runs the same `RetrievalAgent` as the HTTP route.

```mermaid
sequenceDiagram
    participant Host as "MCP host"
    participant Srv as "app/mcp_server.py FastMCP"
    participant Tools as "app/tools.py"
    participant Store as "Store"
    Host->>Srv: call risk.ask with role and question
    Srv->>Tools: RetrievalAgent calls list_nodes, dependency_paths, passages_for
    Tools->>Tools: authorize(role, action), deny by default
    alt action not granted to role
        Tools-->>Srv: PermissionError
        Srv-->>Host: tool error
    else granted
        Tools->>Store: list node, edge and document records
        Store-->>Tools: records
        Tools-->>Srv: paths and passages
        Srv-->>Host: answer, suppliers, paths, flags
    end
```
