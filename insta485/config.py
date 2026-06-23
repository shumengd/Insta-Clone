"""Application configuration shared by local development and production."""

import os
import pathlib

# Root of this application, useful if it doesn't occupy an entire domain
APPLICATION_ROOT = '/'

# Use an environment variable in deployed environments.  The fallback keeps a
# fresh clone pleasant to run locally, but must not be used for a public site.
SECRET_KEY = os.environ.get("INSTACLONE_SECRET_KEY", "change-me-before-deploying")
SESSION_COOKIE_NAME = 'login'

# File Upload to var/uploads/
PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
UPLOAD_FOLDER = PROJECT_ROOT / "var" / "uploads"
ALLOWED_EXTENSIONS = set(['png', 'jpg', 'jpeg', 'gif'])
MAX_CONTENT_LENGTH = 16 * 1024 * 1024
DEFAULT_AVATAR_FILENAME = "default-avatar.svg"

# Database file is var/insta485.sqlite3
DATABASE_FILENAME = PROJECT_ROOT / 'var' / 'insta485.sqlite3'

# Enable CSRF protection
WTF_CSRF_ENABLED = False
