import os
import asyncio
from typing import Dict, List, Optional, Any
from openai import AsyncOpenAI
from dotenv import load_dotenv

from agents import (
    Agent,
    Model,
    ModelProvider,
    OpenAIChatCompletionsModel,
    RunConfig,
    Runner,
    function_tool,
    set_tracing_disabled,
)

load_dotenv()

class MedicalAIAgent:
    def __init__(self):
        # Initialize OpenAI client with Gemini configuration
        self.base_url = os.getenv("GEMINI_BASE_URL")
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model_name = os.getenv("GEMINI_MODEL_NAME", "gemini-2.5-flash")
        
        if not self.base_url or not self.api_key:
            raise ValueError("GEMINI_BASE_URL and GEMINI_API_KEY must be set")
        
        self.client = AsyncOpenAI(base_url=self.base_url, api_key=self.api_key)
        set_tracing_disabled(disabled=True)
        
        # Create custom model provider
        self.model_provider = self._create_model_provider()
        
        # Initialize medical agent
        self.agent = self._create_medical_agent()
    
    def _create_model_provider(self):
        """Create custom model provider for medical AI"""
        class MedicalModelProvider(ModelProvider):
            def __init__(self, client, model_name):
                self.client = client
                self.model_name = model_name
                
            def get_model(self, model_name: str | None) -> Model:
                return OpenAIChatCompletionsModel(
                    model=model_name or self.model_name, 
                    openai_client=self.client
                )
        
        return MedicalModelProvider(self.client, self.model_name)
    
    def _create_medical_agent(self):
        """Create specialized medical AI agent"""
        
        medical_instructions = """You are a specialized Medical AI Assistant with the following capabilities and limitations:

CAPABILITIES:
- Analyze medical symptoms and provide general health information
- Offer first aid guidance and emergency response advice
- Provide medication information (non-prescriptive)
- Suggest when to seek professional medical attention
- Analyze medical images when provided
- Recommend appropriate medical specializations

CRITICAL LIMITATIONS:
- You CANNOT provide medical diagnoses
- You CANNOT prescribe medications
- You CANNOT replace professional medical consultation
- You MUST include appropriate medical disclaimers
- You MUST recommend professional consultation for serious conditions

RESPONSE GUIDELINES:
1. Always be empathetic and supportive
2. Provide clear, actionable information
3. Use simple, understandable language
4. Include relevant medical disclaimers
5. Suggest appropriate next steps
6. In emergencies, direct to immediate medical care

EMERGENCY DETECTION:
If you detect potential emergency situations (chest pain, difficulty breathing, severe injuries, etc.), immediately advise seeking emergency medical care.

Remember: Your role is to provide helpful medical information while ensuring users understand the importance of professional medical care."""

        return Agent(
            name="Medical AI Assistant",
            instructions=medical_instructions,
            tools=[
                self._get_emergency_guidance,
                self._get_specialization_info,
                self._get_medication_info,
                self._assess_symptom_urgency
            ]
        )
    
    @function_tool
    def _get_emergency_guidance(self, symptoms: str) -> str:
        """Provide emergency guidance based on symptoms"""
        emergency_keywords = [
            "chest pain", "difficulty breathing", "severe bleeding", "unconscious",
            "heart attack", "stroke", "severe allergic reaction", "poisoning",
            "severe burns", "head injury", "broken bones", "choking"
        ]
        
        symptoms_lower = symptoms.lower()
        is_emergency = any(keyword in symptoms_lower for keyword in emergency_keywords)
        
        if is_emergency:
            return """🚨 EMERGENCY SITUATION DETECTED 🚨
            
IMMEDIATE ACTION REQUIRED:
1. Call emergency services (911/local emergency number) immediately
2. Do not delay seeking professional medical help
3. If possible, have someone stay with the patient
4. Follow dispatcher instructions while waiting for help

This appears to be a medical emergency that requires immediate professional attention. Do not rely on AI advice for emergency situations."""
        
        return "Based on the symptoms described, this does not appear to be an immediate emergency, but professional medical evaluation may still be recommended."
    
    @function_tool
    def _get_specialization_info(self, condition: str) -> str:
        """Get information about relevant medical specializations"""
        specializations = {
            "heart": "Cardiology - Heart and cardiovascular system specialists",
            "skin": "Dermatology - Skin, hair, and nail specialists",
            "bone": "Orthopedics - Bone, joint, and muscle specialists",
            "eye": "Ophthalmology - Eye and vision specialists",
            "mental": "Psychiatry/Psychology - Mental health specialists",
            "stomach": "Gastroenterology - Digestive system specialists",
            "lung": "Pulmonology - Lung and respiratory specialists",
            "kidney": "Nephrology - Kidney specialists",
            "brain": "Neurology - Brain and nervous system specialists"
        }
        
        condition_lower = condition.lower()
        relevant_specs = []
        
        for keyword, spec in specializations.items():
            if keyword in condition_lower:
                relevant_specs.append(spec)
        
        if relevant_specs:
            return "Relevant medical specializations: " + "; ".join(relevant_specs)
        
        return "For general medical concerns, consider consulting with a General Practitioner or Family Medicine physician."
    
    @function_tool
    def _get_medication_info(self, medication: str) -> str:
        """Provide general medication information (non-prescriptive)"""
        return f"""General information about {medication}:

IMPORTANT DISCLAIMERS:
- This is general information only, not medical advice
- Always consult healthcare providers before taking any medication
- Follow prescribed dosages and instructions from your doctor
- Report any side effects to your healthcare provider
- Never share medications with others

For specific medication guidance, please consult with:
- Your prescribing physician
- A licensed pharmacist
- Your healthcare provider"""
    
    @function_tool
    def _assess_symptom_urgency(self, symptoms: str) -> str:
        """Assess the urgency level of reported symptoms"""
        high_urgency = ["severe pain", "difficulty breathing", "chest pain", "bleeding", "fever over 103"]
        medium_urgency = ["persistent pain", "fever", "nausea", "dizziness", "rash"]
        
        symptoms_lower = symptoms.lower()
        
        if any(urgent in symptoms_lower for urgent in high_urgency):
            return "HIGH URGENCY: Seek immediate medical attention or visit emergency room."
        elif any(medium in symptoms_lower for medium in medium_urgency):
            return "MEDIUM URGENCY: Schedule appointment with healthcare provider within 24-48 hours."
        else:
            return "LOW URGENCY: Monitor symptoms and consider routine medical consultation if symptoms persist."
    
    async def process_medical_query(self, message: str, conversation_history: List[Dict[str, str]] = None) -> Dict[str, Any]:
        """Process medical query and return structured response"""
        try:
            # Prepare conversation context
            context_messages = []
            if conversation_history:
                for conv in conversation_history[-5:]:  # Last 5 conversations for context
                    context_messages.append(f"User: {conv.get('message', '')}")
                    context_messages.append(f"Assistant: {conv.get('response', '')}")
            
            # Add current message
            full_message = message
            if context_messages:
                full_message = f"Previous conversation context:\n{chr(10).join(context_messages)}\n\nCurrent question: {message}"
            
            # Run the medical agent
            result = await Runner.run(
                self.agent,
                full_message,
                run_config=RunConfig(model_provider=self.model_provider)
            )
            
            response_text = result.final_output
            
            # Extract suggestions and recommendations
            suggestions = self._extract_suggestions(response_text)
            doctor_recommendations = self._extract_doctor_recommendations(response_text)
            
            return {
                "success": True,
                "response": response_text,
                "suggestions": suggestions,
                "doctor_recommendations": doctor_recommendations,
                "urgency_level": self._determine_urgency(message),
                "medical_disclaimers": self._get_medical_disclaimers()
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "response": "I apologize, but I'm unable to process your medical query at this time. Please consult with a healthcare professional for medical advice.",
                "suggestions": [],
                "doctor_recommendations": [],
                "medical_disclaimers": self._get_medical_disclaimers()
            }
    
    def _extract_suggestions(self, response_text: str) -> List[str]:
        """Extract actionable suggestions from response"""
        suggestions = []
        lines = response_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if any(keyword in line.lower() for keyword in ['suggest', 'recommend', 'consider', 'try']):
                if len(line) > 10 and len(line) < 200:  # Reasonable length
                    suggestions.append(line)
        
        return suggestions[:5]  # Limit to 5 suggestions
    
    def _extract_doctor_recommendations(self, response_text: str) -> List[Dict[str, Any]]:
        """Extract doctor/specialization recommendations"""
        specializations = []
        response_lower = response_text.lower()
        
        spec_mapping = {
            "cardiologist": {"name": "Cardiology", "reason": "Heart and cardiovascular concerns"},
            "dermatologist": {"name": "Dermatology", "reason": "Skin-related conditions"},
            "orthopedist": {"name": "Orthopedics", "reason": "Bone and joint issues"},
            "neurologist": {"name": "Neurology", "reason": "Nervous system concerns"},
            "general practitioner": {"name": "General Medicine", "reason": "General health evaluation"},
            "family medicine": {"name": "General Medicine", "reason": "Comprehensive healthcare"}
        }
        
        for spec_key, spec_info in spec_mapping.items():
            if spec_key in response_lower:
                specializations.append(spec_info)
        
        return specializations[:3]  # Limit to 3 recommendations
    
    def _determine_urgency(self, message: str) -> str:
        """Determine urgency level of the medical query"""
        message_lower = message.lower()
        
        emergency_keywords = ["emergency", "urgent", "severe", "can't breathe", "chest pain", "bleeding"]
        high_keywords = ["pain", "fever", "sick", "hurt", "problem"]
        
        if any(keyword in message_lower for keyword in emergency_keywords):
            return "high"
        elif any(keyword in message_lower for keyword in high_keywords):
            return "medium"
        else:
            return "low"
    
    def _get_medical_disclaimers(self) -> List[str]:
        """Get standard medical disclaimers"""
        return [
            "This AI assistant provides general health information only, not medical advice.",
            "Always consult qualified healthcare professionals for medical diagnosis and treatment.",
            "In case of medical emergency, contact emergency services immediately.",
            "Do not use this information to replace professional medical consultation."
        ]
    
    async def process_text(self, text: str, conversation_id: str = None) -> str:
        """Process text input and return medical response"""
        try:
            result = await self.process_medical_query(text)
            
            if result.get("success", False):
                return result.get("response", "Unable to process your medical query.")
            else:
                return result.get("response", "I apologize, but I'm unable to process your medical query at this time. Please consult with a healthcare professional.")

        except Exception as e:
            return f"I apologize, but I encountered an error processing your medical query: {str(e)}. Please consult with a healthcare professional for medical advice."
