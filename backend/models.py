from sqlalchemy import Column, Integer, String, Text, Date, Time, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
import datetime
from database import Base

class HCP(Base):
    __tablename__ = "hcps"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    specialty = Column(String(100), nullable=False)
    hospital = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=True)
    phone = Column(String(30), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    interactions = relationship("Interaction", back_populates="hcp", cascade="all, delete-orphan")

class Interaction(Base):
    __tablename__ = "interactions"
    
    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=False)
    interaction_type = Column(String(50), nullable=False)  # Meeting, Call, Email, Webinar, etc.
    date = Column(Date, nullable=False)
    time = Column(Time, nullable=False)
    attendees = Column(Text, nullable=True)
    topics_discussed = Column(Text, nullable=True)
    materials_shared = Column(JSON, default=list)  # List of materials, e.g. [{"id": "m1", "name": "OncoBoost Phase III PDF"}]
    samples_distributed = Column(JSON, default=list)  # List of samples, e.g. [{"id": "s1", "name": "OncoBoost 10mg Starter Kit"}]
    sentiment = Column(String(20), default="Neutral")  # Positive, Neutral, Negative
    outcomes = Column(Text, nullable=True)
    follow_up_actions = Column(Text, nullable=True)
    ai_suggestions = Column(JSON, default=list)  # List of strings, e.g. ["Schedule follow-up meeting in 2 weeks"]
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    
    hcp = relationship("HCP", back_populates="interactions")
