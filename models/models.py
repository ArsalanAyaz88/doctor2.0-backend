from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    __table_args__ = {'schema': 'public'}
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    name = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    conversations = relationship("Conversation", back_populates="user")
    appointments = relationship("Appointment", back_populates="user")
    reports = relationship("Report", back_populates="user")

class Conversation(Base):
    __tablename__ = "conversations"
    __table_args__ = {'schema': 'public'}
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("public.users.id"), nullable=False)
    message = Column(Text, nullable=False)
    response = Column(Text, nullable=False)
    message_type = Column(String, default="text")  # text, voice, image
    image_path = Column(String, nullable=True)
    audio_path = Column(String, nullable=True)
    analysis_data = Column(JSON, nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="conversations")

class Doctor(Base):
    __tablename__ = "doctors"
    __table_args__ = {'schema': 'public'}
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    specialization_id = Column(Integer, ForeignKey('public.medical_specializations.id'), nullable=True)
    experience_years = Column(Integer, nullable=False)
    location = Column(String, nullable=False)
    contact = Column(String, nullable=False)
    availability = Column(JSON, nullable=False)  # List of available days
    consultation_fee = Column(Float, nullable=False)
    rating = Column(Float, default=0.0)
    profile_image = Column(String, nullable=True)
    bio = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    appointments = relationship("Appointment", back_populates="doctor")
    specialization = relationship("MedicalSpecialization")

class Appointment(Base):
    __tablename__ = "appointments"
    __table_args__ = {'schema': 'public'}
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("public.users.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("public.doctors.id"), nullable=False)
    requested_date = Column(DateTime, nullable=False)
    status = Column(String, default="pending")  # pending, confirmed, cancelled, completed
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="appointments")
    doctor = relationship("Doctor", back_populates="appointments")

class Report(Base):
    __tablename__ = "reports"
    __table_args__ = {'schema': 'public'}
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("public.users.id"), nullable=False)
    report_id = Column(String, unique=True, nullable=False)  # Unique report identifier
    conversation_ids = Column(JSON, nullable=False)  # List of conversation IDs included
    file_path = Column(String, nullable=False)
    email_sent = Column(Boolean, default=False)
    generated_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="reports")

class MedicalSpecialization(Base):
    __tablename__ = "medical_specializations"
    __table_args__ = {'schema': 'public'}
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(Text, nullable=True)
    keywords = Column(JSON, nullable=True)  # Keywords for AI matching
    created_at = Column(DateTime(timezone=True), server_default=func.now())
