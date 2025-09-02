import os
import base64
import tempfile
from typing import Dict, Any, Optional
from gtts import gTTS
import io
from pydub import AudioSegment
from dotenv import load_dotenv

load_dotenv()

class TextToSpeechService:
    def __init__(self):
        self.default_language = 'en'
        self.default_tld = 'com'  # Top-level domain for gTTS
        
    def generate_speech(self, text: str, language: str = 'en', slow: bool = False) -> Dict[str, Any]:
        """
        Generate speech from text using gTTS
        
        Args:
            text: Text to convert to speech
            language: Language code (e.g., 'en', 'es', 'fr')
            slow: Whether to speak slowly
            
        Returns:
            Base64 encoded audio data and metadata
        """
        try:
            if not text or not text.strip():
                return {
                    "success": False,
                    "error": "Empty text provided",
                    "audio_data": "",
                    "duration": 0
                }
            
            # Create gTTS object
            tts = gTTS(
                text=text,
                lang=language,
                slow=slow,
                tld=self.default_tld
            )
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
                tts.save(temp_file.name)
                temp_file_path = temp_file.name
            
            try:
                # Read the generated audio file
                with open(temp_file_path, "rb") as audio_file:
                    audio_data = audio_file.read()
                
                # Get audio duration using pydub
                audio_segment = AudioSegment.from_mp3(temp_file_path)
                duration_seconds = len(audio_segment) / 1000.0
                
                # Encode to base64
                audio_base64 = base64.b64encode(audio_data).decode('utf-8')
                
                return {
                    "success": True,
                    "audio_data": audio_base64,
                    "format": "mp3",
                    "duration": duration_seconds,
                    "language": language,
                    "text_length": len(text),
                    "file_size": len(audio_data)
                }
                
            finally:
                # Clean up temporary file
                os.unlink(temp_file_path)
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "audio_data": "",
                "duration": 0
            }
    
    def generate_medical_response_audio(self, response_text: str, language: str = 'en') -> Dict[str, Any]:
        """
        Generate speech specifically for medical responses with appropriate pacing
        
        Args:
            response_text: Medical response text
            language: Language code
            
        Returns:
            Audio data optimized for medical content
        """
        try:
            # Clean and prepare medical text for TTS
            cleaned_text = self._prepare_medical_text(response_text)
            
            # Generate speech with slower pace for medical content
            result = self.generate_speech(
                text=cleaned_text,
                language=language,
                slow=True  # Medical content should be spoken slowly for clarity
            )
            
            if result["success"]:
                # Post-process audio for medical content
                processed_result = self._post_process_medical_audio(result["audio_data"])
                if processed_result["success"]:
                    result["audio_data"] = processed_result["audio_data"]
                    result["post_processed"] = True
            
            return result
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "audio_data": "",
                "duration": 0
            }
    
    def _prepare_medical_text(self, text: str) -> str:
        """
        Prepare medical text for better TTS pronunciation
        
        Args:
            text: Raw medical response text
            
        Returns:
            Cleaned and prepared text
        """
        # Replace common medical abbreviations with full words
        medical_replacements = {
            "Dr.": "Doctor",
            "mg": "milligrams",
            "ml": "milliliters",
            "kg": "kilograms",
            "lb": "pounds",
            "°F": "degrees Fahrenheit",
            "°C": "degrees Celsius",
            "BP": "blood pressure",
            "HR": "heart rate",
            "BPM": "beats per minute",
            "IV": "intravenous",
            "ER": "emergency room",
            "ICU": "intensive care unit",
            "MRI": "M R I scan",
            "CT": "C T scan",
            "ECG": "E C G",
            "EKG": "E K G",
            "COVID-19": "COVID nineteen",
            "HIV": "H I V",
            "AIDS": "AIDS",
            "DNA": "D N A",
            "RNA": "R N A"
        }
        
        cleaned_text = text
        for abbrev, full_form in medical_replacements.items():
            cleaned_text = cleaned_text.replace(abbrev, full_form)
        
        # Add pauses after important medical terms
        medical_terms = [
            "diagnosis", "treatment", "medication", "symptoms", "emergency",
            "consult", "doctor", "hospital", "immediately", "urgent"
        ]
        
        for term in medical_terms:
            cleaned_text = cleaned_text.replace(term, f"{term},")
        
        # Clean up extra commas and spaces
        cleaned_text = cleaned_text.replace(",,", ",").replace(" ,", ",")
        
        return cleaned_text
    
    def _post_process_medical_audio(self, audio_data: str) -> Dict[str, Any]:
        """
        Post-process audio for better medical content delivery
        
        Args:
            audio_data: Base64 encoded audio data
            
        Returns:
            Post-processed audio data
        """
        try:
            # Decode audio
            audio_bytes = base64.b64decode(audio_data)
            
            # Load with pydub
            audio_segment = AudioSegment.from_mp3(io.BytesIO(audio_bytes))
            
            # Normalize volume
            normalized_audio = audio_segment.normalize()
            
            # Add slight fade in/out for smoother playback
            fade_duration = min(500, len(normalized_audio) // 10)  # 500ms or 10% of duration
            processed_audio = normalized_audio.fade_in(fade_duration).fade_out(fade_duration)
            
            # Export processed audio
            output_buffer = io.BytesIO()
            processed_audio.export(output_buffer, format="mp3", bitrate="128k")
            output_buffer.seek(0)
            
            # Encode back to base64
            processed_base64 = base64.b64encode(output_buffer.read()).decode('utf-8')
            
            return {
                "success": True,
                "audio_data": processed_base64,
                "processing_applied": ["normalize", "fade_in_out"]
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "audio_data": audio_data  # Return original if processing fails
            }
    
    def get_supported_languages(self) -> Dict[str, str]:
        """
        Get list of supported languages for TTS
        
        Returns:
            Dictionary of language codes and names
        """
        return {
            'en': 'English',
            'es': 'Spanish',
            'fr': 'French',
            'de': 'German',
            'it': 'Italian',
            'pt': 'Portuguese',
            'ru': 'Russian',
            'ja': 'Japanese',
            'ko': 'Korean',
            'zh': 'Chinese',
            'ar': 'Arabic',
            'hi': 'Hindi',
            'ur': 'Urdu'
        }
    
    def validate_text_input(self, text: str) -> Dict[str, Any]:
        """
        Validate text input for TTS
        
        Args:
            text: Input text to validate
            
        Returns:
            Validation result
        """
        if not text:
            return {"valid": False, "error": "Empty text provided"}
        
        if not text.strip():
            return {"valid": False, "error": "Text contains only whitespace"}
        
        # Check text length (gTTS has limits)
        if len(text) > 5000:
            return {"valid": False, "error": "Text too long (max 5000 characters)"}
        
        if len(text) < 1:
            return {"valid": False, "error": "Text too short"}
        
        # Check for valid characters (basic validation)
        if not any(c.isalnum() for c in text):
            return {"valid": False, "error": "Text must contain alphanumeric characters"}
        
        return {
            "valid": True,
            "character_count": len(text),
            "word_count": len(text.split()),
            "estimated_duration": len(text) / 150  # Rough estimate: 150 chars per minute
        }
    
    def generate_emergency_audio(self, emergency_text: str) -> Dict[str, Any]:
        """
        Generate audio for emergency medical situations with urgent tone
        
        Args:
            emergency_text: Emergency message text
            
        Returns:
            Audio data for emergency message
        """
        # Prepare emergency message with emphasis
        urgent_text = f"URGENT MEDICAL ALERT. {emergency_text}. Please seek immediate medical attention."
        
        # Generate with normal speed for urgency (not slow)
        result = self.generate_speech(
            text=urgent_text,
            language='en',
            slow=False
        )
        
        if result["success"]:
            # Mark as emergency audio
            result["audio_type"] = "emergency"
            result["urgent"] = True
        
        return result
    
    def generate_medical_response(self, text: str) -> str:
        """
        Generate medical response audio and return base64 encoded data
        
        Args:
            text: Medical response text
            
        Returns:
            Base64 encoded audio data
        """
        result = self.generate_medical_response_audio(text)
        if result["success"]:
            return result["audio_data"]
        else:
            # Return empty string if generation fails
            return ""