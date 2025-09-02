from pydantic import BaseModel, EmailStr, validator
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum

# Enums
class MessageType(str, Enum):
    TEXT = "text"
    VOICE = "voice"
    IMAGE = "image"

class AppointmentStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    COMPLETED = "completed"

# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    name: str

class UserCreate(UserBase):
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserProfile(User):
    total_conversations: int = 0
    total_appointments: int = 0
    total_reports: int = 0

# Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

# Conversation Schemas
class ConversationBase(BaseModel):
    message: str
    message_type: MessageType = MessageType.TEXT

class ConversationCreate(ConversationBase):
    pass

class ConversationResponse(BaseModel):
    id: int
    message: str
    response: str
    message_type: str
    timestamp: datetime
    analysis_data: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True

# AI Agent Schemas
class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[List[Dict[str, str]]] = []

class ChatResponse(BaseModel):
    response: str
    conversation_id: int
    suggestions: Optional[List[str]] = []
    doctor_recommendations: Optional[List[Dict[str, Any]]] = []

class VoiceRequest(BaseModel):
    audio_data: str  # Base64 encoded audio
    format: str = "wav"

class VoiceResponse(BaseModel):
    transcription: str
    response: str
    audio_response: str  # Base64 encoded audio response
    conversation_id: int

class ImageAnalysisRequest(BaseModel):
    image_data: str  # Base64 encoded image
    description: Optional[str] = ""

class ImageAnalysisResponse(BaseModel):
    analysis: str
    medical_insights: List[str]
    recommendations: List[str]
    conversation_id: int
    confidence_score: Optional[float] = None

# Doctor Schemas
class DoctorBase(BaseModel):
    name: str
    specialization: str
    experience_years: int
    location: str
    contact: str
    availability: List[str]
    consultation_fee: float
    bio: Optional[str] = None

class DoctorCreate(DoctorBase):
    pass

class Doctor(DoctorBase):
    id: int
    rating: float
    profile_image: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class DoctorSearch(BaseModel):
    specialization: Optional[str] = None
    location: Optional[str] = None
    max_fee: Optional[float] = None
    min_rating: Optional[float] = None
    availability_day: Optional[str] = None

class DoctorSuggestion(BaseModel):
    doctors: List[Doctor]
    reasoning: str
    match_score: float

# Appointment Schemas
class AppointmentBase(BaseModel):
    doctor_id: int
    requested_date: datetime
    notes: Optional[str] = None

class AppointmentCreate(AppointmentBase):
    pass

class Appointment(AppointmentBase):
    id: int
    user_id: int
    status: AppointmentStatus
    created_at: datetime
    doctor: Doctor
    
    class Config:
        from_attributes = True

# Report Schemas
class ReportRequest(BaseModel):
    conversation_ids: List[int]
    include_images: bool = True
    email_delivery: bool = True

class ReportResponse(BaseModel):
    report_id: str
    file_path: str
    download_url: str
    email_sent: bool
    generated_at: datetime

class Report(BaseModel):
    id: int
    report_id: str
    conversation_ids: List[int]
    file_path: str
    email_sent: bool
    generated_at: datetime
    
    class Config:
        from_attributes = True

# Password Reset Schemas
class PasswordResetRequest(BaseModel):
    email: EmailStr

class PasswordReset(BaseModel):
    token: str
    new_password: str

# Medical Specialization Schema
class MedicalSpecialization(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    keywords: Optional[List[str]] = []
    
    class Config:
        from_attributes = True

# Dashboard Schema
class UserDashboard(BaseModel):
    user: UserProfile
    recent_conversations: List[ConversationResponse]
    upcoming_appointments: List[Appointment]
    recent_reports: List[Report]
    health_insights: Optional[Dict[str, Any]] = None

# Error Response Schema
class ErrorResponse(BaseModel):
    detail: str
    error_code: Optional[str] = None
    timestamp: datetime = datetime.now()

# Success Response Schema
class SuccessResponse(BaseModel):
    message: str
    data: Optional[Dict[str, Any]] = None
    timestamp: datetime = datetime.now()
