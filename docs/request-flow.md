# Request Flow: POST /v1/questions

This sequence follows one supply-risk question from the HTTP call through the role check, the retrieval agent, the graph and document lookups, and the response. The same agent path runs when the `risk.ask` MCP tool is called. A missing `X-Role` header returns 401, and a role without the `ask` action returns 403 before the agent runs.

```mermaid
sequenceDiagram
    participant Client as HTTP client
    participant API as app/main.py
    participant Agent as RetrievalAgent
    participant LLM as app/llm.py find_target
    participant Tools as app/tools.py
    participant Store as Store
    Client->>API: POST /v1/questions with X-Role and question
    API->>API: get_role, then require("ask") calls authorize
    alt role missing or not allowed
        API-->>Client: 401 or 403 with code and message
    else allowed
        API->>Agent: answer(role, question)
        Agent->>Tools: list_nodes(role)
        Tools->>Store: list node records
        Store-->>Tools: nodes
        Agent->>LLM: find_target(question, nodes)
        LLM-->>Agent: target node or none
        Agent->>Tools: dependency_paths(role, target, max_depth)
        Tools->>Store: list node and edge records
        Store-->>Tools: records
        Tools-->>Agent: supplier paths
        Agent->>Tools: passages_for(role, suppliers)
        Tools->>Store: list document records
        Store-->>Tools: documents
        Agent-->>API: RiskAnswer with paths, flags, trace
        API-->>Client: 200 AnswerOut
    end
```
