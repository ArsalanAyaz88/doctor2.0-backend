import os
import base64
from typing import Dict, List, Optional, Any
from groq import Groq
from PIL import Image
import io
from dotenv import load_dotenv

load_dotenv()

class MedicalVisionAnalyzer:
    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY")
        if not self.api_key:
            print("WARNING: GROQ_API_KEY environment variable is not set. Vision analysis will not work.")
            self.available = False
            return
            
        try:
            self.groq_client = Groq(api_key=self.api_key)
            self.model_name = os.getenv("LLAMA_VISION_MODEL_NAME", "llama-3.3-70b-versatile")
            self.available = True
        except Exception as e:
            print(f"ERROR: Failed to initialize Groq client: {str(e)}")
            self.available = False
        
    def analyze_medical_image(self, image_data: str, description: str = "") -> Dict[str, Any]:
        """
        Analyze medical image using Groq Vision Model
        
        Args:
            image_data: Base64 encoded image
            description: Optional description from user
            
        Returns:
            Analysis results with medical insights
        """
        print(f"[DEBUG] Starting image analysis with model: {getattr(self, 'model_name', 'not set')}")
        print(f"[DEBUG] API Key: {'set' if hasattr(self, 'api_key') and self.api_key else 'not set'}")
        
        if not hasattr(self, 'available') or not self.available:
            error_msg = "Vision analysis is not available. Please check your GROQ_API_KEY environment variable."
            print(f"[ERROR] {error_msg}")
            return {
                "success": False,
                "error": error_msg,
                "analysis": "Vision analysis service is not configured.",
                "medical_insights": [],
                "recommendations": ["Please ensure the vision analysis service is properly configured."],
                "confidence_score": 0.0,
                "disclaimers": ["This feature is currently unavailable. Please try again later or contact support."]
            }
            
        try:
            print("[DEBUG] Initializing API request to Groq...")
            # Prepare the medical analysis prompt
            system_prompt = """You are a medical AI assistant specialized in analyzing medical images. 
            Provide detailed analysis while being clear about limitations:
            
            1. Describe what you observe in the image
            2. Identify potential medical conditions or abnormalities
            3. Provide general health insights
            4. Suggest when to seek professional medical attention
            5. Always include appropriate medical disclaimers
            
            IMPORTANT: Always state that this is not a medical diagnosis and professional consultation is required."""
            
            user_prompt = f"""Please analyze this medical image. 
            User description: {description if description else 'No additional description provided'}
            
            Provide a comprehensive analysis including:
            - Visual observations
            - Potential medical insights
            - Recommendations for next steps
            - Appropriate disclaimers"""
            
            # Ensure the image data is properly formatted for Groq
            try:
                # Remove any existing data URL prefix if present
                if ',' in image_data:
                    image_data = image_data.split(',', 1)[1]
                    
                # Add proper data URL prefix
                image_url = f"data:image/jpeg;base64,{image_data}"
                print(f"[DEBUG] Created image URL with length: {len(image_url)}")
                
            except Exception as e:
                print(f"[ERROR] Error processing image data: {str(e)}")
                raise ValueError(f"Invalid image data format: {str(e)}")
            
            # Print debug info about the request
            print(f"[DEBUG] Sending request to Groq API with model: {self.model_name}")
            print(f"[DEBUG] Image data length: {len(image_data)} characters")
            print(f"[DEBUG] User description: {description}")
            
            try:
                response = self.groq_client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {
                            "role": "system",
                            "content": system_prompt
                        },
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": user_prompt
                                },
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": image_url
                                    }
                                }
                            ]
                        }
                    ],
                    temperature=0.3,
                    max_tokens=1000
                )
                
                print(f"[DEBUG] Received response from Groq API")
                analysis_text = response.choices[0].message.content
                print(f"[DEBUG] Analysis text length: {len(analysis_text) if analysis_text else 0} characters")
                
            except Exception as api_error:
                print(f"[ERROR] Groq API request failed: {str(api_error)}")
                raise api_error
            
            # Parse and structure the response
            analysis_result = self._structure_analysis(analysis_text)
            
            return {
                "success": True,
                "analysis": analysis_result["analysis"],
                "medical_insights": analysis_result["insights"],
                "recommendations": analysis_result["recommendations"],
                "confidence_score": analysis_result["confidence"],
                "disclaimers": analysis_result["disclaimers"]
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "analysis": "Unable to analyze image at this time.",
                "medical_insights": [],
                "recommendations": ["Please consult with a healthcare professional for proper medical evaluation."],
                "confidence_score": 0.0,
                "disclaimers": ["This AI analysis is not available. Please seek professional medical advice."]
            }
    
    def _structure_analysis(self, analysis_text: str) -> Dict[str, Any]:
        """Structure the raw analysis text into organized components"""
        
        # Basic parsing - in production, you might want more sophisticated NLP
        lines = analysis_text.split('\n')
        
        analysis = analysis_text
        insights = []
        recommendations = []
        disclaimers = []
        confidence = 0.7  # Default confidence
        
        # Extract key insights and recommendations
        for line in lines:
            line = line.strip()
            if any(keyword in line.lower() for keyword in ['recommend', 'suggest', 'should', 'consider']):
                recommendations.append(line)
            elif any(keyword in line.lower() for keyword in ['observe', 'notice', 'appears', 'shows']):
                insights.append(line)
            elif any(keyword in line.lower() for keyword in ['disclaimer', 'not a diagnosis', 'consult', 'professional']):
                disclaimers.append(line)
        
        # Add default disclaimers if none found
        if not disclaimers:
            disclaimers = [
                "This analysis is for informational purposes only and is not a medical diagnosis.",
                "Always consult with qualified healthcare professionals for proper medical evaluation.",
                "In case of emergency, seek immediate medical attention."
            ]
        
        return {
            "analysis": analysis,
            "insights": insights[:5],  # Limit to top 5 insights
            "recommendations": recommendations[:5],  # Limit to top 5 recommendations
            "confidence": confidence,
            "disclaimers": disclaimers
        }
    
    def validate_medical_image(self, image_data: str) -> Dict[str, Any]:
        """Validate if the uploaded image is suitable for medical analysis"""
        try:
            # Decode base64 image
            image_bytes = base64.b64decode(image_data)
            image = Image.open(io.BytesIO(image_bytes))
            
            # Basic validation
            width, height = image.size
            file_size = len(image_bytes)
            
            # Check image dimensions and size
            if width < 100 or height < 100:
                return {"valid": False, "error": "Image resolution too low for analysis"}
            
            if file_size > 10 * 1024 * 1024:  # 10MB limit
                return {"valid": False, "error": "Image file size too large"}
            
            # Check format
            if image.format not in ['JPEG', 'PNG', 'TIFF']:
                return {"valid": False, "error": "Unsupported image format"}
            
            return {
                "valid": True,
                "width": width,
                "height": height,
                "format": image.format,
                "size_mb": file_size / (1024 * 1024)
            }
            
        except Exception as e:
            return {"valid": False, "error": f"Invalid image data: {str(e)}"}
    
    def get_medical_specialization_suggestions(self, analysis_result: Dict[str, Any]) -> List[str]:
        """Suggest relevant medical specializations based on analysis"""
        
        analysis_text = analysis_result.get("analysis", "").lower()
        insights = " ".join(analysis_result.get("medical_insights", [])).lower()
        combined_text = f"{analysis_text} {insights}"
        
        specialization_keywords = {
            "dermatology": ["skin", "rash", "mole", "lesion", "dermatitis", "acne", "pigmentation"],
            "orthopedics": ["bone", "fracture", "joint", "muscle", "spine", "x-ray", "mri"],
            "cardiology": ["heart", "cardiac", "chest", "ecg", "ekg", "cardiovascular"],
            "radiology": ["scan", "imaging", "ct", "mri", "ultrasound", "x-ray"],
            "ophthalmology": ["eye", "vision", "retina", "cornea", "pupil", "iris"],
            "general_medicine": ["general", "primary", "routine", "checkup", "symptoms"]
        }
        
        suggested_specializations = []
        
        for specialization, keywords in specialization_keywords.items():
            if any(keyword in combined_text for keyword in keywords):
                suggested_specializations.append(specialization.replace("_", " ").title())
        
        # Default to General Medicine if no specific specialization found
        if not suggested_specializations:
            suggested_specializations.append("General Medicine")
            
        return suggested_specializations[:3]  # Return top 3 suggestions