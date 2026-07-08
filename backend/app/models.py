from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from .database import Base
import datetime

class HCP(Base):
    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    specialty = Column(String, nullable=False, index=True)
    hospital = Column(String, nullable=True)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)

    interactions = relationship("Interaction", back_populates="hcp")

class ProductBrochure(Base):
    __tablename__ = "product_brochures"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True, index=True)
    product_category = Column(String, nullable=False)

class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=False)
    date = Column(DateTime, default=datetime.datetime.utcnow)
    sentiment = Column(String, nullable=True) # Positive, Neutral, Negative
    summary = Column(Text, nullable=True)
    brochures_shared = Column(Text, nullable=True) # Stored as JSON string
    followup_date = Column(DateTime, nullable=True)
    followup_notes = Column(Text, nullable=True)
    status = Column(String, default="Draft") # Draft or Completed

    hcp = relationship("HCP", back_populates="interactions")
