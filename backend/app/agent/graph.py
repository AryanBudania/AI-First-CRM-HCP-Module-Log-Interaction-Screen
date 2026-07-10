"""
The LangGraph agent that powers the Log Interaction chat panel.

Graph shape (a standard ReAct-style loop):

    START -> agent -> (tool_calls?) -> tools -> agent -> ... -> END
                 \\-> (no tool calls) -> END

`agent` node: llama-3.3-70b-versatile decides what to say / which tool(s) to call.
`tools` node: executes whichever tools the agent requested, appends results
              as ToolMessages, and loops back to `agent` so it can react to them
              (e.g. call log_interaction, see the extracted fields, then ask the
              rep to confirm before calling edit_interaction).
"""
from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.messages import SystemMessage

from app.agent.llm import chat_llm
from app.agent.tools import build_tools

SYSTEM_PROMPT = """You are the AI assistant embedded in a pharma field rep's CRM,
on the "Log HCP Interaction" screen. Your job is to help the rep log, edit, and
plan follow-ups for interactions with healthcare professionals (HCPs), by
calling tools rather than guessing.

Rules:
- If the rep describes a visit/call in natural language, call log_interaction.
- If they correct something already logged, call edit_interaction.
- If an HCP name is ambiguous, call search_hcp first to disambiguate.
- If they mention a brochure/deck/sample by an informal name, call
  search_materials_samples to resolve it before referencing it.
- After logging, you may call suggest_followups and present the suggestions
  as short, tappable-sounding options — do not schedule anything without the
  rep confirming.
- Keep replies short (1-3 sentences) and CRM-appropriate: no fluff.
"""


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


def build_graph(db):
    tools = build_tools(db)
    llm_with_tools = chat_llm.bind_tools(tools)

    def agent_node(state: AgentState):
        messages = state["messages"]
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))

    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile()
