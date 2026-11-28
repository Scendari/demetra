"""Défenses d'un site ouvert à Internet : en-têtes de sécurité, journal des connexions ratées, frein des
demandes anonymes.

- Les en-têtes : une politique de contenu (CSP) qui n'autorise que les ressources du site lui-même, et une
  politique des fonctions du navigateur (caméra, micro…) qui les coupe toutes. Le seul script écrit dans une
  page (le choix du thème, avant l'affichage) est autorisé par son empreinte, calculée ici une fois.
- Le journal : chaque connexion ratée, avec le nom tenté et l'adresse du client (jamais le mot de passe).
- Le frein : au plus `limit` demandes par heure et par adresse pour une route sans authentification.

L'adresse du client se lit comme allauth la lit : derrière le frontal, dans X-Forwarded-For
(`ALLAUTH_TRUSTED_PROXY_COUNT`), sinon l'adresse de la connexion.
"""

from __future__ import annotations

import base64
import hashlib
import logging
import re
from pathlib import Path

from allauth.core.internal.httpkit import get_client_ip
from django.conf import settings
from django.contrib.auth.signals import user_login_failed
from django.core.cache import cache
from django.dispatch import receiver

log = logging.getLogger("demetra.securite")

PERMISSIONS = (
    "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), "
    "payment=(), usb=(), interest-cohort=()"
)


def _inline_script_hash() -> str:
    """L'empreinte du script écrit dans le gabarit de base, pour que la CSP l'autorise et lui seul."""
    base = Path(settings.BASE_DIR) / "templates" / "base.html"
    found = re.search(r"<script>(.*?)</script>", base.read_text(encoding="utf-8"), flags=re.DOTALL)
    if not found:
        return ""
    digest = hashlib.sha256(found.group(1).encode("utf-8")).digest()
    return f"'sha256-{base64.b64encode(digest).decode()}'"


def content_policy() -> str:
    script = " ".join(filter(None, ["'self'", _inline_script_hash()]))
    return "; ".join(
        [
            "default-src 'self'",
            f"script-src {script}",
            # Les schémas posent leurs couleurs et positions en attributs style : ils restent permis.
            "style-src 'self' 'unsafe-inline'",
            "img-src 'self' data:",
            "font-src 'self'",
            "connect-src 'self'",
            "object-src 'none'",
            "base-uri 'self'",
            "frame-ancestors 'none'",
        ]
    )


class SecurityHeadersMiddleware:
    """Pose la CSP et la politique des fonctions du navigateur sur chaque réponse qui n'en a pas."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.policy = content_policy()

    def __call__(self, request):
        response = self.get_response(request)
        response.headers.setdefault("Content-Security-Policy", self.policy)
        response.headers.setdefault("Permissions-Policy", PERMISSIONS)
        return response


def client_ip(request) -> str:
    try:
        return get_client_ip(request) or "inconnue"
    except Exception:  # un en-tête mal formé ne doit pas empêcher de répondre
        return "inconnue"


@receiver(user_login_failed)
def log_failed_login(sender, credentials, request=None, **kwargs):
    """Une connexion ratée, dans le journal du serveur : le nom tenté et l'adresse, jamais le mot de passe."""
    name = str(credentials.get("username") or credentials.get("email") or "")[:80]
    where = client_ip(request) if request is not None else "inconnue"
    log.warning("Connexion refusée : nom « %s », adresse %s", name, where)


def too_many(request, scope: str, limit: int) -> bool:
    """Vrai si cette adresse a déjà fait `limit` demandes de ce genre dans l'heure (et la compte sinon)."""
    key = f"demetra:frein:{scope}:{client_ip(request)}"
    count = cache.get(key, 0)
    if count >= limit:
        log.warning("Frein « %s » : %s demandes dans l'heure depuis %s", scope, count, client_ip(request))
        return True
    cache.set(key, count + 1, 3600)
    return False
