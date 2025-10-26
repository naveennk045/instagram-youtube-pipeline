import re
import pandas as pd
import yt_dlp
from datetime import datetime
from dataclasses import dataclass
from rich.console import Console
import settings

console = Console()
IST = settings.TIMEZONE

# --- NEW Time Helper ---
def now_ist():
    """Returns the current time in the app's timezone."""
    return datetime.now(IST)

# --- Dataclasses (Kept) ---
@dataclass
class Media:
    path: str
    width: int
    height: int
    start_time: int
    end_time: int
    x: int
    y: int

@dataclass
class GreenScreen:
    path: str
    start_time: int
    end_time: int

# --- Text Helpers (Kept) ---
def replace_links(description: str) -> str:
    """Filter link in the description to custom link."""
    description = re.sub(r'https?://(?:www\.)?youtube\.com\S*|https?://youtu\.be\S*', settings.YOUTUBE_CUSTOM_LINK, description, flags=re.IGNORECASE)
    description = re.sub(r'https?://(?:www\.)?t\.me\S*|https?://telegram\.me\S*', settings.TELEGRAM_CUSTOM_LINK, description, flags=re.IGNORECASE)
    description = re.sub(r'(?!(?:https?://(?:www\.)?youtube\.com\S*|https?://youtu\.be\S*|https?://(?:www\.)?t\.me\S*|https?://telegram\.me\S*))https?://\S+', settings.GENERIC_CUSTOM_LINK, description, flags=re.IGNORECASE)
    return description

def replace_words(text: str) -> str:
    """Replace words with their replacements."""
    for word, replacement in settings.REPLACEMENTS.items():
        text = text.replace(word, replacement)
    return text

def edit_caption(caption: str) -> str:
    """Edit caption with before, after, replacements, and hashtags."""
    caption = f"{settings.CAPTION_BEFORE} {caption} {settings.CAPTION_AFTER}"
    caption = replace_words(caption)
    caption = f"{replace_links(caption)} ..... {settings.HASHTAG}"
    return caption

def remove_hashtags(text: str) -> str:
    """Remove all hashtags from the given text."""
    text_without_hashtags = re.sub(r'#\w+', '', text)
    return text_without_hashtags.strip()

# --- Data Loaders (Kept) ---
def get_gif_data() -> list[Media]:
    try:
        df = pd.read_csv('data/gif.csv')
        return [Media(**row) for _, row in df.iterrows()]
    except FileNotFoundError:
        console.print("[yellow]Warning: data/gif.csv not found. Skipping GIF overlays.[/yellow]")
        return []

def get_png_data() -> list[Media]:
    try:
        df = pd.read_csv('data/png.csv')
        return [Media(**row) for _, row in df.iterrows()]
    except FileNotFoundError:
        console.print("[yellow]Warning: data/png.csv not found. Skipping PNG overlays.[/yellow]")
        return []

def get_green_screen_data() -> list[GreenScreen]:
    try:
        df = pd.read_csv('data/green_screen.csv')
        return [GreenScreen(**row) for _, row in df.iterrows()]
    except FileNotFoundError:
        console.print("[yellow]Warning: data/green_screen.csv not found. Skipping green screen overlays.[/yellow]")
        return []

# --- YouTube Helper (Kept) ---
def is_short(url: str) -> bool:
    """Checks if a video is vertically oriented (a Short)."""
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            width = info.get('width', 0)
            height = info.get('height', 0)
            return height > width
    except Exception as e:
        console.print(f"[red]Error checking if video is Short:[/red] {e}")
        return False

# --- All file/state helpers have been removed ---