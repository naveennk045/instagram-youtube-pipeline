import os
import subprocess
import yt_dlp
from rich.console import Console
import settings
from utils import get_green_screen_data, get_png_data, get_gif_data
from video_overlays import overlay_green_screen, overlay_image_on_video, overlay_gif_on_video

console = Console()


def reencode_video(input_path: str, output_path: str):
    """Re-encodes video to a standard, streamable MP4."""
    console.print(f"  Re-encoding video to {output_path}...")
    command = [
        settings.FFMPEG_PATH,
        '-i', input_path,
        '-c:v', 'libx264',
        '-c:a', 'aac',
        '-b:a', '128k',
        '-movflags', '+faststart',
        '-y',
        output_path
    ]
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        console.print(f"[red]Failed to re-encode video.[/red]")
        console.print(f"FFmpeg Error: {e.stderr}")
        raise
    except FileNotFoundError:
        console.print(f"[red]Error: 'ffmpeg' not found.[/red] Please ensure ffmpeg is installed.")
        console.print(f"Or, set the 'FFMPEG_PATH' in your settings.py")
        raise


def download_youtube_video(url: str, save_path: str, filename: str, cookies_path='cookies.txt', proxy_url=None) -> str:
    """Downloads and processes a YouTube video, returning the final file path."""
    console.print(f"Starting download for {url}")
    os.makedirs(save_path, exist_ok=True)

    ydl_opts = {
        'outtmpl': f'{save_path}/{filename}.%(ext)s',
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best',
        'cookiefile': cookies_path,
        'merge_output_format': 'mp4',
        'postprocessors': [{
            'key': 'FFmpegVideoConvertor',
            'preferedformat': 'mp4',
        }],
    }

    if proxy_url:
        ydl_opts['proxy'] = proxy_url

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    downloaded_path = f"{save_path}/{filename}.mp4"
    final_path = f'{save_path}/{filename}_processed.mp4'

    # 1. Re-encode
    reencode_video(downloaded_path, final_path)
    os.remove(downloaded_path)  # Clean up original download

    # 2. Apply Green Screen Overlays
    if settings.DO_GREEN_SCREEN:
        console.print("Applying green screen overlay(s)...")
        for i, green_screen in enumerate(get_green_screen_data()):
            output_path = f'{save_path}/{filename}_green_{i}.mp4'
            overlay_green_screen(final_path, green_screen.path, output_path, green_screen.start_time,
                                 green_screen.end_time)
            os.remove(final_path)  # Clean up previous step
            final_path = output_path

    # 3. Apply PNG Overlays
    if settings.DO_PNG_OVERLAY:
        console.print("Applying PNG overlay(s)...")
        for i, png in enumerate(get_png_data()):
            output_path = f'{save_path}/{filename}_png_{i}.mp4'
            overlay_image_on_video(final_path, png.path, output_path, png.start_time, png.end_time, png.x, png.y,
                                   png.width / 100, png.height / 100)
            os.remove(final_path)  # Clean up previous step
            final_path = output_path

    # 4. Apply GIF Overlays
    if settings.DO_GIF_OVERLAY:
        console.print("Applying GIF overlay(s)...")
        for i, gif in enumerate(get_gif_data()):
            output_path = f'{save_path}/{filename}_gif_{i}.mp4'
            overlay_gif_on_video(final_path, gif.path, output_path, gif.start_time, gif.end_time, gif.x, gif.y,
                                 gif.width / 100, gif.height / 100)
            os.remove(final_path)  # Clean up previous step
            final_path = output_path

    console.print(f"[green]Video processing complete:[/green] {final_path}")

    # *** CHANGE ***
    # We NO LONGER remove the final_path. We return it.
    # The calling task (process_and_post_video) is responsible for cleanup.
    return final_path