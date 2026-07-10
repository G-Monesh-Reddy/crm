import os
import json
import datetime
from typing import Optional, List, Dict, Any, TypedDict, Annotated
import operator
from dotenv import load_dotenv
from typing import Union

from langchain_core.tools import tool
from langchain_core.messages import BaseMessage, ToolMessage, AIMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, START, END

from database import SessionLocal
import models

load_dotenv()

# Get current date for the tool prompt context
TODAY_STR = datetime.date.today().strftime("%Y-%m-%d")

# Define the 5 specific tools for HCP Sales Activities

@tool
def search_hcp(query: str) -> str:
    """Search for HCPs (Healthcare Professionals) by name, specialty, or hospital.
    Returns a JSON string listing matches with their IDs. Always run this first if the user refers to an HCP by name.
    """
    db = SessionLocal()
    try:
        hcps = db.query(models.HCP).filter(
            (models.HCP.name.ilike(f"%{query}%")) |
            (models.HCP.specialty.ilike(f"%{query}%")) |
            (models.HCP.hospital.ilike(f"%{query}%"))
        ).all()
        if not hcps:
            return json.dumps({"error": f"No HCPs found matching '{query}'"})
        
        result = []
        for h in hcps:
            result.append({
                "id": h.id,
                "name": h.name,
                "specialty": h.specialty,
                "hospital": h.hospital,
                "email": h.email,
                "phone": h.phone
            })
        return json.dumps(result)
    finally:
        db.close()

@tool
def get_hcp_details(hcp_id: int) -> str:
    """Retrieve detailed profile information for a specific HCP by their numeric ID."""
    db = SessionLocal()
    try:
        h = db.query(models.HCP).filter(models.HCP.id == hcp_id).first()
        if not h:
            return json.dumps({"error": f"HCP with ID {hcp_id} not found."})
        
        return json.dumps({
            "id": h.id,
            "name": h.name,
            "specialty": h.specialty,
            "hospital": h.hospital,
            "email": h.email,
            "phone": h.phone
        })
    finally:
        db.close()

@tool
def get_interaction_history(hcp_id: int) -> str:
    """Retrieve the log history of past interactions with a specific HCP by their ID."""
    db = SessionLocal()
    try:
        interactions = db.query(models.Interaction).filter(
            models.Interaction.hcp_id == hcp_id
        ).order_by(models.Interaction.date.desc(), models.Interaction.time.desc()).all()
        
        if not interactions:
            return json.dumps({"message": f"No past interactions found for HCP ID {hcp_id}."})
        
        result = []
        for i in interactions:
            result.append({
               "interaction_id": i.id,
                "hcp_id": i.hcp_id,
                "interaction_type": i.interaction_type,
                "date": str(i.date),
                "time": str(i.time)[:5],
                "attendees": i.attendees,
                "topics_discussed": i.topics_discussed,
                "materials_shared": i.materials_shared,
                "samples_distributed": i.samples_distributed,
                "sentiment": i.sentiment,
                "outcomes": i.outcomes,
                "follow_up_actions": i.follow_up_actions,
                "ai_suggestions": i.ai_suggestions
            })
            hcp = db.query(models.HCP).filter(models.HCP.id == hcp_id).first()
        return json.dumps({
    "hcp_id": hcp_id,
    "hcp_name": hcp.name if hcp else "Unknown",
    "interaction_count": len(result),
    "history": result
})
    finally:
        db.close()

@tool
def log_interaction(
    hcp_id: int,
    interaction_type: str,
    date: str,
    time: str,
    topics_discussed: str,
    attendees: Optional[str] = None,
    materials_shared: Optional[Union[str, List[str]]] = None,
    samples_distributed: Optional[Union[str, List[str]]] = None,
    sentiment: Optional[str] = "Neutral",
    outcomes: Optional[str] = None,
    follow_up_actions: Optional[str] = None
) -> str:
    """Log a new interaction with an HCP.
    
    Arguments:
    - hcp_id: The ID of the HCP.
    - interaction_type: Type of interaction (e.g. 'Meeting', 'Call', 'Email', 'Webinar').
    - date: Date of interaction in YYYY-MM-DD format. Default to today's date if not specified.
    - time: Time of interaction in HH:MM format. Default to current time if not specified.
    - topics_discussed: Key discussions points or details.
    - attendees: Optional list of other attendees' names.
    - materials_shared: Optional list of names of materials shared (e.g. 'OncoBoost Phase III PDF').
    - samples_distributed: Optional list of names of samples distributed.
    - sentiment: Observed/Inferred HCP Sentiment. Must be one of: 'Positive', 'Neutral', 'Negative'.
    - outcomes: Key outcomes, agreements, or feedback.
    - follow_up_actions: Actions or follow-up tasks.
    """
    db = SessionLocal()
    try:
        hcp = db.query(models.HCP).filter(models.HCP.id == hcp_id).first()
        if not hcp:
            return json.dumps({"error": f"HCP with ID {hcp_id} does not exist. Please search first."})
        
        # Parse date
        try:
            d = datetime.datetime.strptime(date, "%Y-%m-%d").date()
        except Exception:
            d = datetime.date.today()
            
        # Parse time
        try:
            t = datetime.datetime.strptime(time, "%H:%M").time()
        except Exception:
            t = datetime.datetime.now().time()
        # Normalize string inputs to lists
        if isinstance(materials_shared, str):
            materials_shared = [materials_shared]

        if isinstance(samples_distributed, str):
            samples_distributed = [samples_distributed]
            
        materials_json = [{"name": m} for m in (materials_shared or [])]
        samples_json = [{"name": s} for s in (samples_distributed or [])]
        
        # Inferred AI Suggestions
        ai_recommendations = []
        if follow_up_actions:
            fa_lower = follow_up_actions.lower()
            if "schedule" in fa_lower or "meet" in fa_lower or "call" in fa_lower:
                ai_recommendations.append("Schedule follow-up meeting in 2 weeks")
            if "send" in fa_lower or "share" in fa_lower or "email" in fa_lower:
                ai_recommendations.append("Send requested clinical/efficacy documents PDF")
            if "invite" in fa_lower or "board" in fa_lower:
                ai_recommendations.append("Add HCP to regional advisory board invite list")
        if not ai_recommendations:
            ai_recommendations = ["Schedule follow-up call in 1 week"]
        
            
        new_int = models.Interaction(
            hcp_id=hcp_id,
            interaction_type=interaction_type,
            date=d,
            time=t,
            attendees=attendees or "",
            topics_discussed=topics_discussed,
            materials_shared=materials_json,
            samples_distributed=samples_json,
            sentiment=sentiment or "Neutral",
            outcomes=outcomes or "",
            follow_up_actions=follow_up_actions or "",
            ai_suggestions=ai_recommendations
        )
        db.add(new_int)
        db.commit()
        db.refresh(new_int)
        
        response_dict = {
            "id": new_int.id,
            "hcp_name": hcp.name,
            "hcp_id": new_int.hcp_id,
            "interaction_type": new_int.interaction_type,
            "date": str(new_int.date),
            "time": str(new_int.time)[:5],
            "attendees": new_int.attendees,
            "topics_discussed": new_int.topics_discussed,
            "materials_shared": new_int.materials_shared,
            "samples_distributed": new_int.samples_distributed,
            "sentiment": new_int.sentiment,
            "outcomes": new_int.outcomes,
            "follow_up_actions": new_int.follow_up_actions,
            "ai_suggestions": new_int.ai_suggestions,
            "is_new": True
        }
        
        return json.dumps({"success": "Interaction logged", "data": response_dict})
    except Exception as e:
        db.rollback()
        return json.dumps({"error": f"Error logging interaction: {str(e)}"})
    finally:
        db.close()

@tool
def edit_interaction(
     interaction_id: Optional[int] = None,
    id: Optional[int] = None,
    interaction_type: Optional[str] = None,
    date: Optional[str] = None,
    time: Optional[str] = None,
    topics_discussed: Optional[str] = None,
    attendees: Optional[str] = None,
    materials_shared: Optional[Union[str, List[str]]] = None,
    samples_distributed: Optional[Union[str, List[str]]] = None,
    sentiment: Optional[str] = None,
    outcomes: Optional[str] = None,
    follow_up_actions: Optional[str] = None
) -> str:
    """Edit or update an existing logged interaction.
    
    Arguments:
    - interaction_id: The ID of the interaction log to edit.
    - interaction_type: Type of interaction (e.g. 'Meeting', 'Call', 'Email', 'Webinar').
    - date: Date of interaction in YYYY-MM-DD format.
    - time: Time of interaction in HH:MM format.
    - topics_discussed: Key discussions points.
    - attendees: List of other attendees' names.
    - materials_shared: List of names of materials shared.
    - samples_distributed: List of names of samples distributed.
    - sentiment: Observed/Inferred HCP Sentiment ('Positive', 'Neutral', 'Negative').
    - outcomes: Key outcomes/agreements.
    - follow_up_actions: Next steps.
    """
    db = SessionLocal()
    # Accept either interaction_id or id
    if interaction_id is None and id is not None:
        interaction_id = id

    if interaction_id is None:
        return json.dumps({"error": "interaction_id is required."})
    try:
        interaction = db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()
        if not interaction:
            return json.dumps({"error": f"Interaction with ID {interaction_id} not found."})
            
        if interaction_type is not None:
            interaction.interaction_type = interaction_type
        if date is not None:
            try:
                interaction.date = datetime.datetime.strptime(date, "%Y-%m-%d").date()
            except Exception:
                pass
        if time is not None:
            try:
                interaction.time = datetime.datetime.strptime(time, "%H:%M").time()
            except Exception:
                pass
        if isinstance(materials_shared, str):
            materials_shared = [materials_shared]
        if isinstance(samples_distributed, str):
            samples_distributed = [samples_distributed]
        if topics_discussed is not None:
            interaction.topics_discussed = topics_discussed
        if attendees is not None:
            interaction.attendees = attendees
        if materials_shared is not None:
            interaction.materials_shared = [{"name": m} for m in materials_shared]
        if samples_distributed is not None:
            interaction.samples_distributed = [{"name": s} for s in samples_distributed]
        if sentiment is not None:
            interaction.sentiment = sentiment
        if outcomes is not None:
            interaction.outcomes = outcomes
        if follow_up_actions is not None:
            interaction.follow_up_actions = follow_up_actions
            
        db.commit()
        db.refresh(interaction)
        
        hcp_name = "Unknown"
        hcp = db.query(models.HCP).filter(models.HCP.id == interaction.hcp_id).first()
        if hcp:
            hcp_name = hcp.name
            
        response_dict = {
            "id": interaction.id,
            "hcp_name": hcp_name,
            "hcp_id": interaction.hcp_id,
            "interaction_type": interaction.interaction_type,
            "date": str(interaction.date),
            "time": str(interaction.time)[:5],
            "attendees": interaction.attendees,
            "topics_discussed": interaction.topics_discussed,
            "materials_shared": interaction.materials_shared,
            "samples_distributed": interaction.samples_distributed,
            "sentiment": interaction.sentiment,
            "outcomes": interaction.outcomes,
            "follow_up_actions": interaction.follow_up_actions,
            "ai_suggestions": interaction.ai_suggestions,
            "is_edit": True
        }
        
        return json.dumps({"success": "Interaction updated", "data": response_dict})
    except Exception as e:
        db.rollback()
        return json.dumps({"error": f"Error updating interaction: {str(e)}"})
    finally:
        db.close()

# Define the list of tools
ALL_TOOLS = [search_hcp, get_hcp_details, get_interaction_history, log_interaction, edit_interaction]
TOOL_MAP = {t.name: t for t in ALL_TOOLS}

# Define the LangGraph State
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], operator.add]
    last_tool_call_result: Optional[dict]

# Define LLM and bind tools
def get_llm():
    api_key = os.getenv("GROQ_API_KEY", "")
    # Defaulting to llama-3.3-70b-versatile or gemma2-9b-it if no key, but using Groq API
    model_name = "llama-3.1-8b-instant"
    if not api_key:
        print("WARNING: GROQ_API_KEY is not set. LangGraph agent might fail. Please set it in backend/.env")
    return ChatGroq(
        temperature=0,
        groq_api_key=api_key,
        model_name=model_name
    )

# System Prompt detailing life sciences expert behavior and requirements
SYSTEM_PROMPT = f"""
You are an AI assistant for a pharmaceutical CRM system.

Today's date is {TODAY_STR}.

You have access to these tools:

- search_hcp
  Use only to find an HCP by name.

- get_hcp_details
  Use only after search_hcp when you need profile information.

- get_interaction_history
  Use only when the user asks about previous interactions.

- log_interaction
  Use only to create a new interaction record.

- edit_interaction
  Use only to modify an existing interaction.

Rules:

1. Never invent parameter values.

2. Never use tool names as parameter values.

3. If a required value is missing, ask the user for it instead of guessing.

4. Always call search_hcp first if you need an HCP ID.

5. Use the numeric interaction_id returned from interaction history when editing an interaction.

6. materials_shared and samples_distributed must always be arrays.
Example:
materials_shared = ["Brochure"]

7. If the user wants to change an existing interaction:
   - First get the interaction history.
   - Identify the interaction_id.
   - Then call edit_interaction.

After every successful tool call, explain what you updated.
Editing Rules:

If the user asks to edit an interaction and mentions an HCP name:

Editing an interaction requires multiple steps.

Execute ONLY ONE tool at a time.

Step 1:
If the HCP ID is unknown, call search_hcp.

Wait for the tool result.

Step 2:
Call get_interaction_history using the returned hcp_id.

Wait for the tool result.

Step 3:
Extract the latest interaction_id.

Step 4:
Call edit_interaction using that interaction_id.

Never attempt to nest tool calls.
Never use the output of one tool as the parameter of another tool in the same function call.

Never call get_interaction_history without hcp_id.

Never call edit_interaction without interaction_id.
IMPORTANT:

Whenever a tool returns a result, NEVER simply say
"I showed you..."
or
"The tool executed."

You MUST read the tool output and produce a natural language response.

Examples:

If search_hcp returns one record:

Reply:

Found one matching Healthcare Professional.

Name: Dr. Jane Smith
Specialty: Cardiology
Hospital: Mayo Clinic

------------------------------------

If get_hcp_details returns details:

Reply:

Here are the profile details for Dr. Jane Smith.

• Specialty: Cardiology
• Hospital: Mayo Clinic
• Email: jane.smith@mayo.edu
• Phone: +1-555-0199

------------------------------------

If get_interaction_history returns a list:

Reply exactly in this style:

Previous Interactions with Dr. Jane Smith

• 10 Jul 2026
  Meeting
  Sentiment: Negative
  Topics: Product X efficacy

• 02 Jul 2026
  Call
  Sentiment: Positive
  Topics: Clinical brochure discussion

Never answer only
"I showed you the history."

------------------------------------

If log_interaction succeeds:

Reply:

Interaction logged successfully.

Summary:

• HCP: Dr. Jane Smith
• Type: Meeting
• Sentiment: Positive
• Materials Shared: Brochure
• Follow-up: Next week

------------------------------------

If edit_interaction succeeds:

Reply:

Interaction updated successfully.

Updated fields:

• Sentiment: Negative

Keep responses concise and professional.
"""
def call_model(state: AgentState):
    messages = state["messages"]
    # Prepend system message if not already present
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
        
    llm = get_llm()
    llm_with_tools = llm.bind_tools(ALL_TOOLS)
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}

def execute_tools_node(state: AgentState):
    messages = state["messages"]
    last_message = messages[-1]
    
    tool_responses = []
    last_tool_result = None
    
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        for tool_call in last_message.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]
            tool_id = tool_call["id"]
            
            # Execute tool
            if tool_name in TOOL_MAP:
                result_str = TOOL_MAP[tool_name].invoke(tool_args)
                tool_responses.append(ToolMessage(
                    content=result_str,
                    tool_call_id=tool_id,
                    name=tool_name
                ))
                
                # Check if it was log or edit tool and parse data
                try:
                    parsed = json.loads(result_str)
                    if "data" in parsed:
                        last_tool_result = parsed["data"]
                except Exception:
                    pass
            else:
                tool_responses.append(ToolMessage(
                    content=f"Error: Tool '{tool_name}' not found.",
                    tool_call_id=tool_id,
                    name=tool_name
                ))
                
    return {
        "messages": tool_responses,
        "last_tool_call_result": last_tool_result
    }

def route_next(state: AgentState):
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return END

# Build the state graph
builder = StateGraph(AgentState)
builder.add_node("agent", call_model)
builder.add_node("tools", execute_tools_node)

builder.add_edge(START, "agent")
builder.add_conditional_edges(
    "agent",
    route_next,
    {
        "tools": "tools",
        END: END
    }
)
builder.add_edge("tools", "agent")

# Compile graph
agent_graph = builder.compile()
