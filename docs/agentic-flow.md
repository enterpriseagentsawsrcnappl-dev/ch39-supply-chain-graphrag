# Agentic Flow: Retrieval Agent

This state diagram shows the retrieval agent in `app/agent.py` as a plain loop with no LangGraph and no approval gate. The agent parses the target, walks the graph for supplier paths, attaches report passages to the suppliers on those paths, and returns each path either with its passage or with a flag. Two early exits flag the answer when the graph has no target or no supplier path.

```mermaid
stateDiagram-v2
    [*] --> ParseTarget
    ParseTarget --> NoTarget: no part or assembly matches
    ParseTarget --> GraphWalk: target found
    GraphWalk --> NoGraphPath: zero supplier paths
    GraphWalk --> FetchPassages: one or more paths
    FetchPassages --> Answered: every supplier has a passage
    FetchPassages --> Flagged: a path has no passage
    NoTarget --> [*]: flag no graph path
    NoGraphPath --> [*]: flag no graph path
    Answered --> [*]
    Flagged --> [*]: flag no passage for supplier
```
