import os
import requests
import time
from rich.console import Console
import settings
import utils

console = Console()


# --- Catbox Uploader (Placeholder, Kept) ---
def upload_to_catbox(media_path: str) -> str:
    """Uploads a file to catbox.moe and returns the URL."""
    try:
        # from catbox import upload_to_catbox as actual_upload
        # return actual_upload(media_path)

        # Placeholder implementation:
        console.print(f"  Uploading {media_path} to Catbox...")
        time.sleep(2)  # Simulate upload time
        console.print("[yellow]Using placeholder Catbox upload.[/yellow]")
        return f"https://files.catbox.moe/{os.path.basename(media_path)}"
    except ImportError:
        console.print("[red]Catbox module not found. Please create 'catbox.py'[/red]")
        raise
    except Exception as e:
        console.print(f"[red]Catbox upload failed: {e}[/red]")
        raise


# --- Instagram Poster (Updated) ---
def post_media_to_instagram(media_path: str, caption: str) -> dict:
    """Posts a video to Instagram as a Reel. Returns log dict."""
    console.print("Posting to Instagram...")

    try:
        # 1. Get public URL from Catbox
        video_url = upload_to_catbox(media_path)
        console.print(f"  Got Catbox URL: {video_url}")

        # 2. Create media container
        media_creation_url = f'https://graph.facebook.com/v17.0/{settings.INSTAGRAM_ACCOUNT_ID}/media'
        media_params = {
            'media_type': "REELS",
            "video_url": video_url,
            'caption': utils.remove_hashtags(caption),  # Insta uses different caption
            'access_token': settings.FACEBOOK_ACCESS_TOKEN
        }
        media_response = requests.post(media_creation_url, data=media_params)
        media_json = media_response.json()
        media_id = media_json.get('id')

        if not media_id:
            console.print(f"[red]Instagram media creation failed:[/red] {media_json}")
            return {"status": "failed", "message": f"Media creation failed: {media_json}"}

        console.print(f"  Media container created: {media_id}. Waiting for processing...")
        # 3. Wait for media to be ready
        time.sleep(150)  # Static wait. TODO: Implement polling for status.

        # 4. Publish media
        publish_url = f'https://graph.facebook.com/v17.0/{settings.INSTAGRAM_ACCOUNT_ID}/media_publish'
        publish_params = {
            'creation_id': media_id,
            'access_token': settings.FACEBOOK_ACCESS_TOKEN
        }
        publish_response = requests.post(publish_url, data=publish_params)

        if publish_response.status_code == 200:
            console.print("[green]Video posted to Instagram successfully![/green]")
            return {"status": "success", "message": f"Posted with creation_id: {media_id}"}
        else:
            publish_json = publish_response.json()
            console.print(f"[red]Error posting to Instagram:[/red] {publish_json}")
            return {"status": "failed", "message": f"Publish failed: {publish_json}"}

    except Exception as e:
        console.print(f"[red]An error occurred during Instagram post: {e}[/red]")
        return {"status": "failed", "message": str(e)}


# --- Facebook Poster (Updated) ---
def post_video_to_facebook(media_path: str, caption: str) -> dict:
    """Posts a video to a Facebook Page. Returns log dict."""
    console.print("Posting to Facebook...")
    url = f'https://graph.facebook.com/{settings.FACEBOOK_ACCOUNT_ID}/videos'

    try:
        with open(media_path, 'rb') as media_file:
            payload = {
                'description': caption,
                'access_token': settings.FACEBOOK_ACCESS_TOKEN,
            }
            files = {'source': media_file}

            response = requests.post(url, data=payload, files=files)
            response_json = response.json()

            if response.status_code == 200 and response_json.get("id"):
                console.print("[green]Video posted to Facebook successfully![/green]")
                return {"status": "success", "message": f"Posted with ID: {response_json.get('id')}"}
            else:
                console.print(f"[red]Error posting to Facebook:[/red] {response_json}")
                return {"status": "failed", "message": str(response_json)}

    except Exception as e:
        console.print(f"[red]An error occurred during Facebook post: {e}[/red]")
        return {"status": "failed", "message": str(e)}

