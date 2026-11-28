"""Défenses d'un site ouvert à Internet : en-têtes, administration freinée, journal des connexions ratées,
frein du lien d'autorisation, adresse du client derrière le frontal, documentation de l'API sans CDN."""

from __future__ import annotations

import base64
import hashlib
import logging
import re

import pytest
from django.conf import settings
from django.core.cache import cache
from django.test import Client, override_settings

from core import securite


@pytest.fixture(autouse=True)
def _cache_vide():
    cache.clear()
    yield
    cache.clear()


def test_les_en_tetes_de_securite(client, db):
    response = client.get("/")
    policy = response["Content-Security-Policy"]
    assert (
        "default-src 'self'" in policy
        and "frame-ancestors 'none'" in policy
        and "object-src 'none'" in policy
    )
    assert "https:" not in policy and "unsafe-eval" not in policy
    assert response["X-Frame-Options"] == "DENY" and response["X-Content-Type-Options"] == "nosniff"
    assert "camera=()" in response["Permissions-Policy"]


def test_le_seul_script_ecrit_dans_la_page_est_autorise_par_son_empreinte(client, db):
    html = client.get("/").content.decode()
    inline = re.findall(r"<script>(.*?)</script>", html, flags=re.DOTALL)
    assert len(inline) == 1
    digest = base64.b64encode(hashlib.sha256(inline[0].encode()).digest()).decode()
    assert f"'sha256-{digest}'" in client.get("/").headers["Content-Security-Policy"]


def test_l_administration_passe_par_la_connexion_du_site(client, db):
    response = client.get("/admin/login/?next=/admin/")
    assert response.status_code == 302 and response["Location"].startswith(settings.LOGIN_URL)


def test_une_connexion_ratee_est_journalisee_sans_mot_de_passe(client, db, caplog):
    with caplog.at_level(logging.WARNING, logger="demetra.securite"):
        client.post("/comptes/login/", {"login": "intrus", "password": "secret-a-ne-pas-ecrire"})
    said = " ".join(r.getMessage() for r in caplog.records)
    assert "intrus" in said and "secret-a-ne-pas-ecrire" not in said


def test_le_lien_d_autorisation_est_freine_par_adresse(db):
    client = Client()
    statuses = [
        client.post("/api/v1/connect", {}, content_type="application/json").status_code for _ in range(31)
    ]
    assert statuses[:30] == [201] * 30 and statuses[30] == 429


@override_settings(ALLAUTH_TRUSTED_PROXY_COUNT=1)
def test_derriere_le_frontal_l_adresse_vient_de_x_forwarded_for(rf):
    request = rf.get("/", HTTP_X_FORWARDED_FOR="203.0.113.7", REMOTE_ADDR="172.18.0.3")
    assert securite.client_ip(request) == "203.0.113.7"


def test_sans_frontal_l_adresse_est_celle_de_la_connexion(rf):
    request = rf.get("/", HTTP_X_FORWARDED_FOR="203.0.113.7", REMOTE_ADDR="198.51.100.4")
    assert securite.client_ip(request) == "198.51.100.4", "un en-tête envoyé par le client ne fait pas foi"


def test_la_documentation_de_l_api_ne_charge_rien_d_ailleurs(client, db):
    html = client.get("/api/v1/docs").content.decode()
    assert "cdn.jsdelivr" not in html and "unpkg" not in html
