"""Audio generation using Google Cloud TTS."""

import base64
from pathlib import Path
from typing import List

import requests

from .config import AppConfig
from ..utils.logger import get_logger

logger = get_logger(__name__)


class AudioGenerator:
    """Generate audio files using Google Cloud Text-to-Speech."""
    
    def __init__(self, config: AppConfig, output_dir: Path):
        self.config = config
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate(self, texts: List[str]) -> List[Path]:
        logger.info(f"Generating {len(texts)} audio files...")
        
        audio_files = []
        
        for i, text in enumerate(texts):
            logger.debug(f"Generating audio {i + 1}/{len(texts)}")
            
            request_data = {
                "input": {"text": text},
                "voice": {
                    "languageCode": self.config.voice_language_code,
                    "name": self.config.voice_name,
                    "ssmlGender": self.config.voice_gender.value
                },
                "audioConfig": {
                    "audioEncoding": "MP3",
                    "speakingRate": self.config.speaking_rate,
                    "pitch": self.config.pitch
                }
            }
            
            try:
                response = requests.post(
                    self.config.tts_api_url,
                    headers={"Content-Type": "application/json"},
                    params={"key": self.config.google_api_key},
                    json=request_data,
                    timeout=self.config.request_timeout
                )
                
                if response.status_code != 200:
                    error_msg = response.json().get('error', {}).get('message', 'Unknown error')
                    raise Exception(f"API Error (code {response.status_code}): {error_msg}")
                
                audio_content = response.json()["audioContent"]
                audio_file = self.output_dir / f"narration_{i}.mp3"
                
                with open(audio_file, 'wb') as out:
                    out.write(base64.b64decode(audio_content))
                
                audio_files.append(audio_file)
                file_size = audio_file.stat().st_size / 1024
                logger.debug(f"✓ Generated: {audio_file.name} ({file_size:.1f} KB)")
                
            except requests.exceptions.RequestException as e:
                raise Exception(f"Network error: {e}")
        
        logger.info(f"✓ Generated {len(audio_files)} audio files")
        return audio_files