import subprocess
from rich.console import Console
import settings # Import static settings

console = Console()

def run_ffmpeg_command(command: list, error_message: str):
    """Helper to run an ffmpeg command and handle errors."""
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        console.print(f"[red]{error_message}[/red]")
        console.print(f"FFmpeg Error: {e.stderr}")
        raise
    except FileNotFoundError:
        console.print(f"[red]Error: 'ffmpeg' not found.[/red] Please ensure ffmpeg is installed and in your system's PATH.")
        console.print(f"Or, set the 'FFMPEG_PATH' in your settings.py")
        raise


def overlay_green_screen(input_path, overlay_path, output_path, start_time, end_time):
    """Applies a green screen video overlay."""
    console.print(f"  Applying green screen: {overlay_path}")
    command = [
        settings.FFMPEG_PATH,
        '-i', input_path,
        '-i', overlay_path,
        '-filter_complex',
        f"[1:v]colorkey=0x00FF00:0.3:0.2[ckout];"
        f"[0:v][ckout]overlay=x=(main_w-overlay_w)/2:y=(main_h-overlay_h)/2:enable='between(t,{start_time},{end_time})'[outv]",
        '-map', '[outv]',
        '-map', '0:a?',
        '-c:a', 'copy',
        '-y', output_path
    ]
    run_ffmpeg_command(command, "Failed to apply green screen overlay.")

def overlay_image_on_video(input_path, image_path, output_path, start_time, end_time, x, y, width_ratio, height_ratio):
    """Applies a PNG/image overlay with scaling."""
    console.print(f"  Applying PNG overlay: {image_path}")
    command = [
        settings.FFMPEG_PATH,
        '-i', input_path,
        '-i', image_path,
        '-filter_complex',
        f"[1:v]scale=iw*{width_ratio}:ih*{height_ratio}[img];"
        f"[0:v][img]overlay={x}:{y}:enable='between(t,{start_time},{end_time})'[outv]",
        '-map', '[outv]',
        '-map', '0:a?',
        '-c:a', 'copy',
        '-y', output_path
    ]
    run_ffmpeg_command(command, "Failed to apply image overlay.")

def overlay_gif_on_video(input_path, gif_path, output_path, start_time, end_time, x, y, width_ratio, height_ratio):
    """Applies an animated GIF overlay with scaling."""
    console.print(f"  Applying GIF overlay: {gif_path}")
    command = [
        settings.FFMPEG_PATH,
        '-i', input_path,
        '-ignore_loop', '0',  # Ensure GIF loops
        '-i', gif_path,
        '-filter_complex',
        f"[1:v]scale=iw*{width_ratio}:ih*{height_ratio}[gif];"
        f"[0:v][gif]overlay={x}:{y}:enable='between(t,{start_time},{end_time})':shortest=1[outv]",
        '-map', '[outv]',
        '-map', '0:a?',
        '-c:a', 'copy',
        '-y', output_path
    ]
    run_ffmpeg_command(command, "Failed to apply GIF overlay.")