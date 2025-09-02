import base64
import io
import os
from typing import Dict, Any, Optional, Tuple
from PIL import Image, ImageEnhance, ImageFilter
import hashlib
from datetime import datetime

class ImageProcessor:
    def __init__(self):
        self.supported_formats = ['JPEG', 'PNG', 'TIFF', 'BMP', 'WEBP']
        self.max_file_size = 10 * 1024 * 1024  # 10MB
        self.max_dimensions = (4096, 4096)  # Max width/height
        
    def encode_image_to_base64(self, image_path: str) -> Dict[str, Any]:
        """
        Convert image file to base64 string
        
        Args:
            image_path: Path to image file
            
        Returns:
            Base64 encoded image data with metadata
        """
        try:
            if not os.path.exists(image_path):
                return {"success": False, "error": "Image file not found"}
            
            with open(image_path, "rb") as image_file:
                image_data = image_file.read()
                
            # Validate file size
            if len(image_data) > self.max_file_size:
                return {"success": False, "error": "Image file too large (max 10MB)"}
            
            # Get image info
            image = Image.open(image_path)
            
            # Encode to base64
            base64_string = base64.b64encode(image_data).decode('utf-8')
            
            return {
                "success": True,
                "base64_data": base64_string,
                "format": image.format,
                "size": image.size,
                "mode": image.mode,
                "file_size": len(image_data)
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def decode_base64_to_image(self, base64_data: str, output_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Convert base64 string to image file
        
        Args:
            base64_data: Base64 encoded image data
            output_path: Optional output file path
            
        Returns:
            Image file information
        """
        try:
            # Decode base64
            image_data = base64.b64decode(base64_data)
            
            # Open image from bytes
            image = Image.open(io.BytesIO(image_data))
            
            # Save if output path provided
            if output_path:
                image.save(output_path)
                return {
                    "success": True,
                    "output_path": output_path,
                    "format": image.format,
                    "size": image.size,
                    "mode": image.mode
                }
            
            return {
                "success": True,
                "image_object": image,
                "format": image.format,
                "size": image.size,
                "mode": image.mode
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def validate_medical_image(self, base64_data: str) -> Dict[str, Any]:
        """
        Validate image for medical analysis
        
        Args:
            base64_data: Base64 encoded image data
            
        Returns:
            Validation result with recommendations
        """
        try:
            # Decode and open image
            image_data = base64.b64decode(base64_data)
            image = Image.open(io.BytesIO(image_data))
            
            validation_result = {
                "valid": True,
                "warnings": [],
                "recommendations": [],
                "metadata": {
                    "format": image.format,
                    "size": image.size,
                    "mode": image.mode,
                    "file_size_mb": len(image_data) / (1024 * 1024)
                }
            }
            
            # Check format
            if image.format not in self.supported_formats:
                validation_result["valid"] = False
                validation_result["warnings"].append(f"Unsupported format: {image.format}")
                return validation_result
            
            # Check dimensions
            width, height = image.size
            if width < 100 or height < 100:
                validation_result["warnings"].append("Image resolution is very low, may affect analysis quality")
                validation_result["recommendations"].append("Use higher resolution images for better analysis")
            
            if width > self.max_dimensions[0] or height > self.max_dimensions[1]:
                validation_result["warnings"].append("Image resolution is very high, will be resized")
                validation_result["recommendations"].append("Consider resizing image to reduce processing time")
            
            # Check file size
            file_size_mb = len(image_data) / (1024 * 1024)
            if file_size_mb > 5:
                validation_result["warnings"].append("Large file size may slow processing")
            
            # Check image quality metrics
            quality_metrics = self._assess_image_quality(image)
            validation_result["quality_metrics"] = quality_metrics
            
            if quality_metrics["brightness"] < 0.2:
                validation_result["warnings"].append("Image appears too dark")
                validation_result["recommendations"].append("Consider brightening the image")
            
            if quality_metrics["brightness"] > 0.9:
                validation_result["warnings"].append("Image appears overexposed")
                validation_result["recommendations"].append("Consider reducing brightness")
            
            if quality_metrics["contrast"] < 0.3:
                validation_result["warnings"].append("Low contrast detected")
                validation_result["recommendations"].append("Increase contrast for better analysis")
            
            return validation_result
            
        except Exception as e:
            return {
                "valid": False,
                "error": str(e),
                "warnings": ["Failed to validate image"],
                "recommendations": ["Please ensure the image is valid and try again"]
            }
    
    def enhance_medical_image(self, base64_data: str) -> Dict[str, Any]:
        """
        Enhance image for better medical analysis
        
        Args:
            base64_data: Base64 encoded image data
            
        Returns:
            Enhanced image data
        """
        try:
            # Decode image
            image_data = base64.b64decode(base64_data)
            image = Image.open(io.BytesIO(image_data))
            
            # Convert to RGB if needed
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Apply enhancements
            enhanced_image = image
            
            # Assess current quality
            quality_metrics = self._assess_image_quality(image)
            
            # Apply contrast enhancement if needed
            if quality_metrics["contrast"] < 0.5:
                contrast_enhancer = ImageEnhance.Contrast(enhanced_image)
                enhanced_image = contrast_enhancer.enhance(1.2)
            
            # Apply brightness adjustment if needed
            if quality_metrics["brightness"] < 0.3:
                brightness_enhancer = ImageEnhance.Brightness(enhanced_image)
                enhanced_image = brightness_enhancer.enhance(1.1)
            elif quality_metrics["brightness"] > 0.8:
                brightness_enhancer = ImageEnhance.Brightness(enhanced_image)
                enhanced_image = brightness_enhancer.enhance(0.9)
            
            # Apply sharpening
            sharpness_enhancer = ImageEnhance.Sharpness(enhanced_image)
            enhanced_image = sharpness_enhancer.enhance(1.1)
            
            # Apply noise reduction (slight blur)
            enhanced_image = enhanced_image.filter(ImageFilter.GaussianBlur(radius=0.5))
            
            # Convert back to base64
            output_buffer = io.BytesIO()
            enhanced_image.save(output_buffer, format='JPEG', quality=95)
            output_buffer.seek(0)
            
            enhanced_base64 = base64.b64encode(output_buffer.read()).decode('utf-8')
            
            return {
                "success": True,
                "enhanced_image": enhanced_base64,
                "enhancements_applied": [
                    "contrast_adjustment",
                    "brightness_adjustment", 
                    "sharpening",
                    "noise_reduction"
                ],
                "original_quality": quality_metrics,
                "enhanced_quality": self._assess_image_quality(enhanced_image)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "enhanced_image": base64_data  # Return original if enhancement fails
            }
    
    def resize_image(self, base64_data: str, max_size: Tuple[int, int] = (1024, 1024)) -> Dict[str, Any]:
        """
        Resize image while maintaining aspect ratio
        
        Args:
            base64_data: Base64 encoded image data
            max_size: Maximum dimensions (width, height)
            
        Returns:
            Resized image data
        """
        try:
            # Decode image
            image_data = base64.b64decode(base64_data)
            image = Image.open(io.BytesIO(image_data))
            
            original_size = image.size
            
            # Calculate new size maintaining aspect ratio
            image.thumbnail(max_size, Image.Resampling.LANCZOS)
            new_size = image.size
            
            # Convert to base64
            output_buffer = io.BytesIO()
            image.save(output_buffer, format='JPEG', quality=90)
            output_buffer.seek(0)
            
            resized_base64 = base64.b64encode(output_buffer.read()).decode('utf-8')
            
            return {
                "success": True,
                "resized_image": resized_base64,
                "original_size": original_size,
                "new_size": new_size,
                "compression_ratio": len(base64.b64decode(resized_base64)) / len(image_data)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "resized_image": base64_data  # Return original if resize fails
            }
    
    def generate_image_hash(self, base64_data: str) -> str:
        """
        Generate unique hash for image to prevent duplicates
        
        Args:
            base64_data: Base64 encoded image data
            
        Returns:
            SHA256 hash of image
        """
        image_data = base64.b64decode(base64_data)
        return hashlib.sha256(image_data).hexdigest()
    
    def save_medical_image(self, base64_data: str, user_id: int, conversation_id: int) -> Dict[str, Any]:
        """
        Save medical image to storage with proper naming
        
        Args:
            base64_data: Base64 encoded image data
            user_id: User ID
            conversation_id: Conversation ID
            
        Returns:
            File path and metadata
        """
        try:
            # Create directory structure
            base_dir = "uploads/medical_images"
            user_dir = os.path.join(base_dir, f"user_{user_id}")
            os.makedirs(user_dir, exist_ok=True)
            
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_hash = self.generate_image_hash(base64_data)[:8]
            filename = f"medical_img_{conversation_id}_{timestamp}_{image_hash}.jpg"
            file_path = os.path.join(user_dir, filename)
            
            # Decode and save image
            image_data = base64.b64decode(base64_data)
            image = Image.open(io.BytesIO(image_data))
            
            # Convert to RGB and save as JPEG
            if image.mode != 'RGB':
                image = image.convert('RGB')
            
            image.save(file_path, 'JPEG', quality=95)
            
            return {
                "success": True,
                "file_path": file_path,
                "filename": filename,
                "file_size": os.path.getsize(file_path),
                "image_hash": image_hash
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _assess_image_quality(self, image: Image.Image) -> Dict[str, float]:
        """
        Assess basic image quality metrics
        
        Args:
            image: PIL Image object
            
        Returns:
            Quality metrics dictionary
        """
        try:
            # Convert to grayscale for analysis
            gray_image = image.convert('L')
            pixels = list(gray_image.getdata())
            
            # Calculate brightness (average pixel value)
            brightness = sum(pixels) / len(pixels) / 255.0
            
            # Calculate contrast (standard deviation of pixels)
            mean_brightness = sum(pixels) / len(pixels)
            variance = sum((p - mean_brightness) ** 2 for p in pixels) / len(pixels)
            contrast = (variance ** 0.5) / 255.0
            
            # Calculate sharpness (using Laplacian variance)
            # This is a simplified metric
            sharpness = 0.5  # Placeholder - would need more complex calculation
            
            return {
                "brightness": brightness,
                "contrast": contrast,
                "sharpness": sharpness
            }
            
        except Exception:
            return {
                "brightness": 0.5,
                "contrast": 0.5,
                "sharpness": 0.5
            }