import os
from fastapi import FastAPI, HTTPException, Depends, status, UploadFile, File, Form, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, timedelta
from jose import JWTError, jwt
import uuid
import json
import io

# Import our modules
from auth.db import (
    get_password_hash, create_access_token, authenticate_user, 
    create_user, get_user_by_email, verify_token
)
from models.database import get_db, engine, Base
from sqlalchemy import create_engine, String
from sqlalchemy.pool import NullPool
from models.models import User, Conversation, Doctor, Appointment, Report, MedicalSpecialization
from schemas.schemas import (
    UserCreate, Token, TokenData, ConversationCreate, 
    ConversationResponse, ChatRequest, ChatResponse,
    ImageAnalysisRequest, ImageAnalysisResponse
)
from speech.STT import SpeechToTextService
from speech.TTS import TextToSpeechService
from imageconvertor.imagetobase64 import ImageProcessor
from email_service.emailsmtp import EmailService
from report.pdf_generator import PDFReportGenerator
from allmodels.visionmodel import MedicalVisionAnalyzer
from allmodels.medical_agent import MedicalAIAgent

# Initialize FastAPI
app = FastAPI(
    title="Medical AI Assistant API",
    description="API for Medical AI Assistant with image analysis and report generation",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-here")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")



@app.on_event("startup")
def startup_event():
    """Creates database tables on application startup."""
    print("--- Running startup event: Creating database tables ---")
    import psycopg2
    
    conn_string = os.getenv("DATABASE_URL")
    try:
        with psycopg2.connect(conn_string) as conn:
            print("Connection established with psycopg2")
            
            with conn.cursor() as cur:
                # Create users table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS public.users (
                        id SERIAL PRIMARY KEY,
                        email VARCHAR(255) UNIQUE NOT NULL,
                        password_hash VARCHAR(255) NOT NULL,
                        name VARCHAR(255) NOT NULL,
                        is_active BOOLEAN DEFAULT TRUE,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # Create medical_specializations table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS public.medical_specializations (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(255) UNIQUE NOT NULL,
                        description TEXT,
                        keywords JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # Add keywords column if it doesn't exist
                cur.execute("""
                    DO $$
                    BEGIN
                        IF NOT EXISTS (SELECT 1 FROM information_schema.columns 
                                     WHERE table_schema = 'public' 
                                     AND table_name = 'medical_specializations' 
                                     AND column_name = 'keywords') THEN
                            ALTER TABLE public.medical_specializations ADD COLUMN keywords JSONB;
                            RAISE NOTICE 'Added keywords column to medical_specializations table';
                        END IF;
                    END $$;
                """)
                
                # Create doctors table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS public.doctors (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(255) NOT NULL,
                        specialization_id INTEGER REFERENCES public.medical_specializations(id),
                        email VARCHAR(255) UNIQUE NOT NULL,
                        phone VARCHAR(20),
                        experience_years INTEGER,
                        consultation_fee DECIMAL(10,2),
                        rating DECIMAL(3,2),
                        location VARCHAR(255),
                        contact VARCHAR(255),
                        availability JSONB,
                        is_available BOOLEAN DEFAULT TRUE,
                        profile_image VARCHAR(500),
                        bio TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # Create conversations table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS public.conversations (
                        id SERIAL PRIMARY KEY,
                        user_id INTEGER REFERENCES public.users(id),
                        message TEXT NOT NULL,
                        response TEXT,
                        message_type VARCHAR(50) DEFAULT 'text',
                        image_path VARCHAR(500),
                        audio_path VARCHAR(500),
                        analysis_data JSONB,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # Create appointments table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS public.appointments (
                        id SERIAL PRIMARY KEY,
                        user_id INTEGER REFERENCES public.users(id),
                        doctor_id INTEGER REFERENCES public.doctors(id),
                        requested_date TIMESTAMP NOT NULL,
                        status VARCHAR(50) DEFAULT 'pending',
                        notes TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # Create reports table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS public.reports (
                        id SERIAL PRIMARY KEY,
                        user_id INTEGER REFERENCES public.users(id),
                        doctor_id INTEGER REFERENCES public.doctors(id),
                        report_id VARCHAR(255) UNIQUE NOT NULL,
                        conversation_ids INTEGER[],
                        file_path VARCHAR(500),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # Add missing columns to existing tables if they don't exist
                # Add missing columns to tables
                try:
                    # Conversations table
                    cur.execute("ALTER TABLE public.conversations ADD COLUMN IF NOT EXISTS image_path VARCHAR(500);")
                    cur.execute("ALTER TABLE public.conversations ADD COLUMN IF NOT EXISTS audio_path VARCHAR(500);")
                    print("✓ Added missing columns to conversations table")
                    
                    # Medical specializations table
                    cur.execute("""
                        ALTER TABLE public.medical_specializations 
                        ADD COLUMN IF NOT EXISTS keywords JSONB;
                    """)
                    print("✓ Added keywords column to medical_specializations table")
                    
                    # Doctors table columns
                    cur.execute("""
                        ALTER TABLE public.doctors 
                        ADD COLUMN IF NOT EXISTS contact VARCHAR(255);
                        
                        ALTER TABLE public.doctors 
                        ADD COLUMN IF NOT EXISTS profile_image VARCHAR(500);
                        
                        ALTER TABLE public.doctors 
                        ADD COLUMN IF NOT EXISTS bio TEXT;
                    """)
                    print("✓ Added missing columns to doctors table")
                    
                except Exception as e:
                    print(f"Note: Could not add columns (may already exist): {e}")
                
                # Commit all changes
                conn.commit()
                print("✓ Database tables created successfully with psycopg2!")
                
    except Exception as e:
        print(f"ERROR: Could not create database tables during startup: {e}")
    
    print("--- Startup event finished ---")

# Initialize services
stt = SpeechToTextService()
tts = TextToSpeechService()
image_processor = ImageProcessor()
email_service = EmailService()
pdf_generator = PDFReportGenerator()
medical_agent = MedicalAIAgent()
vision_analyzer = MedicalVisionAnalyzer()

# Helper functions
async def get_current_user(token: str = Depends(oauth2_scheme), db = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(email=username)
    except JWTError:
        raise credentials_exception
    
    user = db.query(User).filter(User.email == token_data.email).first()
    if user is None:
        raise credentials_exception
    return user

# Routes
@app.get("/")
async def root():
    return {"message": "Welcome to Medical AI Assistant API"}

# Authentication endpoints
@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db = Depends(get_db)):
    print(f"--- LOGIN ATTEMPT ---")
    print(f"Username/Email: {form_data.username}")
    print(f"Password provided: {'Yes' if form_data.password else 'No'}")
    
    # Check if user exists
    from auth.db import get_user_by_email
    user_exists = get_user_by_email(db, form_data.username)
    print(f"User exists in database: {'Yes' if user_exists else 'No'}")
    
    if user_exists:
        print(f"User found - ID: {user_exists.id}, Email: {user_exists.email}, Active: {user_exists.is_active}")
        print(f"Stored password hash: {user_exists.password_hash[:20]}...")
    
    # Attempt authentication
    user = authenticate_user(db, form_data.username, form_data.password)
    print(f"Authentication result: {'SUCCESS' if user else 'FAILED'}")
    
    if not user:
        print("--- LOGIN FAILED: Returning 401 ---")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    print("--- LOGIN SUCCESS: Creating token ---")
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    print(f"Token created successfully")
    return {"access_token": access_token, "token_type": "bearer"}

@app.post("/register")
async def register_user(user: UserCreate, background_tasks: BackgroundTasks, db = Depends(get_db)):
    db_user = get_user_by_email(db, user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    db_user = create_user(db, user)
    
    # Send welcome email in background
    background_tasks.add_task(
        email_service.send_welcome_email,
        user_email=user.email,
        user_name=user.name
    )
    
    return {"message": "User registered successfully", "user_id": db_user.id}

# Conversation endpoints
@app.post("/conversations/")
async def create_conversation(
    conversation: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    db_conversation = Conversation(
        user_id=current_user.id,
        message=conversation.message,
        response="",  # Will be filled by AI
        message_type=conversation.message_type
    )
    db.add(db_conversation)
    db.commit()
    db.refresh(db_conversation)
    return {"conversation_id": db_conversation.id, "message": "Conversation created"}

@app.get("/conversations/")
async def list_conversations(
    skip: int = 0, 
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    conversations = db.query(Conversation).filter(Conversation.user_id == current_user.id).offset(skip).limit(limit).all()
    return [{"id": c.id, "message": c.message, "response": c.response, "timestamp": c.timestamp} for c in conversations]

# Medical AI endpoints
@app.post("/analyze/text")
async def analyze_text(
    text: str = Form(...),
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    try:
        # Create a new conversation entry
        conversation = Conversation(
            user_id=current_user.id,
            message=text,
            response="",  # Will be filled by the AI response
            message_type="text"
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        
        # Process text with medical AI
        response = await medical_agent.process_text(text, str(conversation.id))
        
        # Update the conversation with the response
        conversation.response = response
        db.commit()
        
        # Generate speech from response
        audio_data = tts.generate_medical_response(response)
        
        return {
            "text_response": response,
            "audio_response": audio_data,
            "conversation_id": conversation.id,  # Return the generated ID
            "follow_up_questions": [],
            "suggested_actions": []
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze/image")
async def analyze_image(
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    try:
        # Read and validate image
        try:
            image_data = await file.read()
            if not image_data:
                raise ValueError("Received empty image data")
                
            print(f"[DEBUG] Read {len(image_data)} bytes of image data")
            
            # Process image to base64
            import base64
            base64_image = base64.b64encode(image_data).decode('utf-8')
            print(f"[DEBUG] Encoded image to base64, length: {len(base64_image)}")
            
            # Get analysis from vision model
            analysis_result = vision_analyzer.analyze_medical_image(
                base64_image, 
                description or "Analyze this medical image"
            )
            print("[DEBUG] Received analysis result from vision model")
            print(f"Vision model response: {analysis_result}")  # Debug log
            
            if not analysis_result.get("success", False):
                error_msg = analysis_result.get("error", "Failed to analyze image")
                print(f"Vision analysis failed: {error_msg}")
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to analyze image: {error_msg}"
                )
        except Exception as e:
            print(f"Error in vision model processing: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Error processing image: {str(e)}"
            )
        
        # Extract analysis and generate speech
        analysis = analysis_result.get("analysis", "No analysis available")
        insights = analysis_result.get("medical_insights", [])
        recommendations = analysis_result.get("recommendations", [])
        
        # Generate speech from analysis
        audio_data = tts.generate_medical_response(analysis)
        
        # Save to conversation
        conversation = Conversation(
            user_id=current_user.id,
            message=f"Image analysis: {description or 'Medical image uploaded'}",
            response=analysis,
            message_type="image",
            analysis_data={
                "insights": insights,
                "recommendations": recommendations,
                "confidence_score": analysis_result.get("confidence_score", 0.0)
            }
        )
        db.add(conversation)
        db.commit()
        
        return {
            "success": True,
            "analysis": analysis,
            "medical_insights": insights,
            "recommendations": recommendations,
            "confidence_score": analysis_result.get("confidence_score", 0.0),
            "audio_summary": audio_data,
            "conversation_id": conversation.id,
            "suggested_next_steps": recommendations[:3]  # Return top 3 recommendations
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Report endpoints
@app.post("/reports/generate")
async def generate_report(
    conversation_ids: List[int],
    include_images: bool = True,
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    try:
        # Get conversations
        conversations = db.query(Conversation).filter(
            Conversation.id.in_(conversation_ids),
            Conversation.user_id == current_user.id
        ).all()
        
        if not conversations:
            raise HTTPException(status_code=404, detail="No conversations found")
        
        # Generate PDF report
        report_id = str(uuid.uuid4())
        
        # Prepare user data
        user_data = {
            "name": current_user.name,
            "email": current_user.email,
            "report_id": report_id,
            "date": datetime.utcnow().strftime("%Y-%m-%d")
        }
        
        # Prepare conversation data
        conversation_data = {
            "messages": [
                {"role": "user" if i % 2 == 0 else "assistant", 
                 "content": c.message if i % 2 == 0 else c.response,
                 "timestamp": c.timestamp.isoformat() if c.timestamp else None}
                for i, c in enumerate(conversations)
            ]
        }
        
        # Prepare analysis results
        analysis_results = {
            "summary": " ".join(c.analysis_data for c in conversations if c.analysis_data),
            "findings": [c.analysis_data for c in conversations if c.analysis_data],
            "recommendations": [],
            "confidence_score": 0.9  # Default confidence score
        }
        
        # Generate the PDF report
        pdf_bytes = pdf_generator.generate_medical_report(
            user_data=user_data,
            conversation_data=conversation_data,
            analysis_results=analysis_results,
            images=None  # Can be populated if you have image analysis
        )
        
        # Save report to database
        report = Report(
            user_id=current_user.id,
            report_id=report_id,
            conversation_ids=conversation_ids,
            file_path=f"reports/{report_id}.pdf"
        )
        db.add(report)
        db.commit()
        
        # Return PDF file
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=medical_report_{report_id}.pdf"}
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Doctor appointment endpoints
@app.get("/doctors/")
async def list_doctors(
    specialization: Optional[str] = None,
    location: Optional[str] = None,
    skip: int = 0,
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    from sqlalchemy.orm import joinedload
    from sqlalchemy import or_
    
    # Start with a base query that joins Doctor with MedicalSpecialization
    query = db.query(Doctor).options(joinedload(Doctor.specialization))
    
    if specialization:
        # Search in specialization name or keywords
        # First try to find exact match in name
        query = query.join(MedicalSpecialization).filter(
            or_(
                MedicalSpecialization.name.ilike(f"%{specialization}%"),
                MedicalSpecialization.keywords.cast(String).ilike(f'%"{specialization}"%')
            )
        )
    
    if location:
        query = query.filter(Doctor.location.ilike(f"%{location}%"))
    
    doctors = query.offset(skip).limit(limit).all()
    
    return [{
        "id": doc.id, 
        "name": doc.name, 
        "specialization": doc.specialization.name if doc.specialization else "General Practitioner",
        "specialization_id": doc.specialization_id,
        "location": doc.location,
        "consultation_fee": float(doc.consultation_fee) if doc.consultation_fee is not None else None,
        "rating": float(doc.rating) if doc.rating is not None else 0.0,
        "availability": doc.availability or {},
        "experience_years": doc.experience_years,
        "contact": doc.contact,
        "profile_image": doc.profile_image,
        "bio": doc.bio
    } for doc in doctors]

@app.post("/appointments/")
async def create_appointment(
    doctor_id: int,
    requested_date: datetime,
    notes: Optional[str] = None,
    background_tasks: BackgroundTasks = BackgroundTasks(),
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    # Check if doctor exists
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=400, detail="Doctor not found")
    
    # Check if time slot is available (simplified check)
    existing_appointment = db.query(Appointment).filter(
        Appointment.doctor_id == doctor_id,
        Appointment.requested_date == requested_date
    ).first()
    
    if existing_appointment:
        raise HTTPException(status_code=400, detail="Time slot not available")
    
    # Create appointment
    appointment = Appointment(
        user_id=current_user.id,
        doctor_id=doctor_id,
        requested_date=requested_date,
        notes=notes or "",
        status="pending"
    )
    
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    
    # Send confirmation email
    background_tasks.add_task(
        email_service.send_appointment_confirmation,
        user_email=current_user.email,
        user_name=current_user.name,
        doctor_name=doctor.name,
        appointment_time=requested_date,
        reason=notes or "General consultation"
    )
    
    return {
        "id": appointment.id,
        "doctor_name": doctor.name,
        "appointment_time": requested_date,
        "status": "pending",
        "message": "Appointment request submitted successfully"
    }

@app.get("/appointments/")
async def list_appointments(
    skip: int = 0,
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    appointments = db.query(Appointment).filter(
        Appointment.user_id == current_user.id
    ).offset(skip).limit(limit).all()
    
    result = []
    for apt in appointments:
        doctor = db.query(Doctor).filter(Doctor.id == apt.doctor_id).first()
        result.append({
            "id": apt.id,
            "doctor_name": doctor.name if doctor else "Unknown",
            "doctor_specialization": doctor.specialization if doctor else "Unknown",
            "appointment_time": apt.requested_date,
            "status": apt.status,
            "notes": apt.notes
        })
    
    return result

# Speech endpoints
@app.post("/speech/transcribe")
async def transcribe_speech(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    try:
        audio_data = await file.read()
        transcription = await stt.transcribe_audio(audio_data)
        return {"transcription": transcription}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/speech/synthesize")
async def synthesize_speech(
    text: str = Form(...),
    current_user: User = Depends(get_current_user)
):
    try:
        audio_data = tts.generate_medical_response(text)
        return {"audio_data": audio_data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow()}

# Run the application
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)