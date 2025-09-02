import os
from sqlalchemy.orm import Session
from models.database import SessionLocal, engine
from models.models import Doctor, MedicalSpecialization, Base
from datetime import datetime

# Create all tables
Base.metadata.create_all(bind=engine)

def create_dummy_doctors():
    """Create dummy doctor data for testing."""
    db = SessionLocal()
    
    try:
        # Check if doctors already exist
        if db.query(Doctor).count() > 0:
            print("Doctors already exist in database")
            return
        
        # Create medical specializations
        specializations = [
            {"name": "General Medicine", "description": "Primary healthcare and general medical conditions"},
            {"name": "Cardiology", "description": "Heart and cardiovascular system disorders"},
            {"name": "Dermatology", "description": "Skin, hair, and nail conditions"},
            {"name": "Orthopedics", "description": "Bone, joint, and muscle disorders"},
            {"name": "Neurology", "description": "Brain and nervous system disorders"},
            {"name": "Pediatrics", "description": "Medical care for infants, children, and adolescents"},
            {"name": "Gynecology", "description": "Women's reproductive health"},
            {"name": "Ophthalmology", "description": "Eye and vision disorders"},
            {"name": "ENT", "description": "Ear, nose, and throat conditions"},
            {"name": "Psychiatry", "description": "Mental health and behavioral disorders"}
        ]
        
        for spec_data in specializations:
            spec = MedicalSpecialization(**spec_data)
            db.add(spec)
        
        db.commit()
        
        # Create dummy doctors
        doctors_data = [
            {
                "name": "Dr. Sarah Johnson",
                "specialization": "General Medicine",
                "experience_years": 12,
                "location": "New York, NY",
                "contact": "+1-555-0101",
                "availability": ["Monday", "Tuesday", "Wednesday", "Friday"],
                "consultation_fee": 150.0,
                "rating": 4.8,
                "bio": "Experienced general practitioner with focus on preventive care and chronic disease management."
            },
            {
                "name": "Dr. Michael Chen",
                "specialization": "Cardiology",
                "experience_years": 18,
                "location": "Los Angeles, CA",
                "contact": "+1-555-0102",
                "availability": ["Monday", "Wednesday", "Thursday", "Friday"],
                "consultation_fee": 300.0,
                "rating": 4.9,
                "bio": "Board-certified cardiologist specializing in interventional cardiology and heart disease prevention."
            },
            {
                "name": "Dr. Emily Rodriguez",
                "specialization": "Dermatology",
                "experience_years": 10,
                "location": "Miami, FL",
                "contact": "+1-555-0103",
                "availability": ["Tuesday", "Wednesday", "Thursday", "Saturday"],
                "consultation_fee": 200.0,
                "rating": 4.7,
                "bio": "Dermatologist with expertise in medical and cosmetic dermatology, skin cancer screening."
            },
            {
                "name": "Dr. James Wilson",
                "specialization": "Orthopedics",
                "experience_years": 15,
                "location": "Chicago, IL",
                "contact": "+1-555-0104",
                "availability": ["Monday", "Tuesday", "Thursday", "Friday"],
                "consultation_fee": 250.0,
                "rating": 4.6,
                "bio": "Orthopedic surgeon specializing in sports medicine and joint replacement surgery."
            },
            {
                "name": "Dr. Lisa Thompson",
                "specialization": "Neurology",
                "experience_years": 20,
                "location": "Boston, MA",
                "contact": "+1-555-0105",
                "availability": ["Monday", "Wednesday", "Friday"],
                "consultation_fee": 350.0,
                "rating": 4.9,
                "bio": "Neurologist with expertise in epilepsy, stroke, and neurodegenerative diseases."
            },
            {
                "name": "Dr. Robert Kim",
                "specialization": "Pediatrics",
                "experience_years": 8,
                "location": "Seattle, WA",
                "contact": "+1-555-0106",
                "availability": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
                "consultation_fee": 180.0,
                "rating": 4.8,
                "bio": "Pediatrician dedicated to comprehensive healthcare for children from birth to adolescence."
            },
            {
                "name": "Dr. Maria Garcia",
                "specialization": "Gynecology",
                "experience_years": 14,
                "location": "Houston, TX",
                "contact": "+1-555-0107",
                "availability": ["Tuesday", "Wednesday", "Thursday", "Friday"],
                "consultation_fee": 220.0,
                "rating": 4.7,
                "bio": "OB/GYN with focus on women's health, pregnancy care, and minimally invasive surgery."
            },
            {
                "name": "Dr. David Lee",
                "specialization": "Ophthalmology",
                "experience_years": 16,
                "location": "San Francisco, CA",
                "contact": "+1-555-0108",
                "availability": ["Monday", "Wednesday", "Thursday", "Friday"],
                "consultation_fee": 280.0,
                "rating": 4.8,
                "bio": "Ophthalmologist specializing in cataract surgery, retinal diseases, and LASIK procedures."
            },
            {
                "name": "Dr. Jennifer Brown",
                "specialization": "ENT",
                "experience_years": 11,
                "location": "Denver, CO",
                "contact": "+1-555-0109",
                "availability": ["Tuesday", "Wednesday", "Thursday", "Saturday"],
                "consultation_fee": 190.0,
                "rating": 4.6,
                "bio": "ENT specialist with expertise in sinus disorders, hearing loss, and throat conditions."
            },
            {
                "name": "Dr. Andrew Miller",
                "specialization": "Psychiatry",
                "experience_years": 13,
                "location": "Phoenix, AZ",
                "contact": "+1-555-0110",
                "availability": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
                "consultation_fee": 200.0,
                "rating": 4.7,
                "bio": "Psychiatrist specializing in anxiety, depression, and cognitive behavioral therapy."
            }
        ]
        
        for doctor_data in doctors_data:
            doctor = Doctor(**doctor_data)
            db.add(doctor)
        
        db.commit()
        print(f"Successfully created {len(doctors_data)} dummy doctors")
        
    except Exception as e:
        print(f"Error creating dummy data: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_dummy_doctors()
