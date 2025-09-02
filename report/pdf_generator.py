import os
import base64
from io import BytesIO
from datetime import datetime
from typing import Dict, Any, Optional, List
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PILImage
import qrcode
import uuid

# Register fonts (you'll need to have these font files in your project)
try:
    pdfmetrics.registerFont(TTFont('Roboto', 'report/fonts/Roboto-Regular.ttf'))
    pdfmetrics.registerFont(TTFont('Roboto-Bold', 'report/fonts/Roboto-Bold.ttf'))
    pdfmetrics.registerFont(TTFont('Roboto-Italic', 'report/fonts/Roboto-Italic.ttf'))
    FONT_NAME = 'Roboto'
except:
    FONT_NAME = 'Helvetica'

class PDFReportGenerator:
    def __init__(self, output_dir: str = "reports"):
        """
        Initialize the PDF report generator
        
        Args:
            output_dir: Directory to save generated PDF reports
        """
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Define styles
        self.styles = getSampleStyleSheet()
        self._define_custom_styles()
    
    def _define_custom_styles(self):
        """Define custom styles for the PDF report"""
        # Custom Title style (use different name to avoid conflict)
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            fontName=f'{FONT_NAME}-Bold',
            fontSize=18,
            leading=22,
            alignment=TA_CENTER,
            spaceAfter=20,
            textColor=colors.HexColor('#2E86AB')
        ))
        
        # Subtitle style
        self.styles.add(ParagraphStyle(
            name='Subtitle',
            fontName=f'{FONT_NAME}-Bold',
            fontSize=14,
            leading=18,
            spaceAfter=12,
            textColor=colors.HexColor('#2E86AB')
        ))
        
        # Normal text style
        self.styles.add(ParagraphStyle(
            name='NormalText',
            fontName=FONT_NAME,
            fontSize=10,
            leading=14,
            spaceAfter=6,
            textColor=colors.black
        ))
        
        # Small text style
        self.styles.add(ParagraphStyle(
            name='SmallText',
            fontName=FONT_NAME,
            fontSize=8,
            leading=10,
            spaceAfter=4,
            textColor=colors.grey
        ))
        
        # Disclaimer style
        self.styles.add(ParagraphStyle(
            name='Disclaimer',
            fontName=f'{FONT_NAME}-Italic',
            fontSize=8,
            leading=10,
            spaceAfter=6,
            textColor=colors.red
        ))
    
    def generate_medical_report(self, user_data: Dict[str, Any], conversation_data: Dict[str, Any], 
                              analysis_results: Dict[str, Any], images: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        Generate a comprehensive medical consultation report
        
        Args:
            user_data: User information (name, email, etc.)
            conversation_data: Chat history and messages
            analysis_results: AI analysis results
            images: List of image analysis results
            
        Returns:
            Dictionary with report path and metadata
        """
        try:
            # Create a unique report ID
            report_id = f"MED-{str(uuid.uuid4())[:8].upper()}"
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"medical_report_{user_data.get('user_id', '')}_{timestamp}.pdf"
            filepath = os.path.join(self.output_dir, filename)
            
            # Create PDF document
            doc = SimpleDocTemplate(
                filepath,
                pagesize=letter,
                rightMargin=36,
                leftMargin=36,
                topMargin=36,
                bottomMargin=36
            )
            
            # Build the document content
            elements = []
            
            # Add cover page
            self._add_cover_page(elements, user_data, report_id)
            
            # Add table of contents
            self._add_table_of_contents(elements)
            
            # Add user information
            self._add_user_information(elements, user_data, report_id)
            
            # Add conversation summary
            self._add_conversation_summary(elements, conversation_data)
            
            # Add image analyses if available
            if images and len(images) > 0:
                self._add_image_analyses(elements, images)
            
            # Add AI analysis and recommendations
            self._add_analysis_and_recommendations(elements, analysis_results)
            
            # Add doctor recommendations
            self._add_doctor_recommendations(elements, analysis_results.get('doctor_suggestions', []))
            
            # Add disclaimers
            self._add_disclaimers(elements)
            
            # Build the PDF
            doc.build(elements)
            
            # Generate QR code for the report
            qr_path = self._generate_qr_code(filepath, report_id)
            
            return {
                "success": True,
                "report_id": report_id,
                "filepath": filepath,
                "filename": filename,
                "qr_code_path": qr_path,
                "generated_at": datetime.now().isoformat(),
                "pages": len([e for e in elements if isinstance(e, PageBreak)]) + 1
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "report_id": report_id if 'report_id' in locals() else None
            }
    
    def _add_cover_page(self, elements: list, user_data: Dict[str, Any], report_id: str):
        """Add cover page to the report"""
        # Logo (replace with your logo path)
        logo_path = "report/assets/logo.png"
        
        # Add logo if exists
        if os.path.exists(logo_path):
            try:
                logo = Image(logo_path, width=2*inch, height=2*inch)
                logo.hAlign = 'CENTER'
                elements.append(Spacer(1, 2*inch))
                elements.append(logo)
                elements.append(Spacer(1, 0.5*inch))
            except:
                pass  # Skip logo if there's an error
        
        # Title
        elements.append(Paragraph("MEDICAL CONSULTATION REPORT", self.styles['CustomTitle']))
        elements.append(Spacer(1, 0.5*inch))
        
        # Report ID and date
        elements.append(Paragraph(f"Report ID: {report_id}", self.styles['NormalText']))
        elements.append(Paragraph(f"Generated on: {datetime.now().strftime('%B %d, %Y')}", self.styles['NormalText']))
        elements.append(Spacer(1, 1.5*inch))
        
        # Patient information
        elements.append(Paragraph("PATIENT INFORMATION", self.styles['Subtitle']))
        elements.append(Spacer(1, 0.2*inch))
        
        patient_info = [
            ["Name:", user_data.get('full_name', 'N/A')],
            ["Date of Birth:", user_data.get('date_of_birth', 'N/A')],
            ["Gender:", user_data.get('gender', 'N/A')],
            ["Email:", user_data.get('email', 'N/A')]
        ]
        
        # Create table for patient info
        table = Table(patient_info, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), f'{FONT_NAME}'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('FONTNAME', (0, 0), (0, -1), f'{FONT_NAME}-Bold'),
        ]))
        
        elements.append(table)
        elements.append(PageBreak())
    
    def _add_table_of_contents(self, elements: list):
        """Add table of contents to the report"""
        elements.append(Paragraph("TABLE OF CONTENTS", self.styles['Subtitle']))
        elements.append(Spacer(1, 0.3*inch))
        
        toc = [
            ["1.", "Patient Information", "3"],
            ["2.", "Conversation Summary", "4"],
            ["3.", "Medical Image Analysis", "5"],
            ["4.", "AI Analysis & Recommendations", "6"],
            ["5.", "Recommended Doctor Specialties", "7"],
            ["6.", "Important Disclaimers", "8"]
        ]
        
        # Create TOC table
        table = Table(toc, colWidths=[0.5*inch, 4.5*inch, 1*inch])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), FONT_NAME),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LINEBELOW', (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ('LINEABOVE', (0, 0), (-1, 0), 0.5, colors.lightgrey),
            ('FONTNAME', (1, 0), (1, -1), f'{FONT_NAME}-Bold'),
            ('ALIGN', (2, 0), (2, -1), 'RIGHT'),
        ]))
        
        elements.append(table)
        elements.append(PageBreak())
    
    def _add_user_information(self, elements: list, user_data: Dict[str, Any], report_id: str):
        """Add detailed user information section"""
        elements.append(Paragraph("1. PATIENT INFORMATION", self.styles['Subtitle']))
        elements.append(Spacer(1, 0.2*inch))
        
        # Basic info
        info_data = [
            ["Full Name:", user_data.get('full_name', 'N/A')],
            ["Date of Birth:", user_data.get('date_of_birth', 'N/A')],
            ["Gender:", user_data.get('gender', 'N/A')],
            ["Email:", user_data.get('email', 'N/A')],
            ["Phone:", user_data.get('phone', 'N/A')],
            ["Address:", user_data.get('address', 'N/A')],
            ["Report ID:", report_id],
            ["Report Date:", datetime.now().strftime('%B %d, %Y %I:%M %p')]
        ]
        
        # Medical history if available
        if 'medical_history' in user_data:
            info_data.append(["Medical History:", user_data['medical_history']])
        
        # Allergies if available
        if 'allergies' in user_data:
            info_data.append(["Known Allergies:", user_data['allergies']])
        
        # Create info table
        table = Table(info_data, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), FONT_NAME),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('FONTNAME', (0, 0), (0, -1), f'{FONT_NAME}-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.lightgrey),
        ]))
        
        elements.append(table)
        elements.append(PageBreak())
    
    def _add_conversation_summary(self, elements: list, conversation_data: Dict[str, Any]):
        """Add conversation history to the report"""
        elements.append(Paragraph("2. CONVERSATION SUMMARY", self.styles['Subtitle']))
        elements.append(Spacer(1, 0.2*inch))
        
        # Add conversation summary if available
        if 'summary' in conversation_data and conversation_data['summary']:
            elements.append(Paragraph("<b>Summary of Consultation:</b>", self.styles['NormalText']))
            elements.append(Paragraph(conversation_data['summary'], self.styles['NormalText']))
            elements.append(Spacer(1, 0.2*inch))
        
        # Add conversation history
        elements.append(Paragraph("<b>Full Conversation:</b>", self.styles['NormalText']))
        elements.append(Spacer(1, 0.1*inch))
        
        # Add each message in the conversation
        for i, msg in enumerate(conversation_data.get('messages', [])):
            role = "User" if msg.get('role') == 'user' else "AI Assistant"
            timestamp = msg.get('timestamp', '')
            content = msg.get('content', '')
            
            # Add message header
            elements.append(Paragraph(
                f"<b>{role}</b> - {timestamp}", 
                self.styles['SmallText']
            ))
            
            # Add message content
            elements.append(Paragraph(content, self.styles['NormalText']))
            elements.append(Spacer(1, 0.1*inch))
        
        elements.append(PageBreak())
    
    def _add_image_analyses(self, elements: list, images: List[Dict]):
        """Add image analyses to the report"""
        elements.append(Paragraph("3. MEDICAL IMAGE ANALYSIS", self.styles['Subtitle']))
        elements.append(Spacer(1, 0.2*inch))
        
        for i, img_data in enumerate(images, 1):
            # Add image title
            elements.append(Paragraph(f"<b>Image {i}:</b> {img_data.get('description', 'Medical Image')}", 
                                   self.styles['NormalText']))
            
            # Add image if available
            if 'image_path' in img_data and os.path.exists(img_data['image_path']):
                try:
                    # Resize image to fit page width (6 inches wide)
                    img = Image(img_data['image_path'], width=6*inch, 
                              height=(6*inch) * (9/16))  # 16:9 aspect ratio
                    img.hAlign = 'CENTER'
                    elements.append(img)
                    elements.append(Spacer(1, 0.1*inch))
                except:
                    pass
            
            # Add analysis results
            if 'analysis' in img_data and img_data['analysis']:
                elements.append(Paragraph("<b>Analysis:</b>", self.styles['NormalText']))
                elements.append(Paragraph(img_data['analysis'], self.styles['NormalText']))
            
            # Add findings if available
            if 'findings' in img_data and img_data['findings']:
                elements.append(Paragraph("<b>Key Findings:</b>", self.styles['NormalText']))
                for finding in img_data['findings']:
                    elements.append(Paragraph(f"• {finding}", self.styles['NormalText']))
            
            elements.append(Spacer(1, 0.2*inch))
        
        elements.append(PageBreak())
    
    def _add_analysis_and_recommendations(self, elements: list, analysis_results: Dict[str, Any]):
        """Add AI analysis and recommendations to the report"""
        elements.append(Paragraph("4. AI ANALYSIS & RECOMMENDATIONS", self.styles['Subtitle']))
        elements.append(Spacer(1, 0.2*inch))
        
        # Add condition analysis if available
        if 'condition_analysis' in analysis_results and analysis_results['condition_analysis']:
            elements.append(Paragraph("<b>Condition Analysis:</b>", self.styles['NormalText']))
            elements.append(Paragraph(analysis_results['condition_analysis'], self.styles['NormalText']))
            elements.append(Spacer(1, 0.2*inch))
        
        # Add severity assessment if available
        if 'severity' in analysis_results and analysis_results['severity']:
            elements.append(Paragraph("<b>Severity Assessment:</b>", self.styles['NormalText']))
            elements.append(Paragraph(analysis_results['severity'], self.styles['NormalText']))
            elements.append(Spacer(1, 0.2*inch))
        
        # Add recommendations if available
        if 'recommendations' in analysis_results and analysis_results['recommendations']:
            elements.append(Paragraph("<b>Recommendations:</b>", self.styles['NormalText']))
            for i, rec in enumerate(analysis_results['recommendations'], 1):
                elements.append(Paragraph(f"{i}. {rec}", self.styles['NormalText']))
            elements.append(Spacer(1, 0.2*inch))
        
        # Add self-care tips if available
        if 'self_care_tips' in analysis_results and analysis_results['self_care_tips']:
            elements.append(Paragraph("<b>Self-Care Tips:</b>", self.styles['NormalText']))
            for tip in analysis_results['self_care_tips']:
                elements.append(Paragraph(f"• {tip}", self.styles['NormalText']))
        
        elements.append(PageBreak())
    
    def _add_doctor_recommendations(self, elements: list, doctor_suggestions: List[Dict]):
        """Add doctor recommendations to the report"""
        elements.append(Paragraph("5. RECOMMENDED DOCTOR SPECIALTIES", self.styles['Subtitle']))
        elements.append(Spacer(1, 0.2*inch))
        
        if not doctor_suggestions:
            elements.append(Paragraph("No specific doctor specialties were recommended based on this consultation.", 
                                   self.styles['NormalText']))
            return
        
        # Add each doctor specialty recommendation
        for i, doc in enumerate(doctor_suggestions, 1):
            elements.append(Paragraph(f"<b>{i}. {doc.get('specialty', 'Medical Specialist')}</b>", 
                                   self.styles['NormalText']))
            
            if 'reason' in doc:
                elements.append(Paragraph(f"<i>Reason for recommendation:</i> {doc['reason']}", 
                                       self.styles['NormalText']))
            
            if 'when_to_see' in doc:
                elements.append(Paragraph(f"<i>When to see this specialist:</i> {doc['when_to_see']}", 
                                       self.styles['NormalText']))
            
            if 'what_to_expect' in doc:
                elements.append(Paragraph(f"<i>What to expect:</i> {doc['what_to_expect']}", 
                                       self.styles['NormalText']))
            
            elements.append(Spacer(1, 0.2*inch))
        
        elements.append(PageBreak())
    
    def _add_disclaimers(self, elements: list):
        """Add legal and medical disclaimers to the report"""
        elements.append(Paragraph("6. IMPORTANT DISCLAIMERS", self.styles['Subtitle']))
        elements.append(Spacer(1, 0.2*inch))
        
        disclaimers = [
            "This report is generated by an AI system and is for informational purposes only. It is not a substitute for professional medical advice, diagnosis, or treatment.",
            "The information provided in this report is based on the data available at the time of generation and may not be complete or accurate.",
            "Always seek the advice of a qualified healthcare provider with any questions you may have regarding a medical condition.",
            "Never disregard professional medical advice or delay in seeking it because of something you have read in this report.",
            "In case of a medical emergency, immediately call emergency services (911 in the US) or go to the nearest emergency room.",
            "The AI system that generated this report does not provide medical advice, diagnosis, or treatment.",
            "The accuracy of the analysis depends on the quality and completeness of the information provided during the consultation.",
            "This report does not establish a doctor-patient relationship and should not be used as the sole basis for making healthcare decisions.",
            f"Report generated on: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}",
            "© 2025 Medical AI Assistant. All rights reserved."
        ]
        
        for disclaimer in disclaimers:
            elements.append(Paragraph(disclaimer, self.styles['Disclaimer']))
            elements.append(Spacer(1, 0.1*inch))
    
    def _generate_qr_code(self, report_path: str, report_id: str) -> str:
        """
        Generate a QR code for the report
        
        Args:
            report_path: Path to the generated PDF report
            report_id: Unique report ID
            
        Returns:
            Path to the generated QR code image
        """
        try:
            # Create QR code directory if it doesn't exist
            qr_dir = os.path.join(self.output_dir, 'qr_codes')
            os.makedirs(qr_dir, exist_ok=True)
            
            # Generate QR code with report ID and timestamp
            qr_data = f"Medical Report ID: {report_id}\n"
            qr_data += f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
            qr_data += "This is a digital report generated by Medical AI Assistant."
            
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(qr_data)
            qr.make(fit=True)
            
            # Create QR code image
            qr_img = qr.make_image(fill_color="black", back_color="white")
            qr_path = os.path.join(qr_dir, f"qr_{report_id}.png")
            qr_img.save(qr_path)
            
            return qr_path
            
        except Exception as e:
            print(f"Error generating QR code: {e}")
            return ""
