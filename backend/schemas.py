from pydantic import BaseModel
from typing import List, Optional, Any
from datetime import date as date_type, time as time_type, datetime

class HCPBase(BaseModel):
    name: str
    specialty: str
    hospital: str
    email: Optional[str] = None
    phone: Optional[str] = None

class HCPCreate(HCPBase):
    pass

class HCP(HCPBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

class InteractionBase(BaseModel):
    hcp_id: int
    interaction_type: str
    date: date_type
    time: time_type
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[List[Any]] = []
    samples_distributed: Optional[List[Any]] = []
    sentiment: Optional[str] = "Neutral"
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    ai_suggestions: Optional[List[str]] = []

class InteractionCreate(InteractionBase):
    pass

class InteractionUpdate(BaseModel):
    hcp_id: Optional[int] = None
    interaction_type: Optional[str] = None
    date: Optional[date_type] = None
    time: Optional[time_type] = None
    attendees: Optional[str] = None
    topics_discussed: Optional[str] = None
    materials_shared: Optional[List[Any]] = None
    samples_distributed: Optional[List[Any]] = None
    sentiment: Optional[str] = None
    outcomes: Optional[str] = None
    follow_up_actions: Optional[str] = None
    ai_suggestions: Optional[List[str]] = None

class Interaction(InteractionBase):
    id: int
    created_at: datetime
    updated_at: datetime
    hcp: Optional[HCPBase] = None

    class Config:
        from_attributes = True

class ChatMessageRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"

class ChatMessageResponse(BaseModel):
    response: str
    tool_calls: Optional[List[dict]] = []
    draft_interaction: Optional[dict] = None
