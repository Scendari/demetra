"""Le chapitre « Étude complète » : quatre prompts à copier, l'adresse de l'instance insérée, aucun secret."""

from __future__ import annotations

import re

import pytest
from django.conf import settings

from core import guide

pytestmark = pytest.mark.django_db  # le message de l'organisation se lit en base

PHASES = ("1. Cadrage", "2. Arbre de décision", "3. Construction", "4. Contre-vérification")


def _prompts(text: str) -> list[str]:
    return re.findall(r"```prompt\n(.*?)```", text, flags=re.DOTALL)


def test_quatre_prompts_avec_l_adresse_de_l_instance():
    text = guide.markdown("complete", "https://demetra.exemple.org")
    prompts = _prompts(text)
    assert len(prompts) == 4 and all(f"### {phase}" in text for phase in PHASES)
    assert all("https://demetra.exemple.org/llms.txt" in p for p in prompts)
    assert "{{origin}}" not in text and "{{version}}" not in text


def test_aucun_secret_ni_avis_dans_les_prompts():
    for prompt in _prompts(guide.markdown("complete", "https://x")):
        assert "Bearer" not in prompt and f"{settings.DEMETRA_TOKEN_PREFIX}_" not in prompt
        assert not re.search(r"DEMETRA_TOKEN\s*=", prompt), "jamais de jeton dans un texte copié"
    construction, verification = _prompts(guide.markdown("complete", "https://x"))[2:]
    assert "aucun avis" in construction and "aucun avis" in verification
    assert "inventory.open vaut 0" in construction, "un critère d'arrêt explicite"
    assert "nouvelle étude" in _prompts(guide.markdown("complete", "https://x"))[0]


def test_l_arbre_de_decision_precede_les_cas():
    """L'arbre est relu par la personne avant tout cas ; ses feuilles entrent dans l'inventaire et donnent
    l'ordre des cas."""
    arbre, construction = _prompts(guide.markdown("complete", "https://x"))[1:3]
    assert "N'écris aucun cas à ce stade" in arbre and "Attends mon accord" in arbre
    assert "kind « chemin »" in arbre and "PATCH" in arbre, "les feuilles sont déclarées, donc comptées"
    assert "Enregistre-le aussitôt" in arbre and "decision_tree" in arbre, (
        "l'arbre ne reste pas en conversation"
    )
    assert "decision_tree" in construction
    assert "un cas au moins par feuille" in construction and "dans l'ordre des feuilles" in construction
    assert "demande-moi l'arbre de décision" in construction, "pas de cas sans arbre"
    assert "reprendre un travail interrompu" in construction and "inventory.open_points" in construction
    assert "number" in construction and "family" in construction


def test_le_cadrage_vient_d_abord_et_reste_dans_l_etude():
    cadrage, arbre, construction, verification = _prompts(guide.markdown("complete", "https://x"))
    assert "Pose-moi des questions" in cadrage and "cinq au plus" in cadrage
    assert "Ne commence ni arbre ni cas" in cadrage and "jusqu'à mon accord" in cadrage
    assert "champ brief" in cadrage and "Arrête-toi là" in cadrage
    assert all("brief" in prompt for prompt in (arbre, construction, verification)), "chaque phase le relit"
    assert "S'il n'y a pas de cadrage, arrête-toi" in arbre
    assert "[" not in arbre.replace("[20]", "") and "[" not in verification, "plus de crochets à remplir"


def test_les_noms_des_sources_sont_gardes():
    cadrage, arbre, construction, verification = _prompts(guide.markdown("complete", "https://x"))
    assert "sans traduction ni reformulation" in cadrage
    assert "noms des sources tels quels" in arbre
    assert "Ne traduis et ne reformule aucun nom" in construction and "RUNNING reste RUNNING" in construction
    assert "noms traduits ou reformulés" in verification
    assert "Garder les noms des sources" in guide.markdown("studies", "https://x")


def test_servi_partout(client):
    assert "/api/v1/guide/complete?format=md" in client.get("/llms.txt").content.decode()
    api = client.get("/api/v1/guide/complete?format=md").content.decode()
    assert len(_prompts(api)) == 4


def test_page_avec_boutons_copier(client):
    html = client.get("/guide/complete/").content.decode()
    assert html.count('data-copy="#prompt-') == 4 and html.count('id="prompt-') == 4
    assert "http://testserver/llms.txt" in html
    assert "Étude complète" in client.get("/guide/agents/").content.decode()


def test_la_page_des_etudes_y_mene(web):
    client = web("ana")
    page = client.get("/etudes/").content.decode()
    assert (
        'href="/guide/complete/"' in page and "Prompts d&#x27;analyse" in page or "Prompts d'analyse" in page
    )
