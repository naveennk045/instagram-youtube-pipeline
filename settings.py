import pytz

# --- 1. YouTube API & Channel ---
YOUTUBE_API_KEY = "YOUR_API_KEY_GOES_HERE"
CHANNEL_URL = "@MrBeast"

# --- 2. Database & Broker URLs ---
# These match your docker-compose.yml
DATABASE_URL = "postgresql://myuser:mypassword@localhost:5432/yt_bot"
CELERY_BROKER_URL = "redis://localhost:6379/0"
CELERY_RESULT_BACKEND = "redis://localhost:6379/1"

# --- 3. Platform Posting ---
POST_TO_FACEBOOK = True
POST_TO_INSTAGRAM = True
FACEBOOK_ACCOUNT_ID = "YOUR_FACEBOOK_PAGE_ID"
INSTAGRAM_ACCOUNT_ID = "YOUR_INSTAGRAM_ACCOUNT_ID"
FACEBOOK_ACCESS_TOKEN = "YOUR_FACEBOOK_ACCESS_TOKEN"

# --- 4. Caption & Link Customization (Unchanged) ---
YOUTUBE_CUSTOM_LINK = "https://your-youtube-link.com"
TELEGRAM_CUSTOM_LINK = "https://t.me/your-telegram"
GENERIC_CUSTOM_LINK = "https://your-generic-link.com"
CAPTION_BEFORE = "Check this out!"
CAPTION_AFTER = "Follow for more!"
HASHTAG = "#shorts #viral #fyp"
REPLACEMENTS = {"subscribe": "follow", "my channel": "my page"}

# --- 5. Schedule (for Celery Beat) ---
# How often to check for new videos (in seconds)
CHECK_INTERVAL_SECONDS = 900  # 15 minutes

# Times to post from the backlog (in 24-hour format)
POST_TIMES = ["10:00", "14:00", "18:00"]
TIMEZONE = pytz.timezone('Asia/Kolkata')

# --- 6. File Paths & Misc (Unchanged) ---
FFMPEG_PATH = "ffmpeg"
DO_GREEN_SCREEN = True
DO_PNG_OVERLAY = True
DO_GIF_OVERLAY = True

# --- 7. Derived Settings (Do Not Change) ---
CHANNEL_USERNAME = CHANNEL_URL.split("@")[-1]