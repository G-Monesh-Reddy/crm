import os
import datetime
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List, Optional

from database import engine, get_db, Base
import models
import schemas
from agent import agent_graph
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI-First CRM HCP Module Backend")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Seed Mock Data
def seed_database(db: Session):
    # Check if HCPs already exist
    if db.query(models.HCP).count() == 0:
        print("Seeding database with mock HCP data...")
        hcps = [
            models.HCP(
                name="Dr. Jane Smith",
                specialty="Cardiology",
                hospital="Mayo Clinic",
                email="jane.smith@mayo.edu",
                phone="+1-555-0199"
            ),
            models.HCP(
                name="Dr. John Doe",
                specialty="Oncology",
                hospital="MD Anderson Cancer Center",
                email="jdoe@mdanderson.org",
                phone="+1-555-0142"
            ),
            models.HCP(
                name="Dr. Alice Johnson",
                specialty="Pediatrics",
                hospital="Boston Children's Hospital",
                email="alice.johnson@childrens.harvard.edu",
                phone="+1-555-0188"
            ),
            models.HCP(
                name="Dr. Robert Lee",
                specialty="Neurology",
                hospital="Johns Hopkins Hospital",
                email="rlee@jhmi.edu",
                phone="+1-555-0177"
            ),
            models.HCP(
                name="Dr. Sunita Sharma",
                specialty="Oncology",
                hospital="AIIMS Delhi",
                email="ssharma@aiims.edu",
                phone="+91-98765-43210"
            )
        ]
        db.add_all(hcps)
        db.commit()
        
        # Add some initial mock interactions for demonstration
        jane = db.query(models.HCP).filter(models.HCP.name == "Dr. Jane Smith").first()
        john = db.query(models.HCP).filter(models.HCP.name == "Dr. John Doe").first()
        
        if jane and john:
            interactions = [
                models.Interaction(
                    hcp_id=jane.id,
                    interaction_type="Meeting",
                    date=datetime.date.today() - datetime.timedelta(days=10),
                    time=datetime.time(10, 30),
                    attendees="Dr. Jane Smith, Representative",
                    topics_discussed="Introduced CardioShield drug line. Discussed clinical benefits for chronic hypertension.",
                    materials_shared=[{"name": "CardioShield Brochure.pdf"}, {"name": "CardioShield Clinical Trial Phase II.pdf"}],
                    samples_distributed=[{"name": "CardioShield 5mg Starter Pack"}],
                    sentiment="Positive",
                    outcomes="Dr. Smith requested pricing information and clinical comparison with standard beta-blockers.",
                    follow_up_actions="Send pricing information sheet and follow up next week.",
                    ai_suggestions=["Send CardioShield pricing sheet", "Schedule follow-up call"]
                ),
                models.Interaction(
                    hcp_id=john.id,
                    interaction_type="Call",
                    date=datetime.date.today() - datetime.timedelta(days=5),
                    time=datetime.time(14, 15),
                    attendees="Dr. John Doe, Representative",
                    topics_discussed="Discussed OncoBoost immunotherapy drug availability and patient enrollment criteria.",
                    materials_shared=[{"name": "OncoBoost Eligibility Guidelines.pdf"}],
                    samples_distributed=[],
                    sentiment="Neutral",
                    outcomes="Dr. Doe mentioned that patient volume is currently low, but will keep OncoBoost in mind.",
                    follow_up_actions="Send email with next regional clinical conference schedule.",
                    ai_suggestions=["Send conference schedule email", "Check enrollment status in 1 month"]
                )
            ]
            db.add_all(interactions)
            db.commit()
            print("Database seeding completed.")

@app.on_event("startup")
def startup_event():
    db = next(get_db())
    try:
        seed_database(db)
    finally:
        db.close()

# API Routes

@app.get("/api/hcps", response_model=List[schemas.HCP])
def get_hcps(db: Session = Depends(get_db)):
    return db.query(models.HCP).all()

@app.get("/api/hcps/search", response_model=List[schemas.HCP])
def search_hcps(query: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    return db.query(models.HCP).filter(
        (models.HCP.name.ilike(f"%{query}%")) |
        (models.HCP.specialty.ilike(f"%{query}%")) |
        (models.HCP.hospital.ilike(f"%{query}%"))
    ).all()

@app.get("/api/hcps/{hcp_id}", response_model=schemas.HCP)
def get_hcp(hcp_id: int, db: Session = Depends(get_db)):
    hcp = db.query(models.HCP).filter(models.HCP.id == hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")
    return hcp

@app.get("/api/interactions", response_model=List[schemas.Interaction])
def get_interactions(hcp_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(models.Interaction)
    if hcp_id is not None:
        query = query.filter(models.Interaction.hcp_id == hcp_id)
    return query.order_by(models.Interaction.date.desc(), models.Interaction.time.desc()).all()

@app.post("/api/interactions", response_model=schemas.Interaction)
def create_interaction(interaction: schemas.InteractionCreate, db: Session = Depends(get_db)):
    # Verify HCP exists
    hcp = db.query(models.HCP).filter(models.HCP.id == interaction.hcp_id).first()
    if not hcp:
        raise HTTPException(status_code=400, detail="HCP does not exist")
        
    db_interaction = models.Interaction(**interaction.dict())
    
    # Generate auto-suggestions if empty
    if not db_interaction.ai_suggestions:
        db_interaction.ai_suggestions = ["Schedule follow-up call in 1 week"]
        
    db.add(db_interaction)
    db.commit()
    db.refresh(db_interaction)
    return db_interaction

@app.put("/api/interactions/{interaction_id}", response_model=schemas.Interaction)
def update_interaction(interaction_id: int, interaction_data: schemas.InteractionUpdate, db: Session = Depends(get_db)):
    db_interaction = db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()
    if not db_interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
        
    update_dict = interaction_data.dict(exclude_unset=True)
    for key, value in update_dict.items():
        setattr(db_interaction, key, value)
        
    db.commit()
    db.refresh(db_interaction)
    return db_interaction

@app.delete("/api/interactions/{interaction_id}")
def delete_interaction(interaction_id: int, db: Session = Depends(get_db)):
    db_interaction = db.query(models.Interaction).filter(models.Interaction.id == interaction_id).first()
    if not db_interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    db.delete(db_interaction)
    db.commit()
    return {"message": "Interaction deleted successfully"}

# In-memory session store for chat messages
SESSION_MESSAGES = {}

@app.post("/api/chat", response_model=schemas.ChatMessageResponse)
def chat_with_agent(req: schemas.ChatMessageRequest):
    session_id = req.session_id
    if session_id not in SESSION_MESSAGES:
        SESSION_MESSAGES[session_id] = []
        
    # Append the user message
    SESSION_MESSAGES[session_id].append(HumanMessage(content=req.message))
    
    # Run the graph
    try:
        # We need to construct the input state with all history
        input_state = {
            "messages": SESSION_MESSAGES[session_id],
            "last_tool_call_result": None
        }
        
        # Invoke agent
        output_state = agent_graph.invoke(input_state)
        
        # Update session messages
        SESSION_MESSAGES[session_id] = output_state["messages"]
        
        # Extract the final agent message content
        final_message = ""
        # Search backwards for the last AIMessage
        for msg in reversed(output_state["messages"]):
            if isinstance(msg, AIMessage) and msg.content:
                final_message = msg.content
                break
                
        if not final_message:
            final_message = "I have processed your request."
            
        tool_calls = []
        # Check if there were any tool calls in the last AI message
        for msg in reversed(output_state["messages"]):
            if isinstance(msg, AIMessage) and hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    tool_calls.append({
                        "name": tc["name"],
                        "args": tc["args"]
                    })
                break
                
        return schemas.ChatMessageResponse(
            response=final_message,
            tool_calls=tool_calls,
            draft_interaction=output_state.get("last_tool_call_result")
        )
    except Exception as e:
        print(f"Agent execution error: {e}")
        # Remove last human message to avoid corrupted state if it failed
        if SESSION_MESSAGES[session_id]:
            SESSION_MESSAGES[session_id].pop()
        raise HTTPException(status_code=500, detail=f"AI Agent error: {str(e)}")
