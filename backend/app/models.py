from datetime import datetime
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class User(Base):
    __tablename__="users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    name: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String, default="SECURITY_ANALYST")
    password_hash: Mapped[str] = mapped_column(String)

class Asset(Base):
    __tablename__="network_assets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    asset_id: Mapped[str] = mapped_column(String, unique=True, index=True)
    name: Mapped[str] = mapped_column(String)
    asset_type: Mapped[str] = mapped_column(String)
    ip_address: Mapped[str] = mapped_column(String)
    criticality: Mapped[int] = mapped_column(Integer, default=50)
    vulnerability_score: Mapped[int] = mapped_column(Integer, default=50)
    status: Mapped[str] = mapped_column(String, default="SECURE")

class NetworkConnection(Base):
    __tablename__="network_connections"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    source_asset_id: Mapped[str] = mapped_column(String)
    destination_asset_id: Mapped[str] = mapped_column(String)

class Simulation(Base):
    __tablename__="simulations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    scenario: Mapped[str] = mapped_column(String)
    target_asset_id: Mapped[str] = mapped_column(String)
    intensity: Mapped[int] = mapped_column(Integer)
    duration: Mapped[int] = mapped_column(Integer)
    event_count: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String, default="CREATED")
    random_seed: Mapped[int] = mapped_column(Integer, default=42)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class SyntheticEvent(Base):
    __tablename__="synthetic_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    simulation_id: Mapped[int] = mapped_column(Integer, ForeignKey("simulations.id"), index=True)
    event_category: Mapped[str] = mapped_column(String)
    source_asset: Mapped[str] = mapped_column(String)
    destination_asset: Mapped[str] = mapped_column(String)
    protocol: Mapped[str] = mapped_column(String)
    packet_count: Mapped[int] = mapped_column(Integer)
    byte_count: Mapped[int] = mapped_column(Integer)
    duration: Mapped[float] = mapped_column(Float)
    failed_logins: Mapped[int] = mapped_column(Integer)
    prediction: Mapped[str | None] = mapped_column(String, nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    anomaly_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class RiskAssessment(Base):
    __tablename__="risk_assessments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    asset_id: Mapped[str] = mapped_column(String)
    likelihood: Mapped[float] = mapped_column(Float)
    impact: Mapped[float] = mapped_column(Float)
    risk_score: Mapped[float] = mapped_column(Float)
    risk_category: Mapped[str] = mapped_column(String)
    explanation: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Incident(Base):
    __tablename__="incidents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    incident_id: Mapped[str] = mapped_column(String, unique=True)
    category: Mapped[str] = mapped_column(String)
    severity: Mapped[str] = mapped_column(String)
    related_asset: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String, default="INVESTIGATING")
    notes: Mapped[str] = mapped_column(Text, default="")
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class Recommendation(Base):
    __tablename__="recommendations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String)
    reason: Mapped[str] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(String)
    related_asset: Mapped[str] = mapped_column(String)
    expected_benefit: Mapped[str] = mapped_column(String)
    action: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String, default="PENDING")

class Experiment(Base):
    __tablename__="experiments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String)
    configuration: Mapped[str] = mapped_column(Text)
    random_seed: Mapped[int] = mapped_column(Integer)
    model_version: Mapped[str] = mapped_column(String)
    results: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

class ModelRegistry(Base):
    __tablename__="model_registry"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    version: Mapped[str] = mapped_column(String)
    algorithm: Mapped[str] = mapped_column(String)
    training_dataset: Mapped[str] = mapped_column(String)
    metrics: Mapped[str] = mapped_column(Text)
    model_file: Mapped[str] = mapped_column(String)
    deployed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
