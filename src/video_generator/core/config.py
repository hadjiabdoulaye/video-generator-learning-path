"""Configuration management using Pydantic Settings."""

from enum import Enum
from pathlib import Path
from typing import Literal, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Language(str, Enum):
    """Supported languages."""
    FRENCH = "fr"
    ENGLISH = "en"


class VoiceGender(str, Enum):
    """Voice gender options."""
    MALE = "MALE"
    FEMALE = "FEMALE"
    NEUTRAL = "NEUTRAL"


class AppConfig(BaseSettings):
    """Main application configuration - All in one place."""
    
    # ============================================================================
    # API Settings
    # ============================================================================
    google_api_key: str = Field(
        default="",
        description="Google Cloud API key for Text-to-Speech"
    )
    tts_api_url: str = Field(
        default="https://texttospeech.googleapis.com/v1/text:synthesize",
        description="Text-to-Speech API endpoint"
    )
    request_timeout: int = Field(
        default=30,
        ge=1,
        description="API request timeout in seconds"
    )
    
    # ============================================================================
    # File Paths
    # ============================================================================
    input_file: Path = Field(
        description="Input PDF file path"
    )
    output_video: Path = Field(
        default=Path("output.mp4"),
        description="Output video file path"
    )
    temp_dir: Path = Field(
        default=Path("temp"),
        description="Temporary directory for intermediate files"
    )
    
    # ============================================================================
    # Voice Configuration
    # ============================================================================
    language: Language = Field(
        default=Language.FRENCH,
        description="Narration language"
    )
    voice_language_code: str = Field(
        default="fr-FR",
        description="Language code (e.g., 'fr-FR', 'en-US')"
    )
    voice_name: str = Field(
        default="fr-FR-Neural2-B",
        description="Voice name (e.g., 'fr-FR-Neural2-B')"
    )
    voice_gender: VoiceGender = Field(
        default=VoiceGender.MALE,
        description="Voice gender"
    )
    speaking_rate: float = Field(
        default=0.95,
        ge=0.25,
        le=4.0,
        description="Speaking rate (0.25 to 4.0, 1.0 is normal)"
    )
    pitch: float = Field(
        default=0.0,
        ge=-20.0,
        le=20.0,
        description="Voice pitch (-20.0 to 20.0, 0.0 is normal)"
    )
    
    # ============================================================================
    # Video Settings
    # ============================================================================
    fps: int = Field(
        default=24,
        ge=1,
        le=60,
        description="Frames per second"
    )
    bitrate: str = Field(
        default="3000k",
        description="Video bitrate (e.g., '3000k', '5M')"
    )
    codec: str = Field(
        default="libx264",
        description="Video codec"
    )
    audio_codec: str = Field(
        default="aac",
        description="Audio codec"
    )
    audio_bitrate: str = Field(
        default="192k",
        description="Audio bitrate"
    )
    preset: Literal[
        "ultrafast", "superfast", "veryfast", "faster", 
        "fast", "medium", "slow", "slower", "veryslow"
    ] = Field(
        default="medium",
        description="ffmpeg encoding preset"
    )
    
    # ============================================================================
    # General Settings
    # ============================================================================
    keep_temp_files: bool = Field(
        default=False,
        description="Keep temporary files after processing"
    )
    verbose: bool = Field(
        default=False,
        description="Enable verbose logging"
    )
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="allow"  # Permet les champs supplémentaires
    )
    
    @field_validator("input_file")
    @classmethod
    def validate_input_exists(cls, v: Path) -> Path:
        """Validate that input file exists."""
        if not v.exists():
            raise ValueError(f"Input file does not exist: {v}")
        if v.suffix.lower() not in [".pdf"]:
            raise ValueError(f"Input file must be PDF, got: {v.suffix}")
        return v
    
    @field_validator("google_api_key")
    @classmethod
    def validate_api_key(cls, v: str) -> str:
        """Validate API key format."""
        if not v or v == "VOTRE_CLE_API_ICI" or v == "your_api_key_here":
            raise ValueError(
                "Invalid Google API key. Set GOOGLE_API_KEY environment variable "
                "or provide --api-key option"
            )
        if len(v) < 20:
            raise ValueError("API key seems too short. Please check your key.")
        return v
    
    @field_validator("temp_dir")
    @classmethod
    def create_temp_dir(cls, v: Path) -> Path:
        """Create temp directory if it doesn't exist."""
        v.mkdir(parents=True, exist_ok=True)
        return v
    
    @classmethod
    def create(
        cls,
        input_file: Path,
        output_video: Optional[Path] = None,
        language: Language = Language.FRENCH,
        voice_name: Optional[str] = None,
        api_key: Optional[str] = None,
        keep_temp_files: bool = False,
        verbose: bool = False,
    ) -> "AppConfig":
        """Create configuration with sensible defaults.
        
        Args:
            input_file: Input PDF file path
            output_video: Output video file path
            language: Narration language
            voice_name: Optional voice name override
            api_key: Optional API key override
            keep_temp_files: Keep temporary files
            verbose: Enable verbose logging
            
        Returns:
            AppConfig instance
        """
        import os
        
        # Get API key
        final_api_key = api_key or os.getenv("GOOGLE_API_KEY", "")
        
        # Determine output video name
        if output_video is None:
            output_video = input_file.with_suffix(".mp4")
        
        # Determine temp directory
        temp_dir = Path(f"temp_{language.value}")
        
        # Voice defaults per language
        voice_defaults = {
            Language.FRENCH: {
                "voice_language_code": "fr-FR",
                "voice_name": "fr-FR-Neural2-B",
                "voice_gender": VoiceGender.MALE,
                "speaking_rate": 0.95,
            },
            Language.ENGLISH: {
                "voice_language_code": "en-US",
                "voice_name": "en-US-Neural2-J",
                "voice_gender": VoiceGender.MALE,
                "speaking_rate": 1.0,
            },
        }
        
        voice_config = voice_defaults[language].copy()
        if voice_name:
            voice_config["voice_name"] = voice_name
        
        return cls(
            google_api_key=final_api_key,
            input_file=input_file,
            output_video=output_video,
            temp_dir=temp_dir,
            language=language,
            keep_temp_files=keep_temp_files,
            verbose=verbose,
            **voice_config
        )
    
    @property
    def slides_dir(self) -> Path:
        """Get slides directory path."""
        path = self.temp_dir / "slides"
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def audio_dir(self) -> Path:
        """Get audio directory path."""
        path = self.temp_dir / "audio"
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    def model_dump_summary(self) -> dict:
        """Get configuration summary for logging."""
        return {
            "input": str(self.input_file),
            "output": str(self.output_video),
            "language": self.language.value,
            "voice": self.voice_name,
            "temp_dir": str(self.temp_dir),
        }


# Predefined voice configurations
VOICE_PRESETS = {
    # French voices
    "fr-male-1": {
        "voice_language_code": "fr-FR",
        "voice_name": "fr-FR-Neural2-B",
        "voice_gender": VoiceGender.MALE,
        "speaking_rate": 0.95
    },
    "fr-male-2": {
        "voice_language_code": "fr-FR",
        "voice_name": "fr-FR-Neural2-D",
        "voice_gender": VoiceGender.MALE,
        "speaking_rate": 0.95
    },
    "fr-female-1": {
        "voice_language_code": "fr-FR",
        "voice_name": "fr-FR-Neural2-A",
        "voice_gender": VoiceGender.FEMALE,
        "speaking_rate": 0.95
    },
    "fr-female-2": {
        "voice_language_code": "fr-FR",
        "voice_name": "fr-FR-Neural2-C",
        "voice_gender": VoiceGender.FEMALE,
        "speaking_rate": 0.95
    },
    
    # US English voices
    "en-us-male-1": {
        "voice_language_code": "en-US",
        "voice_name": "en-US-Neural2-J",
        "voice_gender": VoiceGender.MALE,
        "speaking_rate": 1.0
    },
    "en-us-male-2": {
        "voice_language_code": "en-US",
        "voice_name": "en-US-Neural2-D",
        "voice_gender": VoiceGender.MALE,
        "speaking_rate": 1.0
    },
    "en-us-female-1": {
        "voice_language_code": "en-US",
        "voice_name": "en-US-Neural2-C",
        "voice_gender": VoiceGender.FEMALE,
        "speaking_rate": 1.0
    },
    "en-us-female-2": {
        "voice_language_code": "en-US",
        "voice_name": "en-US-Neural2-F",
        "voice_gender": VoiceGender.FEMALE,
        "speaking_rate": 1.0
    },
    
    # British English voices
    "en-gb-male": {
        "voice_language_code": "en-GB",
        "voice_name": "en-GB-Neural2-B",
        "voice_gender": VoiceGender.MALE,
        "speaking_rate": 1.0
    },
    "en-gb-female": {
        "voice_language_code": "en-GB",
        "voice_name": "en-GB-Neural2-A",
        "voice_gender": VoiceGender.FEMALE,
        "speaking_rate": 1.0
    },
}


def get_voice_preset(preset_name: str) -> dict:
    """Get a predefined voice configuration.
    
    Args:
        preset_name: Name of the voice preset
        
    Returns:
        Voice configuration dict
        
    Raises:
        ValueError: If preset name is invalid
    """
    if preset_name not in VOICE_PRESETS:
        available = ", ".join(VOICE_PRESETS.keys())
        raise ValueError(
            f"Unknown voice preset: {preset_name}. "
            f"Available presets: {available}"
        )
    return VOICE_PRESETS[preset_name]