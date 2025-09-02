# Medical AI Assistant Backend

A comprehensive FastAPI backend for a medical AI assistant with image analysis, speech processing, and report generation capabilities.

## Features

### 🤖 AI-Powered Medical Analysis
- **Text Analysis**: Natural language processing for medical queries
- **Image Analysis**: Medical image processing using Groq Vision models
- **Speech Processing**: Speech-to-text and text-to-speech capabilities
- **Conversation Management**: Track and manage medical consultations

### 👨‍⚕️ Doctor Appointment System
- **Doctor Directory**: Browse doctors by specialization and location
- **Appointment Booking**: Schedule appointments with available doctors
- **Email Notifications**: Automated appointment confirmations

### 📄 Report Generation
- **PDF Reports**: Professional medical consultation reports
- **Email Delivery**: Automated report delivery via email
- **QR Code Integration**: Easy report identification and access

### 🔐 Security & Authentication
- **JWT Authentication**: Secure user authentication
- **Password Hashing**: Bcrypt password encryption
- **Protected Endpoints**: Role-based access control

## Tech Stack

- **Framework**: FastAPI
- **Database**: SQLAlchemy with PostgreSQL/SQLite
- **AI Models**: OpenAI GPT, Groq Vision
- **Speech**: Whisper (STT), gTTS (TTS)
- **PDF Generation**: ReportLab
- **Email**: SMTP with HTML templates
- **Authentication**: JWT with passlib

## Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd doctor_2_0/backend
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
# or using uv
uv sync
```

3. **Set up environment variables**
Create a `.env` file with the following variables:
```bash
# Database
DATABASE_URL=sqlite:///./medical_assistant.db

# JWT Security
JWT_SECRET_KEY=your-super-secret-jwt-key-here
SECRET_KEY=your-secret-key-here

# OpenAI API
OPENAI_API_KEY=your-openai-api-key

# Groq API
GROQ_API_KEY=your-groq-api-key

# Email Configuration
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SENDER_EMAIL=your-email@gmail.com
SENDER_NAME=Medical AI Assistant

# Frontend URL (for password reset links)
FRONTEND_URL=http://localhost:3000
```

4. **Initialize the database**
```bash
python create_dummy_data.py
```

5. **Run the application**
```bash
python main.py
# or
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Endpoints

### Authentication
- `POST /register` - Register new user
- `POST /token` - Login and get access token

### Conversations
- `POST /conversations/` - Create new conversation
- `GET /conversations/` - List user conversations

### Medical Analysis
- `POST /analyze/text` - Analyze text input
- `POST /analyze/image` - Analyze medical images

### Speech Processing
- `POST /speech/transcribe` - Convert speech to text
- `POST /speech/synthesize` - Convert text to speech

### Doctor & Appointments
- `GET /doctors/` - List available doctors
- `POST /appointments/` - Book appointment
- `GET /appointments/` - List user appointments

### Reports
- `POST /reports/generate` - Generate PDF medical report

### Health Check
- `GET /health` - API health status

## Project Structure

```
backend/
├── allmodels/           # AI models and agents
│   ├── medical_agent.py # Medical AI agent
│   └── visionmodel.py   # Image analysis model
├── auth/                # Authentication system
│   └── db.py           # Auth utilities
├── email/              # Email services
│   └── emailsmtp.py    # SMTP email service
├── imageconvertor/     # Image processing
│   └── imagetobase64.py # Image utilities
├── models/             # Database models
│   ├── database.py     # Database connection
│   └── models.py       # SQLAlchemy models
├── report/             # PDF generation
│   └── pdf_generator.py # Report generator
├── schemas/            # Pydantic schemas
│   └── schemas.py      # API schemas
├── speech/             # Speech processing
│   ├── STT.py         # Speech-to-text
│   └── TTS.py         # Text-to-speech
├── main.py            # FastAPI application
├── create_dummy_data.py # Database seeding
└── requirements.txt   # Dependencies
```

## Usage Examples

### Register a User
```bash
curl -X POST "http://localhost:8000/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "name": "John Doe",
    "password": "securepassword"
  }'
```

### Login
```bash
curl -X POST "http://localhost:8000/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=user@example.com&password=securepassword"
```

### Analyze Text
```bash
curl -X POST "http://localhost:8000/analyze/text" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "text=I have a headache and feel dizzy"
```

### Upload Image for Analysis
```bash
curl -X POST "http://localhost:8000/analyze/image" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@medical_image.jpg" \
  -F "description=X-ray of chest"
```

## Environment Setup

### Required Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | Database connection string | `sqlite:///./medical.db` |
| `JWT_SECRET_KEY` | JWT signing key | `your-secret-key` |
| `OPENAI_API_KEY` | OpenAI API key | `sk-...` |
| `GROQ_API_KEY` | Groq API key | `gsk_...` |
| `SMTP_SERVER` | Email server | `smtp.gmail.com` |
| `SMTP_USERNAME` | Email username | `your-email@gmail.com` |
| `SMTP_PASSWORD` | Email password | `your-app-password` |

## Development

### Running Tests
```bash
pytest tests/
```

### Code Formatting
```bash
black .
isort .
```

### Database Migrations
```bash
alembic revision --autogenerate -m "Description"
alembic upgrade head
```

## Deployment

### Docker
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Production Considerations
- Use PostgreSQL instead of SQLite
- Set up proper logging
- Configure CORS for your frontend domain
- Use environment-specific configuration
- Set up SSL/TLS certificates
- Configure rate limiting
- Set up monitoring and health checks

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For support, email support@medicalai.com or create an issue in the repository.