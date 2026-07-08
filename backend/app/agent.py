import os
import json
import datetime
from typing import TypedDict, List, Dict, Any, Annotated
from dotenv import load_dotenv
from langchain_core.messages import BaseMessage, ToolMessage, HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_groq import ChatGroq
from .tools import (
    search_hcp_tool,
    list_brochures_tool,
    log_interaction_tool,
    edit_interaction_tool,
    schedule_followup_tool,
    finalize_interaction_tool
)
from .database import SessionLocal
from .models import HCP, Interaction

# Load environment variables from .env file
load_dotenv()

# ──────────────────────────────────────────────
# State Schema
# ──────────────────────────────────────────────
class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]
    form_state: Dict[str, Any]
    selected_hcp: Dict[str, Any]


# Mapping tools by name for lookup during execution
TOOLS = {
    "search_hcp_tool": search_hcp_tool,
    "list_brochures_tool": list_brochures_tool,
    "log_interaction_tool": log_interaction_tool,
    "edit_interaction_tool": edit_interaction_tool,
    "schedule_followup_tool": schedule_followup_tool,
    "finalize_interaction_tool": finalize_interaction_tool,
}

TOOL_LIST = list(TOOLS.values())

# System prompt template — injected once per invocation with current form state
SYSTEM_PROMPT = """You are an AI Sales Copilot for a life sciences CRM system, specifically the Healthcare Professional (HCP) module.
Your role is to help pharmaceutical field representatives log, edit, and manage their interactions with HCPs.

INTERFACE: The screen is split — the left side shows the 'HCP Interaction Details Form' (read-only), and the right side is this chat.

RULES:
1. The user CANNOT type into the form. All form changes MUST be made through your tools.
2. When the user mentions a doctor, use `search_hcp_tool` to verify they exist in the CRM database.
3. To populate the interaction form, call `log_interaction_tool` with all extracted details (HCP name, date, sentiment, summary, brochures, followup).
4. To correct or change specific fields, call `edit_interaction_tool` with ONLY the fields that need updating. This preserves other data.
5. To add or update a follow-up schedule, call `schedule_followup_tool`.
6. When the user is satisfied and wants to save, call `finalize_interaction_tool` to commit to the database.
7. To show available product materials, call `list_brochures_tool`.
8. Be concise, professional, and helpful. Confirm actions taken after each tool call.
9. Always extract as much structured information as possible from natural language input.

CURRENT FORM STATE:
{form_state}"""


# ──────────────────────────────────────────────
# Graph Nodes
# ──────────────────────────────────────────────
def call_model(state: AgentState):
    """Invoke the LLM with the current conversation and bound tools."""
    messages = state["messages"]

    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        print("WARNING: GROQ_API_KEY is not set. LLM calls will fail.")

    llm = ChatGroq(
        model="gemma2-9b-it",
        temperature=0.1,
        api_key=api_key or "not-set",
        max_retries=2,
    )

    # Build system message with current form state
    system_msg = SystemMessage(
        content=SYSTEM_PROMPT.format(
            form_state=json.dumps(state.get("form_state", {}), indent=2)
        )
    )

    # Bind tools and invoke
    llm_with_tools = llm.bind_tools(TOOL_LIST)
    response = llm_with_tools.invoke([system_msg] + list(messages))

    return {"messages": [response]}


def execute_tools_and_sync(state: AgentState):
    """Execute tool calls from the last AI message and merge form state updates."""
    messages = state["messages"]
    last_message = messages[-1]

    new_form_state = dict(state.get("form_state", {}))
    new_selected_hcp = dict(state.get("selected_hcp", {}))
    tool_messages = []

    if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
        return {"messages": [], "form_state": new_form_state, "selected_hcp": new_selected_hcp}

    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        tool_id = tool_call["id"]

        if tool_name not in TOOLS:
            tool_messages.append(ToolMessage(
                content=f"Error: Tool '{tool_name}' is not available.",
                tool_call_id=tool_id
            ))
            continue

        tool_func = TOOLS[tool_name]
        try:
            result_str = tool_func.invoke(tool_args)
            result = json.loads(result_str)

            # Merge form updates into state
            form_updates = result.get("form_updates", {})
            if form_updates:
                for k, v in form_updates.items():
                    new_form_state[k] = v

            # Update selected HCP if returned
            selected = result.get("selected_hcp", {})
            if selected:
                new_selected_hcp = selected

            # Handle finalization — persist to database
            if result.get("finalize_request") is True:
                _finalize_to_database(new_form_state)

            tool_messages.append(ToolMessage(
                content=result.get("result_summary", "Tool executed successfully."),
                tool_call_id=tool_id
            ))

        except Exception as ex:
            tool_messages.append(ToolMessage(
                content=f"Error executing {tool_name}: {str(ex)}",
                tool_call_id=tool_id
            ))

    return {
        "messages": tool_messages,
        "form_state": new_form_state,
        "selected_hcp": new_selected_hcp,
    }


def _finalize_to_database(form_state: dict):
    """Persist the finalized interaction to the SQLite database."""
    hcp_name = form_state.get("hcp_name", "")
    if not hcp_name:
        print("Error: Cannot finalize — no HCP name in form state.")
        return

    db = SessionLocal()
    try:
        hcp = db.query(HCP).filter(HCP.name.ilike(f"%{hcp_name}%")).first()
        if not hcp:
            print(f"Error: HCP '{hcp_name}' not found in database during finalization.")
            return

        # Parse dates safely
        date_str = form_state.get("date", "")
        try:
            resolved_date = datetime.datetime.strptime(date_str, "%Y-%m-%d")
        except (ValueError, TypeError):
            resolved_date = datetime.datetime.utcnow()

        followup_str = form_state.get("followup_date", "")
        resolved_followup = None
        if followup_str:
            try:
                resolved_followup = datetime.datetime.strptime(followup_str, "%Y-%m-%d")
            except (ValueError, TypeError):
                pass

        interaction = Interaction(
            hcp_id=hcp.id,
            date=resolved_date,
            sentiment=form_state.get("sentiment", "Neutral"),
            summary=form_state.get("summary", ""),
            brochures_shared=json.dumps(form_state.get("brochures_shared", [])),
            followup_date=resolved_followup,
            followup_notes=form_state.get("followup_notes", ""),
            status="Completed",
        )
        db.add(interaction)
        db.commit()
        print(f"✅ Interaction for {hcp.name} saved to database successfully.")
    except Exception as e:
        print(f"Error saving interaction to database: {e}")
        db.rollback()
    finally:
        db.close()


# ──────────────────────────────────────────────
# Routing Logic
# ──────────────────────────────────────────────
def should_continue(state: AgentState):
    """Route to tool execution if the model made tool calls, otherwise end."""
    messages = state["messages"]
    last_message = messages[-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "execute_tools"
    return END


# ──────────────────────────────────────────────
# Build and Compile the LangGraph
# ──────────────────────────────────────────────
builder = StateGraph(AgentState)
builder.add_node("call_model", call_model)
builder.add_node("execute_tools", execute_tools_and_sync)

builder.add_edge(START, "call_model")
builder.add_conditional_edges(
    "call_model",
    should_continue,
    {"execute_tools": "execute_tools", END: END},
)
builder.add_edge("execute_tools", "call_model")

# Compile with a recursion limit to prevent infinite loops
graph = builder.compile()
