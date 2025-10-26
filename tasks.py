from celery import shared_task
from sqlalchemy.orm import Session
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from rich.console import Console

import settings
from database import SessionLocal
from models import YoutubeChannel, Video, VideoStatus, PostLog
import utils
import video_processor
import social_poster

console = Console()


def get_db():
    """Helper to get a DB session for Celery tasks."""
    return SessionLocal()


def get_youtube_service():
    """Helper to build the YouTube service."""
    try:
        service = build('youtube', 'v3', developerKey=settings.YOUTUBE_API_KEY)
        return service
    except HttpError as e:
        console.print(f"[red]Failed to build YouTube service: {e}[/red]")
        return None


# --- TASK 1: The Main Posting Task ---
@shared_task(bind=True, max_retries=3, default_retry_delay=300)
def process_and_post_video(self, video_id: int):
    """Downloads, processes, and posts a single video."""
    db = get_db()
    video = db.query(Video).get(video_id)
    if not video:
        console.print(f"[red]Task failed: No video found with ID {video_id}[/red]")
        return

    console.print(f"Processing post for: {video.title}")
    video.status = VideoStatus.PROCESSING
    db.commit()

    try:
        # 1. Download and process video
        final_video_path = video_processor.download_youtube_video(
            url=video.youtube_url,
            save_path="videos",
            filename=video.youtube_video_id
        )

        # 2. Create final caption
        base_caption = f"{video.title} {video.description}"
        final_caption = utils.edit_caption(base_caption)

        # 3. Post to platforms
        if settings.POST_TO_FACEBOOK:
            log_msg = social_poster.post_video_to_facebook(final_video_path, final_caption)
            db.add(PostLog(video_id=video.id, platform="Facebook", **log_msg))

        if settings.POST_TO_INSTAGRAM:
            log_msg = social_poster.post_media_to_instagram(final_video_path, final_caption)
            db.add(PostLog(video_id=video.id, platform="Instagram", **log_msg))

        video.status = VideoStatus.POSTED
        video.posted_at = utils.now_ist()
        console.print(f"[green]Successfully posted: {video.title}[/green]")

    except Exception as e:
        console.print(f"[red]FAILED to process {video.title}: {e}[/red]")
        video.status = VideoStatus.FAILED
        db.add(PostLog(video_id=video.id, platform="System", status="failed", message=str(e)))
        self.retry(exc=e)
    finally:
        db.commit()
        db.close()
        # 4. Clean up (This is now in social_poster)


# --- TASK 2: Check for New Videos (Scheduled Job) ---
@shared_task
def check_for_new_videos_task():
    """Checks YouTube for new posts and dispatches posting tasks."""
    db = get_db()
    youtube = get_youtube_service()
    if not youtube: return

    channel = db.query(YoutubeChannel).filter_by(username=settings.CHANNEL_USERNAME).first()
    if not channel:
        console.print("[yellow]Channel not found in DB. Use API to add it first.[/yellow]")
        db.close()
        return

    console.print(f"Checking for new posts on {channel.username}...")

    # Get all video IDs we already know about
    existing_ids = {v.youtube_video_id for v in channel.videos}

    try:
        request = youtube.search().list(
            part="snippet",
            channelId=channel.channel_id,
            type="video",
            videoDuration="short",
            maxResults=5,  # Check the 5 latest
            order='date'
        )
        response = request.execute()

        for item in response.get('items', []):
            video_id = item['id']['videoId']
            if video_id not in existing_ids:
                if not utils.is_short(f"https://www.youtube.com/watch?v={video_id}"):
                    continue

                console.print(f"[green]New video found![/green] {item['snippet']['title']}")
                # Add to DB
                new_video = Video(
                    channel_id=channel.id,
                    youtube_video_id=video_id,
                    title=item['snippet']['title'],
                    description=item['snippet']['description'].strip(),
                    youtube_url=f"https://www.youtube.com/shorts/{video_id}",
                    status=VideoStatus.PENDING
                )
                db.add(new_video)
                db.commit()
                db.refresh(new_video)

                # Dispatch the task to post it
                process_and_post_video.delay(new_video.id)

    except Exception as e:
        console.print(f"[red]Error checking for new videos: {e}[/red]")
    finally:
        channel.last_checked = utils.now_ist()
        db.commit()
        db.close()


# --- TASK 3: Post from Backlog (Scheduled Job) ---
@shared_task
def post_from_backlog_task():
    """Finds one 'pending' video and posts it."""
    db = get_db()
    console.print("Checking backlog for scheduled post...")

    video_to_post = db.query(Video).filter(
        Video.status == VideoStatus.PENDING
    ).order_by(Video.discovered_at.asc()).first()  # Get oldest pending

    if video_to_post:
        console.print(f"Found backlog video to post: {video_to_post.title}")
        # Dispatch the task
        process_and_post_video.delay(video_to_post.id)
    else:
        console.print("Backlog is empty. No scheduled posts to make.")

    db.close()


# --- TASK 4: Backfill All Content (Manual Job) ---
@shared_task
def backfill_all_content_task():
    """Scans the entire channel and fills the backlog with pending videos."""
    db = get_db()
    youtube = get_youtube_service()
    if not youtube: return

    channel = db.query(YoutubeChannel).filter_by(username=settings.CHANNEL_USERNAME).first()
    if not channel:
        console.print("[red]Channel not found in DB. Add it via the API first.[/red]")
        db.close()
        return

    console.print(f"Starting FULL BACKFILL for {channel.username}...")
    existing_ids = {v.youtube_video_id for v in channel.videos}
    page_token = None
    videos_found = 0

    while True:
        try:
            request = youtube.search().list(
                part="snippet",
                channelId=channel.channel_id,
                type="video",
                videoDuration="short",
                maxResults=50,
                order='date',
                pageToken=page_token
            )
            response = request.execute()

            for item in response.get('items', []):
                video_id = item['id']['videoId']
                if video_id not in existing_ids:
                    if not utils.is_short(f"https://www.youtube.com/watch?v={video_id}"):
                        continue

                    new_video = Video(
                        channel_id=channel.id,
                        youtube_video_id=video_id,
                        title=item['snippet']['title'],
                        description=item['snippet']['description'].strip(),
                        youtube_url=f"https://www.youtube.com/shorts/{video_id}",
                        status=VideoStatus.PENDING
                    )
                    db.add(new_video)
                    existing_ids.add(video_id)  # Add to set to prevent duplicates in this run
                    videos_found += 1

            page_token = response.get('nextPageToken')
            if not page_token:
                break  # All pages processed

        except Exception as e:
            console.print(f"[red]Error during backfill API call: {e}[/red]")
            break

    db.commit()
    db.close()
    console.print(f"[green]Backfill complete. Found and saved {videos_found} new videos.[/green]")