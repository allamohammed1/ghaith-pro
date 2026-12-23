import hashlib
import secrets
from datetime import timedelta
from django.utils import timezone
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from .models import AccessToken

LIFETIME = timedelta(hours=8)

def _digest(key):
    return hashlib.sha256(key.encode()).hexdigest()

def issue(user):
    AccessToken.objects.filter(user=user, expires__lte=timezone.now()).delete()
    key = secrets.token_urlsafe(32)
    AccessToken.objects.create(user=user, digest=_digest(key), expires=timezone.now() + LIFETIME)
    return key

class ExpiringTokenAuthentication(BaseAuthentication):
    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts or parts[0].lower() != b"token":
            return None
        if len(parts) != 2:
            raise AuthenticationFailed("invalid token header")
        token = AccessToken.objects.select_related("user").filter(
            digest=_digest(parts[1].decode("latin-1")), expires__gt=timezone.now()).first()
        if token is None or not token.user.is_active:
            raise AuthenticationFailed("invalid or expired token")
        return token.user, token

    def authenticate_header(self, request):
        return "Token"
