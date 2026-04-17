"""ASGI config for walters project.

Supports both HTTP (Django) and WebSocket (Channels) protocols.
"""

import os
import sys
from pathlib import Path

from channels.routing import ProtocolTypeRouter
from channels.routing import URLRouter
from django.core.asgi import get_asgi_application

# This allows easy placement of apps within the interior walters directory.
BASE_DIR = Path(__file__).resolve(strict=True).parent.parent
sys.path.append(str(BASE_DIR / "walters"))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

django_asgi_app = get_asgi_application()

# Import websocket routes after django setup
from walters.orders.routing import websocket_urlpatterns  # noqa: E402
from walters.orders.middleware import TokenAuthMiddlewareStack  # noqa: E402

application = ProtocolTypeRouter(
    {
        "http": django_asgi_app,
        "websocket": TokenAuthMiddlewareStack(URLRouter(websocket_urlpatterns)),
    },
)
