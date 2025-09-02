import os
import base64
import tempfile
from typing import Dict, Any, Optional
import speech_recognition as sr
from openai import AsyncOpenAI
from pydub import AudioSegment
import io
from dotenv import load_dotenv

load_dotenv()

class SpeechToTextService:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        
        # Try to initialize microphone, but handle PyAudio not being available
        try:
            self.microphone = sr.Microphone()
            self.microphone_available = True
        except AttributeError as e:
            print(f"Warning: PyAudio not available - {e}")
            self.microphone = None
            self.microphone_available = False
        
        # OpenAI Whisper configuration
        self.openai_client = AsyncOpenAI(api_key=os.getenv("GROQ_API_KEY"))
        self.whisper_model = os.getenv("OPENAI_WHISPER_MODEL_NAME", "whisper-large-v3-turbo")
        
    async def transcribe_audio_whisper(self, audio_data: str, audio_format: str = "wav") -> Dict[str, Any]:
        """
        Transcribe audio using OpenAI Whisper API
        
        Args:
            audio_data: Base64 encoded audio data
            audio_format: Audio format (wav, mp3, m4a, etc.)
            
        Returns:
            Transcription result with text and confidence
        """
        try:
            # Decode base64 audio
            audio_bytes = base64.b64decode(audio_data)
            
            # Create temporary file for Whisper API
            with tempfile.NamedTemporaryFile(suffix=f".{audio_format}", delete=False) as temp_file:
                temp_file.write(audio_bytes)
                temp_file_path = temp_file.name
            
            try:
                # Use OpenAI Whisper API for transcription
                with open(temp_file_path, "rb") as audio_file:
                    transcript = await self.openai_client.audio.transcriptions.create(
                        model=self.whisper_model,
                        file=audio_file,
                        response_format="verbose_json"
                    )
                
                return {
                    "success": True,
                    "transcription": transcript.text,
                    "language": getattr(transcript, 'language', 'en'),
                    "confidence": getattr(transcript, 'confidence', 0.9),
                    "duration": getattr(transcript, 'duration', 0)
                }
                
            finally:
                # Clean up temporary file
                os.unlink(temp_file_path)
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "transcription": "",
                "confidence": 0.0
            }
    
    def transcribe_audio_local(self, audio_data: str, audio_format: str = "wav") -> Dict[str, Any]:
        """
        Transcribe audio using local speech recognition (fallback)
        
        Args:
            audio_data: Base64 encoded audio data
            audio_format: Audio format
            
        Returns:
            Transcription result
        """
        if not self.microphone_available:
            return {
                "success": False,
                "error": "PyAudio not available - local speech recognition disabled",
                "transcription": "",
                "confidence": 0.0
            }
            
        try:
            # Decode base64 audio
            audio_bytes = base64.b64decode(audio_data)
            
            # Convert to AudioSegment for processing
            audio_segment = AudioSegment.from_file(io.BytesIO(audio_bytes), format=audio_format)
            
            # Convert to wav format for speech_recognition
            wav_data = io.BytesIO()
            audio_segment.export(wav_data, format="wav")
            wav_data.seek(0)
            
            # Use speech_recognition library
            with sr.AudioFile(wav_data) as source:
                audio = self.recognizer.record(source)
                
            # Try Google Speech Recognition (free)
            try:
                text = self.recognizer.recognize_google(audio)
                return {
                    "success": True,
                    "transcription": text,
                    "language": "en",
                    "confidence": 0.8,  # Estimated confidence
                    "method": "google"
                }
            except sr.UnknownValueError:
                return {
                    "success": False,
                    "error": "Could not understand audio",
                    "transcription": "",
                    "confidence": 0.0
                }
            except sr.RequestError as e:
                return {
                    "success": False,
                    "error": f"Speech recognition service error: {e}",
                    "transcription": "",
                    "confidence": 0.0
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "transcription": "",
                "confidence": 0.0
            }
    
    async def transcribe_audio(self, audio_data: str, audio_format: str = "wav", use_whisper: bool = True) -> Dict[str, Any]:
        """
        Main transcription method with fallback options
        
        Args:
            audio_data: Base64 encoded audio data
            audio_format: Audio format
            use_whisper: Whether to use Whisper API first
            
        Returns:
            Transcription result
        """
        if use_whisper:
            # Try Whisper API first
            result = await self.transcribe_audio_whisper(audio_data, audio_format)
            if result["success"]:
                return result
            
            # Fallback to local recognition
            print("Whisper API failed, falling back to local recognition")
        
        # Use local speech recognition
        return self.transcribe_audio_local(audio_data, audio_format)
    
    def validate_audio_data(self, audio_data: str, audio_format: str) -> Dict[str, Any]:
        """
        Validate audio data before processing
        
        Args:
            audio_data: Base64 encoded audio data
            audio_format: Audio format
            
        Returns:
            Validation result
        """
        try:
            # Decode and check basic properties
            audio_bytes = base64.b64decode(audio_data)
            
            # Check file size (max 25MB for Whisper API)
            file_size_mb = len(audio_bytes) / (1024 * 1024)
            if file_size_mb > 25:
                return {"valid": False, "error": "Audio file too large (max 25MB)"}
            
            # Check if it's a valid audio format
            supported_formats = ["wav", "mp3", "m4a", "flac", "ogg", "webm"]
            if audio_format.lower() not in supported_formats:
                return {"valid": False, "error": f"Unsupported audio format: {audio_format}"}
            
            # Try to load with pydub to verify it's valid audio
            audio_segment = AudioSegment.from_file(io.BytesIO(audio_bytes), format=audio_format)
            duration_seconds = len(audio_segment) / 1000.0
            
            # Check duration (reasonable limits)
            if duration_seconds > 300:  # 5 minutes max
                return {"valid": False, "error": "Audio too long (max 5 minutes)"}
            
            if duration_seconds < 0.1:  # At least 100ms
                return {"valid": False, "error": "Audio too short"}
            
            return {
                "valid": True,
                "duration_seconds": duration_seconds,
                "file_size_mb": file_size_mb,
                "sample_rate": audio_segment.frame_rate,
                "channels": audio_segment.channels
            }
            
        except Exception as e:
            return {"valid": False, "error": f"Invalid audio data: {str(e)}"}
    
    def preprocess_audio(self, audio_data: str, audio_format: str) -> Dict[str, Any]:
        """
        Preprocess audio for better transcription results
        
        Args:
            audio_data: Base64 encoded audio data
            audio_format: Audio format
            
        Returns:
            Preprocessed audio data
        """
        try:
            audio_bytes = base64.b64decode(audio_data)
            audio_segment = AudioSegment.from_file(io.BytesIO(audio_bytes), format=audio_format)
            
            # Normalize audio
            normalized_audio = audio_segment.normalize()
            
            # Convert to mono if stereo
            if normalized_audio.channels > 1:
                normalized_audio = normalized_audio.set_channels(1)
            
            # Set sample rate to 16kHz for better compatibility
            if normalized_audio.frame_rate != 16000:
                normalized_audio = normalized_audio.set_frame_rate(16000)
            
            # Export processed audio
            processed_data = io.BytesIO()
            normalized_audio.export(processed_data, format="wav")
            processed_data.seek(0)
            
            # Encode back to base64
            processed_base64 = base64.b64encode(processed_data.read()).decode('utf-8')
            
            return {
                "success": True,
                "processed_audio": processed_base64,
                "format": "wav",
                "sample_rate": 16000,
                "channels": 1
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "processed_audio": audio_data  # Return original if processing fails
            }