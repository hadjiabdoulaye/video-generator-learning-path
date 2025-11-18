"""Command-line interface for MLOps Video Generator."""

import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from .core.config import AppConfig, Language, VOICE_PRESETS, get_voice_preset
from .core.audio_generator import AudioGenerator
from .core.converter import PDFConverter
from .core.video_creator import (
    VideoCreator
)
from .data.narrations_en import NARRATIONS_EN
from .data.narrations_fr import NARRATIONS_FR
from .utils.logger import get_logger

console = Console()
logger = get_logger(__name__)


@click.group()
@click.version_option(version="1.0.0", prog_name="mlops-video")
def cli():
    """MLOps Video Generator - Create professional videos from presentations.
    
    Transform your PowerPoint presentations into engaging videos with AI narration
    using Google Cloud Text-to-Speech.
    
    Examples:
    
        # Basic usage
        mlops-video generate presentation.pdf
        
        # English with custom output
        mlops-video generate presentation.pdf -o video.mp4 -l en
        
        # List available voices
        mlops-video voices
        
        # Validate configuration
        mlops-video validate presentation.pdf
    """
    pass


@cli.command()
@click.argument('input_file', type=click.Path(exists=True, path_type=Path))
@click.option(
    '--output', '-o',
    type=click.Path(path_type=Path),
    help='Output video file path (default: input name with .mp4 extension)'
)
@click.option(
    '--language', '-l',
    type=click.Choice(['fr', 'en'], case_sensitive=False),
    default='fr',
    show_default=True,
    help='Narration language'
)
@click.option(
    '--voice',
    help='Voice name (e.g., fr-FR-Neural2-B) or preset (e.g., en-us-male-1). '
         'Use "mlops-video voices" to see available presets.'
)
@click.option(
    '--api-key',
    envvar='GOOGLE_API_KEY',
    help='Google Cloud API key (or set GOOGLE_API_KEY environment variable)'
)
@click.option(
    '--method',
    type=click.Choice(['sequence', 'clips', 'optimized'], case_sensitive=False),
    default='sequence',
    show_default=True,
    help='Video creation method:\n'
         'sequence = ImageSequenceClip (recommended),\n'
         'clips = Concatenate individual clips,\n'
         'optimized = Memory-optimized sequence'
)
@click.option(
    '--keep-temp',
    is_flag=True,
    help='Keep temporary files after processing (useful for debugging)'
)
@click.option(
    '--verbose', '-v',
    is_flag=True,
    help='Enable verbose logging'
)
@click.option(
    '--speaking-rate',
    type=float,
    help='Speaking rate (0.25 to 4.0). Default: 0.95 for French, 1.0 for English'
)
@click.option(
    '--pitch',
    type=float,
    help='Voice pitch (-20.0 to 20.0, 0.0 is normal)'
)
@click.option(
    '--fps',
    type=int,
    help='Video frames per second (default: 24)'
)
@click.option(
    '--bitrate',
    help='Video bitrate (e.g., "3000k", "5M"). Default: 3000k'
)
@click.option(
    '--preset',
    type=click.Choice([
        'ultrafast', 'superfast', 'veryfast', 'faster',
        'fast', 'medium', 'slow', 'slower', 'veryslow'
    ]),
    help='ffmpeg encoding preset (default: medium). '
         'Faster presets = larger files, slower = better compression'
)
def generate(
    input_file: Path,
    output: Optional[Path],
    language: str,
    voice: Optional[str],
    api_key: Optional[str],
    method: str,
    keep_temp: bool,
    verbose: bool,
    speaking_rate: Optional[float],
    pitch: Optional[float],
    fps: Optional[int],
    bitrate: Optional[str],
    preset: Optional[str]
) -> None:
    """Generate video from PDF with AI narration.
    
    INPUT_FILE must be a PDF file. Export your PowerPoint presentation to PDF first.
    
    \b
    Examples:
        # French video (default)
        mlops-video generate presentation.pdf
        
        # English video with custom output
        mlops-video generate presentation.pdf -o video.mp4 -l en
        
        # Use voice preset
        mlops-video generate presentation.pdf --voice en-us-female-1
        
        # Custom voice settings
        mlops-video generate presentation.pdf \\
            --speaking-rate 1.2 \\
            --pitch 2.0 \\
            --fps 30
        
        # Memory-optimized method for large videos
        mlops-video generate long_presentation.pdf --method optimized
        
        # Keep temporary files for inspection
        mlops-video generate presentation.pdf --keep-temp --verbose
    """
    try:
        console.print("\n[bold blue]🎥 MLOps Video Generator v1.0.0[/bold blue]")
        console.print("[dim]Professional video creation from presentations[/dim]\n")
        
        # Resolve voice name (could be preset or direct voice name)
        # Resolve voice name (could be preset or direct voice name)
        voice_name = None
        if voice:
            if voice in VOICE_PRESETS:
                voice_config = get_voice_preset(voice)
                voice_name = voice_config["voice_name"]  # ← Changé
                console.print(f"[dim]✓ Using voice preset: {voice}[/dim]")
            else:
                voice_name = voice
                console.print(f"[dim]✓ Using custom voice: {voice}[/dim]")
        
        # Create configuration
        lang = Language.FRENCH if language.lower() == 'fr' else Language.ENGLISH
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("[cyan]Loading configuration...", total=None)
            
            # Autour de la ligne où AppConfig.create est appelé
            config = AppConfig.create(
                input_file=input_file,
                output_video=output,
                language=lang,
                voice_name=voice_name,
                api_key=api_key,
                keep_temp_files=keep_temp,  # ← Paramètre direct
                verbose=verbose              # ← Paramètre direct
            )

            # Appliquer les paramètres après création
            if speaking_rate is not None:
                config.speaking_rate = speaking_rate  # ← Direct
            if pitch is not None:
                config.pitch = pitch
            if fps is not None:
                config.fps = fps
            if bitrate is not None:
                config.bitrate = bitrate
            if preset is not None:
                config.preset = preset
            
            progress.update(task, completed=True)
        
        # Display configuration summary
        _display_config_summary(config, method)
        
        # Get narrations for selected language
        narrations = NARRATIONS_FR if lang == Language.FRENCH else NARRATIONS_EN
        
        # Step 1: Convert PDF to images
        console.print("\n[bold]Step 1/3:[/bold] Converting PDF to images")
        converter = PDFConverter(config.slides_dir)
        image_files = converter.convert(config.input_file) 
        console.print(f"[green]✓[/green] Converted {len(image_files)} slides\n")
        
        # Validate narrations count
        if len(narrations) < len(image_files):
            console.print(
                f"[yellow]⚠️  Warning:[/yellow] {len(image_files)} slides but only "
                f"{len(narrations)} narrations available. Using first {len(narrations)} slides."
            )
            image_files = image_files[:len(narrations)]
        elif len(narrations) > len(image_files):
            console.print(
                f"[yellow]⚠️  Warning:[/yellow] {len(narrations)} narrations but only "
                f"{len(image_files)} slides. Using first {len(image_files)} narrations."
            )
            narrations = narrations[:len(image_files)]
        
        # Step 2: Generate audio files
        console.print("[bold]Step 2/3:[/bold] Generating audio with Google Cloud TTS")
        audio_gen = AudioGenerator(config, config.audio_dir)
        audio_files = audio_gen.generate(narrations)
        console.print(f"[green]✓[/green] Generated {len(audio_files)} audio files\n")
        
        # Step 3: Create video with selected method
        console.print(f"[bold]Step 3/3:[/bold] Creating video (method: {method})")
        if method.lower() == 'sequence':
            console.print(f"ok")
            video_creator = VideoCreator(config, config.temp_dir)
            output_path, duration = video_creator.create(image_files, audio_files)

        elif method.lower() == 'clips':
            from .core.video_creator import create_video_clip_by_clip
            output_path, duration = create_video_clip_by_clip(
                config, image_files, audio_files
            )
        else:
            raise ValueError(f"Unknown method: {method}")
        
        # Success message
        _display_success_message(output_path, duration)
        
        # Cleanup temporary files
        if not keep_temp:
            import shutil
            console.print("\n[dim]🧹 Cleaning up temporary files...[/dim]")
            shutil.rmtree(config.temp_dir, ignore_errors=True)  # ← Direct
            console.print("[dim]✓ Temporary files removed[/dim]")
        else:
            console.print(
                f"\n[dim]📁 Temporary files kept in: {config.temp_dir}[/dim]"  # ← Direct
            )
        
        console.print()  # Empty line at end
        
    except KeyboardInterrupt:
        console.print("\n[yellow]⚠️  Cancelled by user[/yellow]")
        sys.exit(130)
    except ValueError as e:
        console.print(f"\n[bold red]❌ Configuration Error:[/bold red] {e}\n")
        if verbose:
            logger.exception("Configuration error details")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]❌ Error:[/bold red] {e}\n")
        if verbose:
            logger.exception("Detailed error information")
        else:
            console.print("[dim]Run with --verbose for more details[/dim]\n")
        sys.exit(1)


@cli.command()
@click.option(
    '--language', '-l',
    type=click.Choice(['fr', 'en', 'all'], case_sensitive=False),
    default='all',
    help='Filter by language'
)
@click.option(
    '--format',
    type=click.Choice(['table', 'list'], case_sensitive=False),
    default='table',
    help='Output format'
)
def voices(language: str, format: str):
    """List available voice presets.
    
    Display all available voice presets for different languages with their
    configuration details.
    
    \b
    Examples:
        # Show all voices
        mlops-video voices
        
        # Show only French voices
        mlops-video voices -l fr
        
        # List format
        mlops-video voices --format list
    """
    console.print("\n[bold]Available Voice Presets[/bold]\n")
    
    # Filter presets by language
    filtered_presets = {}
    for name, voice in VOICE_PRESETS.items():
        lang_code = voice.language_code.split('-')[0].lower()
        if language.lower() == 'all' or language.lower() == lang_code:
            filtered_presets[name] = voice
    
    if not filtered_presets:
        console.print(f"[yellow]No voices found for language: {language}[/yellow]\n")
        return
    
    if format.lower() == 'table':
        _display_voices_table(filtered_presets)
    else:
        _display_voices_list(filtered_presets)
    
    console.print(
        "\n[dim]Use with: mlops-video generate --voice <preset>[/dim]"
    )
    console.print(
        "[dim]Example: mlops-video generate file.pdf --voice en-us-female-1[/dim]\n"
    )


@cli.command()
@click.argument('input_file', type=click.Path(exists=True, path_type=Path))
@click.option(
    '--api-key',
    envvar='GOOGLE_API_KEY',
    help='Google Cloud API key to validate'
)
def validate(input_file: Path, api_key: Optional[str]):
    """Validate PDF file and configuration.
    
    Check if the PDF file is valid and the environment is properly configured
    for video generation.
    
    \b
    Examples:
        mlops-video validate presentation.pdf
        mlops-video validate presentation.pdf --api-key YOUR_KEY
    """
    console.print("\n[bold]🔍 Validating Configuration[/bold]\n")
    
    checks = []
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        # Check 1: PDF file exists
        task = progress.add_task("Checking PDF file...", total=None)
        try:
            if not input_file.exists():
                checks.append(("PDF file exists", False, f"File not found: {input_file}"))
            elif input_file.suffix.lower() != '.pdf':
                checks.append(("PDF file format", False, f"Not a PDF file: {input_file.suffix}"))
            else:
                checks.append(("PDF file exists", True, str(input_file)))
            progress.update(task, completed=True)
        except Exception as e:
            checks.append(("PDF file exists", False, str(e)))
            progress.update(task, completed=True)
        
        # Check 2: API key
        task = progress.add_task("Checking API key...", total=None)
        try:
            config = AppConfig.create(
                input_file=input_file,
                language=Language.FRENCH,
                api_key=api_key
            )
            checks.append(("API key configured", True, "Valid"))
            progress.update(task, completed=True)
        except ValueError as e:
            checks.append(("API key configured", False, str(e)))
            progress.update(task, completed=True)
        except Exception as e:
            checks.append(("API key configured", False, f"Error: {e}"))
            progress.update(task, completed=True)
        
        # Check 3: Dependencies
        task = progress.add_task("Checking dependencies...", total=None)
        deps_ok = True
        missing_deps = []
        
        try:
            import pypdfium2
        except ImportError:
            deps_ok = False
            missing_deps.append("pypdfium2")
        
        try:
            import moviepy
        except ImportError:
            deps_ok = False
            missing_deps.append("moviepy")
        
        try:
            import requests
        except ImportError:
            deps_ok = False
            missing_deps.append("requests")
        
        if deps_ok:
            checks.append(("Dependencies installed", True, "All required packages available"))
        else:
            checks.append(
                ("Dependencies installed", False, f"Missing: {', '.join(missing_deps)}")
            )
        progress.update(task, completed=True)
        
        # Check 4: Temp directory
        task = progress.add_task("Checking temp directory...", total=None)
        try:
            temp_dir = Path("temp_validation_test")
            temp_dir.mkdir(parents=True, exist_ok=True)
            test_file = temp_dir / "test.txt"
            test_file.write_text("test")
            test_file.unlink()
            temp_dir.rmdir()
            checks.append(("Temp directory writable", True, "Can create temporary files"))
        except Exception as e:
            checks.append(("Temp directory writable", False, str(e)))
        progress.update(task, completed=True)
    
    # Display results
    console.print()
    all_passed = True
    
    for check_name, passed, message in checks:
        if passed:
            console.print(f"[green]✓[/green] {check_name}")
            console.print(f"  [dim]{message}[/dim]")
        else:
            console.print(f"[red]✗[/red] {check_name}")
            console.print(f"  [red]{message}[/red]")
            all_passed = False
        console.print()
    
    if all_passed:
        console.print("[bold green]✅ All checks passed! Ready to generate videos.[/bold green]\n")
        sys.exit(0)
    else:
        console.print("[bold red]❌ Some checks failed. Please fix the issues above.[/bold red]\n")
        sys.exit(1)


@cli.command()
def config():
    """Show current configuration and environment variables.
    
    Display the current configuration including environment variables,
    default settings, and available options.
    """
    console.print("\n[bold]Current Configuration[/bold]\n")
    
    # Environment variables
    console.print("[bold cyan]Environment Variables:[/bold cyan]")
    import os
    
    env_vars = {
        "GOOGLE_API_KEY": os.getenv("GOOGLE_API_KEY", "[not set]"),
        "VOICE_NAME": os.getenv("VOICE_NAME", "[not set]"),
        "VOICE_SPEAKING_RATE": os.getenv("VOICE_SPEAKING_RATE", "[not set]"),
        "VIDEO_FPS": os.getenv("VIDEO_FPS", "[not set]"),
        "VIDEO_BITRATE": os.getenv("VIDEO_BITRATE", "[not set]"),
    }
    
    for key, value in env_vars.items():
        if value != "[not set]" and "API_KEY" in key:
            # Mask API key
            masked = f"{value[:10]}...{value[-4:]}" if len(value) > 14 else "***"
            console.print(f"  {key}: {masked}")
        else:
            console.print(f"  {key}: {value}")
    
    console.print()
    
    # Default settings
    console.print("[bold cyan]Default Settings:[/bold cyan]")
    console.print("  Language: French (fr)")
    console.print("  Voice: fr-FR-Neural2-B (French Male)")
    console.print("  Speaking Rate: 0.95")
    console.print("  Video FPS: 24")
    console.print("  Video Bitrate: 3000k")
    console.print("  Video Codec: libx264")
    console.print("  Audio Codec: aac")
    console.print("  Encoding Preset: medium")
    
    console.print()
    
    # Configuration file
    console.print("[bold cyan]Configuration File:[/bold cyan]")
    env_file = Path(".env")
    if env_file.exists():
        console.print(f"  ✓ Found: {env_file.absolute()}")
    else:
        console.print("  ✗ No .env file found")
        console.print("  [dim]Create .env file to store API key and settings[/dim]")
    
    console.print()


def _display_config_summary(config: AppConfig, method: str) -> None:
    """Display configuration summary."""
    summary = config.model_dump_summary()
    
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="white")
    
    table.add_row("Input", str(summary['input']))
    table.add_row("Output", str(summary['output']))
    table.add_row("Language", summary['language'].upper())
    table.add_row("Voice", summary['voice'])
    table.add_row("Method", method.capitalize())
    table.add_row("Temp Dir", str(summary['temp_dir']))
    
    console.print(table)


def _display_success_message(output_path: Path, duration: float) -> None:
    """Display success message with video details."""
    file_size = output_path.stat().st_size / (1024 * 1024)
    minutes = int(duration // 60)
    seconds = int(duration % 60)
    
    console.print(f"\n[bold green]{'=' * 70}[/bold green]")
    console.print("[bold green]✅ VIDEO GENERATED SUCCESSFULLY![/bold green]")
    console.print(f"[bold green]{'=' * 70}[/bold green]\n")
    
    console.print(f"[green]📹 Video:[/green] {output_path}")
    console.print(f"[green]💾 Size:[/green]  {file_size:.1f} MB")
    console.print(f"[green]⏱️  Duration:[/green] {minutes}m {seconds}s")


def _display_voices_table(presets: dict) -> None:
    """Display voices in table format."""
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Preset", style="cyan", no_wrap=True)
    table.add_column("Language", style="green")
    table.add_column("Voice Name", style="yellow")
    table.add_column("Gender", style="blue")
    table.add_column("Rate", style="white")
    
    for preset_name, voice_config in sorted(presets.items()):
        table.add_row(
            preset_name,
            voice_config["voice_language_code"],
            voice_config["voice_name"],
            voice_config["voice_gender"].value,
            f"{voice_config['speaking_rate']:.2f}"
        )
    
    console.print(table)


def _display_voices_list(presets: dict) -> None:
    """Display voices in list format."""
    for preset_name, voice_config in sorted(presets.items()):
        console.print(f"[cyan]{preset_name}[/cyan]")
        console.print(f"  Language: {voice_config['voice_language_code']}")
        console.print(f"  Voice: {voice_config['voice_name']}")
        console.print(f"  Gender: {voice_config['voice_gender'].value}")
        console.print(f"  Speaking Rate: {voice_config['speaking_rate']:.2f}")
        console.print()


def main():
    """Main entry point for the CLI."""
    cli()


if __name__ == '__main__':
    main()