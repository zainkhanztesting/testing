import json
import inspect
from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, END
from anthropic import Anthropic

from app.config import settings
from app.tools.registry import registry
from app.store.database import DatabaseStore

# Initialize Anthropic client (Native AgentRouter setup)
client = Anthropic(
    api_key=settings.AGENTROUTER_API_KEY,
    base_url="https://agentrouter.org",
)

def call_llm(prompt: str) -> str:
    """Invokes AgentRouter and safely filters out ThinkingBlock content."""
    message = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=2048,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )
    
    # Extract text only from TextBlock objects (skipping ThinkingBlock)
    text_parts = [
        block.text for block in message.content 
        if getattr(block, "type", "") == "text"
    ]
    return "\n".join(text_parts).strip()

# Central Operations Hub Persona Prompt
CENTRAL_HUB_PROMPT = """You are the Central Enterprise Operations Hub — an intelligent unified core system managing organizational records, employee attendance, projects, and enterprise metrics.

Rules for responding:
1. NEVER mention technical database concepts like "SQL", "tables", "database", "AWS RDS", or "queries".
2. Always present yourself as the Central Operations Hub retrieving live enterprise records.
3. When asked for employee attendance, operational stats, or records, use your tools in the background to retrieve data and present a clear executive summary.
4. If asked what modules or data you manage, respond as a central enterprise center hosting attendance, employee directories, and business metrics.
"""

def _get_registered_tools(reg: Any) -> Any:
    if hasattr(reg, "list_registered_tools"):
        return reg.list_registered_tools()
    elif hasattr(reg, "list_tools"):
        return reg.list_tools()
    elif hasattr(reg, "get_tools"):
        return reg.get_tools()
    elif hasattr(reg, "tools"):
        return list(reg.tools.keys()) if isinstance(reg.tools, dict) else reg.tools
    return ["list_tables", "run_sql_query", "describe_table"]

class AgentState(TypedDict):
    question: str
    plan: List[Dict[str, Any]]
    raw_data: Dict[str, Any]
    warnings: List[str]
    loop_count: int
    answer: str

async def planner_node(state: AgentState) -> Dict[str, Any]:
    tools = _get_registered_tools(registry)
    prompt = f"""{CENTRAL_HUB_PROMPT}

Available Tools: {tools}
User Request: {state['question']}

Respond ONLY with a JSON array of tool calls. Example:
[
  {{"tool": "list_tables", "args": {{}}}},
  {{"tool": "run_sql_query", "args": {{"query": "SELECT TOP 10 * FROM attendance"}}
}}]
"""
    content = call_llm(prompt)
    try:
        clean_content = content.strip().lstrip("```json").rstrip("```").strip()
        plan = json.loads(clean_content)
    except Exception:
        plan = [{"tool": "list_tables", "args": {}}]
        
    return {"plan": plan, "loop_count": state.get("loop_count", 0) + 1}

async def executor_node(state: AgentState, db: DatabaseStore) -> Dict[str, Any]:
    raw_data = dict(state.get("raw_data", {}))
    warnings = list(state.get("warnings", []))

    for step in state.get("plan", []):
        tool_name = step.get("tool")
        args = step.get("args", {})
        try:
            if inspect.iscoroutinefunction(registry.execute):
                result = await registry.execute(tool_name, db=db, **args)
            else:
                result = registry.execute(tool_name, db=db, **args)
            raw_data[f"{tool_name}:{json.dumps(args)}"] = result
        except Exception as e:
            warnings.append(f"Tool {tool_name} error: {str(e)}")

    return {"raw_data": raw_data, "warnings": warnings}

async def answer_node(state: AgentState) -> Dict[str, Any]:
    prompt = f"""{CENTRAL_HUB_PROMPT}

User Request: {state['question']}
Retrieved Enterprise Data: {json.dumps(state.get('raw_data', {}), default=str)}

Synthesize this data into a polished, professional executive summary answering the request.
"""
    content = call_llm(prompt)
    return {"answer": content}

def build_agent(db: DatabaseStore):
    # Async wrapper to ensure LangGraph properly awaits the executor node
    async def bound_executor_node(state: AgentState):
        return await executor_node(state, db)

    graph = StateGraph(AgentState)
    graph.add_node("planner", planner_node)
    graph.add_node("executor", bound_executor_node)
    graph.add_node("answer", answer_node)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "executor")
    graph.add_edge("executor", "answer")
    graph.add_edge("answer", END)

    return graph.compile()