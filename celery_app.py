from celery import Celery
from celery.schedules import crontab
import settings

# Initialize Celery
celery = Celery(
    __name__,
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

celery.conf.timezone = str(settings.TIMEZONE)

# Configure Celery Beat (The Scheduler)
celery.conf.beat_schedule = {
    # Job 1: Check for new videos
    'check-for-new-videos-every-15-mins': {
        'task': 'tasks.check_for_new_videos_task',
        'schedule': settings.CHECK_INTERVAL_SECONDS,
    },

    # Job 2: Post from backlog at specific times
    'post-from-backlog-at-10am': {
        'task': 'tasks.post_from_backlog_task',
        'schedule': crontab(hour='10', minute='0'),
    },
    'post-from-backlog-at-2pm': {
        'task': 'tasks.post_from_backlog_task',
        'schedule': crontab(hour='14', minute='0'),
    },
    'post-from-backlog-at-6pm': {
        'task': 'tasks.post_from_backlog_task',
        'schedule': crontab(hour='18', minute='0'),
    },
}

celery.autodiscover_tasks(['tasks'])    