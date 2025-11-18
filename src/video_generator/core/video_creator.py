"""Video creation using MoviePy with ImageSequenceClip."""

from pathlib import Path
from typing import List, Tuple

import numpy as np
from moviepy import ImageSequenceClip, AudioFileClip, concatenate_audioclips, ImageClip, concatenate_videoclips
from PIL import Image

from .config import AppConfig
from ..utils.logger import get_logger

logger = get_logger(__name__)


class VideoCreator:
    """Create video from images and audio using MoviePy."""
    
    def __init__(self, config: AppConfig, temp_dir: Path):
        """Initialize video creator.
        
        Args:
            config: Application configuration
            temp_dir: Temporary directory for intermediate files
        """
        self.config = config
        self.temp_dir = temp_dir
        self.temp_dir.mkdir(parents=True, exist_ok=True)
    
    def create(
        self,
        image_files: List[Path],
        audio_files: List[Path]
    ) -> Tuple[Path, float]:
        """Create video from images and audio.
        
        This method uses ImageSequenceClip to create a video where each slide
        is repeated for exactly the duration of its corresponding audio.
        
        Args:
            image_files: List of image file paths (slides)
            audio_files: List of audio file paths (narrations)
            
        Returns:
            Tuple of (output video path, total duration in seconds)
            
        Raises:
            ValueError: If number of images and audio files don't match
            Exception: If video creation fails
        """
        if len(image_files) != len(audio_files):
            raise ValueError(
                f"Mismatch: {len(image_files)} images but {len(audio_files)} audio files"
            )
        
        logger.info("Creating video with MoviePy ImageSequenceClip...")
        
        # Calculate frame counts for each slide
        fps = self.config.fps
        frame_counts = []
        audio_clips = []
        total_duration = 0.0
        
        logger.info(f"Calculating frame counts (fps={fps})...")
        
        for i, (slide_file, audio_file) in enumerate(zip(image_files, audio_files)):
            # Load audio to get duration
            audio_clip = AudioFileClip(str(audio_file))
            audio_clips.append(audio_clip)
            audio_duration = audio_clip.duration
            total_duration += audio_duration
            
            # Calculate number of frames needed for this slide
            num_frames = int(audio_duration * fps)
            frame_counts.append(num_frames)
            
            logger.debug(
                f"Slide {i}: {audio_duration:.2f}s = {num_frames} frames"
            )
        
        # Create frame sequence (repeat each image for its duration)
        logger.info("Generating frame sequence...")
        frames = self._create_frame_sequence(image_files, frame_counts)
        
        logger.info(f"Total frames: {len(frames)}")
        
        # Create video clip from frame sequence
        logger.info("Creating video clip from frames...")
        video_clip = ImageSequenceClip(frames, fps=fps)
        
        # Concatenate all audio clips
        logger.info("Assembling audio track...")
        final_audio = concatenate_audioclips(audio_clips)
        
        # Add audio to video
        final_video = video_clip.with_audio(final_audio)
        
        # Verify durations
        video_duration = final_video.duration
        audio_duration = final_audio.duration
        
        logger.info(f"Video duration: {video_duration:.2f}s")
        logger.info(f"Audio duration: {audio_duration:.2f}s")
        
        if abs(video_duration - audio_duration) > 0.5:
            logger.warning(
                f"Duration mismatch detected: video={video_duration:.2f}s, "
                f"audio={audio_duration:.2f}s"
            )
        
        # Export video
        output_path = self.config.output_video
        self._export_video(final_video, output_path)
        
        # Cleanup
        logger.debug("Closing clips...")
        final_video.close()
        final_audio.close()
        for clip in audio_clips:
            clip.close()
        
        # Get file info
        file_size = output_path.stat().st_size / (1024 * 1024)
        minutes = int(total_duration // 60)
        seconds = int(total_duration % 60)
        
        logger.info(
            f"✓ Video created: {output_path} "
            f"({file_size:.1f} MB, {minutes}m {seconds}s)"
        )
        
        return output_path, total_duration
    
    def _create_frame_sequence(
        self,
        image_files: List[Path],
        frame_counts: List[int]
    ) -> List[np.ndarray]:
        """Create sequence of frames by repeating each image.
        
        Args:
            image_files: List of image file paths
            frame_counts: Number of frames for each image
            
        Returns:
            List of numpy arrays (frames)
        """
        frames = []
        
        for i, (slide_file, num_frames) in enumerate(zip(image_files, frame_counts)):
            # Load image
            img = Image.open(str(slide_file))
            
            # Convert to RGB if needed (remove alpha channel)
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            img_array = np.array(img)
            
            # Repeat image for all its frames
            for _ in range(num_frames):
                frames.append(img_array)
            
            logger.debug(f"✓ Slide {i}: {num_frames} frames added")
        
        return frames
    
    def _export_video(self, video_clip, output_path: Path) -> None:
        """Export video with configured settings using MoviePy.
        
        Args:
            video_clip: MoviePy video clip
            output_path: Output file path
        """
        logger.info(f"Exporting video to {output_path}...")
        logger.info(
            f"Settings: {self.config.fps} fps, "
            f"{self.config.codec} codec, "
            f"{self.config.bitrate} bitrate, "
            f"{self.config.preset} preset"
        )
        
        try:
            video_clip.write_videofile(
                str(output_path),
                fps=self.config.fps,
                codec=self.config.codec,
                audio_codec=self.config.audio_codec,
                bitrate=self.config.bitrate,
                preset=self.config.preset,
                logger=None,
                verbose=False
            )
        except TypeError:
            # Fallback for older MoviePy versions
            video_clip.write_videofile(
                str(output_path),
                fps=self.config.fps,
                codec=self.config.codec,
                audio_codec=self.config.audio_codec,
                bitrate=self.config.bitrate,
                preset=self.config.preset
            )
        
        logger.info("✓ Export completed")


class VideoCreatorOptimized(VideoCreator):
    """Optimized video creator with memory management."""
    
    def _create_frame_sequence(
        self,
        image_files: List[Path],
        frame_counts: List[int]
    ) -> List[np.ndarray]:
        """Create frame sequence with memory optimization.
        
        This version manages memory better for large videos.
        
        Args:
            image_files: List of image file paths
            frame_counts: Number of frames for each image
            
        Returns:
            List of numpy arrays (frames)
        """
        frames = []
        total_frames = sum(frame_counts)
        
        logger.info(f"Creating {total_frames:,} frames (memory optimized)...")
        
        # Estimate memory usage
        sample_img = Image.open(str(image_files[0]))
        if sample_img.mode != 'RGB':
            sample_img = sample_img.convert('RGB')
        sample_array = np.array(sample_img)
        bytes_per_frame = sample_array.nbytes
        total_mb = (bytes_per_frame * total_frames) / (1024 * 1024)
        
        logger.info(f"Estimated memory usage: {total_mb:.1f} MB")
        
        if total_mb > 1000:  # > 1GB
            logger.warning(
                f"Large memory usage detected ({total_mb:.1f} MB). "
                "Consider reducing video length or resolution."
            )
        
        for i, (slide_file, num_frames) in enumerate(zip(image_files, frame_counts)):
            img = Image.open(str(slide_file))
            
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Cache the array to avoid repeated conversions
            img_array = np.array(img)
            
            # Add frames
            frames.extend([img_array] * num_frames)
            
            logger.debug(
                f"✓ Slide {i}: {num_frames} frames added "
                f"({len(frames):,}/{total_frames:,} total)"
            )
            
            # Force garbage collection for large videos
            if total_mb > 500 and i % 5 == 0:
                import gc
                gc.collect()
        
        return frames


def create_video_clip_by_clip(
    config: AppConfig,
    image_files: List[Path],
    audio_files: List[Path]
) -> Tuple[Path, float]:
    """Alternative method: Create video by concatenating individual clips.
    
    This method creates individual video clips for each slide and then
    concatenates them using MoviePy. Can be more memory efficient for very long videos.
    
    Args:
        config: Application configuration
        image_files: List of image file paths
        audio_files: List of audio file paths
        
    Returns:
        Tuple of (output video path, total duration in seconds)
    """
    logger.info("Creating video using clip-by-clip method...")
    
    clips = []
    total_duration = 0.0
    
    for i, (image_file, audio_file) in enumerate(zip(image_files, audio_files)):
        # Load audio
        audio_clip = AudioFileClip(str(audio_file))
        duration = audio_clip.duration
        total_duration += duration
        
        # Create image clip with exact audio duration
        image_clip = ImageClip(str(image_file), duration=duration)
        
        # Add audio to clip
        video_clip = image_clip.with_audio(audio_clip)
        video_clip.fps = config.fps
        
        clips.append(video_clip)
        
        logger.debug(f"Clip {i}: {duration:.2f}s")
    
    # Concatenate all clips
    logger.info("Concatenating clips...")
    final_video = concatenate_videoclips(clips, method="compose")
    
    # Export
    output_path = config.output_video
    logger.info(f"Exporting to {output_path}...")
    
    try:
        final_video.write_videofile(
            str(output_path),
            fps=config.fps,
            codec=config.codec,
            audio_codec=config.audio_codec,
            bitrate=config.bitrate,
            preset=config.preset,
            logger=None,
            verbose=False
        )
    except TypeError:
        # Fallback for older MoviePy versions
        final_video.write_videofile(
            str(output_path),
            fps=config.fps,
            codec=config.codec,
            audio_codec=config.audio_codec,
            bitrate=config.bitrate,
            preset=config.preset
        )
    
    # Cleanup
    for clip in clips:
        clip.close()
    final_video.close()
    
    file_size = output_path.stat().st_size / (1024 * 1024)
    logger.info(f"✓ Video created: {output_path} ({file_size:.1f} MB)")
    
    return output_path, total_duration