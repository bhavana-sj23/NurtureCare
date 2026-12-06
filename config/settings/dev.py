"""Development settings for NurtureCare."""

from .base import *  # noqa: F401, F403

DEBUG = True

ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if h.strip()
]
