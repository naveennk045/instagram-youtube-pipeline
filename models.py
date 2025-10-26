from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from database import Base


class VideoStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    POSTED = "posted"
    FAILED = "failed"


class YoutubeChannel(Base):
    __tablename__ = "youtube_channel"
    id = Column(Integer, primary_key=True, index=True)
    channel_url = Column(String, unique=True, not_null=True)
    channel_id = Column(String, unique=True, not_null=True)
    username = Column(String, not_null=True)
    last_checked = Column(DateTime(timezone=True), default=func.now())

    videos = relationship("Video", back_populates="channel")


class Video(Base):
    __tablename__ = "video"
    id = Column(Integer, primary_key=True, index=True)
    channel_id = Column(Integer, ForeignKey("youtube_channel.id"))

    youtube_video_id = Column(String, unique=True, not_null=True, index=True)
    title = Column(String)
    description = Column(String)
    youtube_url = Column(String, not_null=True)

    status = Column(Enum(VideoStatus), default=VideoStatus.PENDING, not_null=True)
    discovered_at = Column(DateTime(timezone=True), server_default=func.now())
    posted_at = Column(DateTime(timezone=True), nullable=True)

    channel = relationship("YoutubeChannel", back_populates="videos")
    logs = relationship("PostLog", back_populates="video")


class PostLog(Base):
    __tablename__ = "post_log"
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("video.id"))

    platform = Column(String)  # 'Facebook' or 'Instagram'
    status = Column(String)  # 'success' or 'failed'
    message = Column(String)  # Error message or success ID
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    video = relationship("Video", back_populates="logs")