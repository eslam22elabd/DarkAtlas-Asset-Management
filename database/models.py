from sqlalchemy import Column, String, DateTime, JSON, ForeignKey
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.dialects.postgresql import JSONB, ARRAY
from datetime import datetime

Base = declarative_base()

class Asset(Base):
    __tablename__ = "assets"

    id = Column(String, primary_key=True, index=True)
    type = Column(String, index=True, nullable=False) # domain, subdomain, etc.
    value = Column(String, index=True, nullable=False)
    status = Column(String, default="active")
    source = Column(String)
    
    first_seen = Column(DateTime, default=datetime.utcnow)
    last_seen = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Using ARRAY and JSONB for fast data searching.
    tags = Column(ARRAY(String), default=[])
    metadata_ = Column(JSONB, default={})

class Relationship(Base):
    __tablename__ = "relationships"

    id = Column(String, primary_key=True) 
    source_asset_id = Column(String, ForeignKey("assets.id"), index=True)
    target_asset_id = Column(String, ForeignKey("assets.id"), index=True)
    rel_type = Column(String) # parent, cover
    