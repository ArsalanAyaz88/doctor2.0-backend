import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import Dict, Any, List, Optional
import jinja2
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

class EmailService:
    def __init__(self):
        # SMTP Configuration
        self.smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        
        # Handle SMTP_PORT safely
        smtp_port_str = os.getenv("SMTP_PORT", "587")
        try:
            self.smtp_port = int(smtp_port_str) if smtp_port_str.strip() else 587
        except (ValueError, AttributeError):
            self.smtp_port = 587
            
        self.smtp_username = os.getenv("SMTP_USERNAME")
        self.smtp_password = os.getenv("SMTP_PASSWORD")
        self.sender_email = os.getenv("SENDER_EMAIL", self.smtp_username)
        self.sender_name = os.getenv("SENDER_NAME", "Medical AI Assistant")
        
        # Template environment
        self.template_env = jinja2.Environment(
            loader=jinja2.FileSystemLoader("email/templates"),
            autoescape=jinja2.select_autoescape(['html', 'xml'])
        )
        
    def send_email(self, 
                   to_email: str, 
                   subject: str, 
                   body: str, 
                   html_body: Optional[str] = None,
                   attachments: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Send email with optional HTML body and attachments
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            body: Plain text body
            html_body: Optional HTML body
            attachments: List of file paths to attach
            
        Returns:
            Success/failure result
        """
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = f"{self.sender_name} <{self.sender_email}>"
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add plain text part
            text_part = MIMEText(body, 'plain')
            msg.attach(text_part)
            
            # Add HTML part if provided
            if html_body:
                html_part = MIMEText(html_body, 'html')
                msg.attach(html_part)
            
            # Add attachments if provided
            if attachments:
                for file_path in attachments:
                    if os.path.exists(file_path):
                        with open(file_path, "rb") as attachment:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(attachment.read())
                            
                        encoders.encode_base64(part)
                        part.add_header(
                            'Content-Disposition',
                            f'attachment; filename= {os.path.basename(file_path)}'
                        )
                        msg.attach(part)
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)
            
            return {
                "success": True,
                "message": "Email sent successfully",
                "recipient": to_email,
                "subject": subject
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "recipient": to_email,
                "subject": subject
            }
    
    def send_welcome_email(self, user_email: str, user_name: str) -> Dict[str, Any]:
        """Send welcome email to new users"""
        subject = "Welcome to Medical AI Assistant"
        
        # Plain text version
        body = f"""
Dear {user_name},

Welcome to Medical AI Assistant! We're excited to have you join our healthcare community.

Your account has been successfully created. You can now:
- Chat with our AI medical assistant
- Upload medical images for analysis
- Get doctor recommendations
- Generate medical consultation reports
- Book appointments with healthcare providers

Important Reminders:
- Our AI assistant provides general health information only
- Always consult qualified healthcare professionals for medical advice
- In case of emergency, contact emergency services immediately

Get started by logging into your account and asking your first medical question!

Best regards,
Medical AI Assistant Team

---
This is an automated message. Please do not reply to this email.
        """
        
        # HTML version
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: #2E86AB; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; background-color: #f9f9f9; }}
        .features {{ background-color: white; padding: 15px; margin: 15px 0; border-radius: 5px; }}
        .disclaimer {{ background-color: #fff3cd; padding: 15px; border-left: 4px solid #ffc107; margin: 15px 0; }}
        .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #666; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Welcome to Medical AI Assistant</h1>
        </div>
        
        <div class="content">
            <h2>Dear {user_name},</h2>
            <p>Welcome to Medical AI Assistant! We're excited to have you join our healthcare community.</p>
            
            <div class="features">
                <h3>Your account features:</h3>
                <ul>
                    <li>Chat with our AI medical assistant</li>
                    <li>Upload medical images for analysis</li>
                    <li>Get doctor recommendations</li>
                    <li>Generate medical consultation reports</li>
                    <li>Book appointments with healthcare providers</li>
                </ul>
            </div>
            
            <div class="disclaimer">
                <h3>Important Reminders:</h3>
                <ul>
                    <li>Our AI assistant provides general health information only</li>
                    <li>Always consult qualified healthcare professionals for medical advice</li>
                    <li>In case of emergency, contact emergency services immediately</li>
                </ul>
            </div>
            
            <p>Get started by logging into your account and asking your first medical question!</p>
        </div>
        
        <div class="footer">
            <p>Best regards,<br>Medical AI Assistant Team</p>
            <p><small>This is an automated message. Please do not reply to this email.</small></p>
        </div>
    </div>
</body>
</html>
        """
        
        return self.send_email(user_email, subject, body, html_body)
    
    def send_appointment_confirmation(self, user_email: str, user_name: str, doctor_name: str, appointment_time: datetime, reason: str) -> Dict[str, Any]:
        """Send appointment confirmation email"""
        subject = f"Appointment Confirmation - Dr. {doctor_name}"
        
        body = f"""
Dear {user_name},

Your appointment request has been confirmed!

Appointment Details:
- Doctor: Dr. {doctor_name}
- Date & Time: {appointment_time.strftime('%B %d, %Y at %I:%M %p')}
- Reason: {reason}

Please arrive 15 minutes early for your appointment.

Best regards,
Medical AI Assistant Team
        """
        
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background-color: #28a745; color: white; padding: 20px; text-align: center; }}
        .content {{ padding: 20px; background-color: #f9f9f9; }}
        .appointment-details {{ background-color: white; padding: 20px; border-radius: 5px; margin: 15px 0; }}
        .footer {{ text-align: center; padding: 20px; font-size: 12px; color: #666; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>✓ Appointment Confirmed</h1>
        </div>
        
        <div class="content">
            <h2>Dear {user_name},</h2>
            <p>Your appointment request has been confirmed!</p>
            
            <div class="appointment-details">
                <h3>Appointment Details:</h3>
                <p><strong>Doctor:</strong> Dr. {doctor_name}</p>
                <p><strong>Date & Time:</strong> {appointment_time.strftime('%B %d, %Y at %I:%M %p')}</p>
                <p><strong>Reason:</strong> {reason}</p>
            </div>
            
            <p><strong>Please arrive 15 minutes early for your appointment.</strong></p>
        </div>
        
        <div class="footer">
            <p>Best regards,<br>Medical AI Assistant Team</p>
        </div>
    </div>
</body>
</html>
        """
        
        return self.send_email(user_email, subject, body, html_body)
    
    def validate_email_config(self) -> Dict[str, Any]:
        """Validate email configuration"""
        missing_configs = []
        
        if not self.smtp_username:
            missing_configs.append("SMTP_USERNAME")
        if not self.smtp_password:
            missing_configs.append("SMTP_PASSWORD")
        if not self.sender_email:
            missing_configs.append("SENDER_EMAIL")
        
        if missing_configs:
            return {
                "valid": False,
                "missing_configs": missing_configs,
                "message": f"Missing email configuration: {', '.join(missing_configs)}"
            }
        
        return {
            "valid": True,
            "smtp_server": self.smtp_server,
            "smtp_port": self.smtp_port,
            "sender_email": self.sender_email
        }
