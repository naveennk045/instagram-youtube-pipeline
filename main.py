from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from rich.console import Console

import settings
import models
from database import engine, get_db_session
from tasks import backfill_all_content_task, process_and_post_video
from models import Video, VideoStatus, YoutubeChannel
from googleapiclient.discovery import build

app = FastAPI(title="YouTube Automation Bot")
console = Console()


@app.on_event("startup")
def on_startup():
    """Create all database tables on startup."""
    console.print("[cyan]Creating database tables...[/cyan]")
    models.Base.metadata.create_all(bind=engine)
    console.print("[green]Database ready.[/green]")


@app.post("/setup-channel", summary="Initialize or update your channel")
def setup_channel(db: Session = Depends(get_db_session)):
    """
    Reads the channel URL from settings.py, finds its ID,
    and saves it to the database.
    """
    try:
        service = build('youtube', 'v3', developerKey=settings.YOUTUBE_API_KEY)
        request = service.search().list(
            q=settings.CHANNEL_USERNAME, type='channel', part='id', maxResults=1
        )
        response = request.execute()
        channel_id = response['items'][0]['id']['channelId']
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get Channel ID: {e}")

    channel = db.query(YoutubeChannel).filter_by(username=settings.CHANNEL_USERNAME).first()
    if channel:
        channel.channel_id = channel_id
        channel.channel_url = settings.CHANNEL_URL
        msg = "Channel updated"
    else:
        channel = YoutubeChannel(
            channel_url=settings.CHANNEL_URL,
            channel_id=channel_id,
            username=settings.CHANNEL_USERNAME
        )
        db.add(channel)
        msg = "Channel created"

    db.commit()
    return {"message": msg, "channel_id": channel_id, "username": settings.CHANNEL_USERNAME}


@app.post("/trigger/backfill-all", summary="Run 'Get All Content'")
def trigger_backfill():
    """
    Triggers a Celery task to scan the entire channel
    and fill the backlog with 'pending' videos.
    (This replaces Option 1)
    """
    task = backfill_all_content_task.delay()
    return {"message": "Backfill task started. This may take a long time.", "task_id": task.id}


@app.post("/trigger/post-latest/{count}", summary="Run 'Get Latest X Shorts'")
def trigger_post_latest(count: int, db: Session = Depends(get_db_session)):
    """
    Finds the latest X videos from the DB that are 'pending'
    and posts them immediately.
    (This replaces Option 2)
    """
    if count <= 0:
        raise HTTPException(status_code=400, detail="Count must be greater than 0")

    videos = db.query(Video).filter(
        Video.status == VideoStatus.PENDING
    ).order_by(Video.discovered_at.desc()).limit(count).all()

    if not videos:
        return {"message": "No new 'pending' videos found to post."}

    task_ids = []
    for video in videos:
        task = process_and_post_video.delay(video.id)
        task_ids.append(task.id)

    return {"message": f"Dispatched {len(videos)} videos for immediate posting.", "task_ids": task_ids}


@app.get("/status/pending", summary="See pending videos")
def get_pending_videos(db: Session = Depends(get_db_session)):
    """Shows the next 10 videos in the 'pending' backlog."""
    videos = db.query(Video.title, Video.discovered_at).filter(
        Video.status == VideoStatus.PENDING
    ).order_by(Video.discovered_at.asc()).limit(10).all()
    return videos


@app.get("/status/posted", summary="See posted videos")
def get_posted_videos(db: Session = Depends(get_db_session)):
    """Shows the last 10 videos that were 'posted'."""
    videos = db.query(Video.title, Video.posted_at).filter(
        Video.status == VideoStatus.POSTED
    ).order_by(Video.posted_at.desc()).limit(10).all()
    return videos