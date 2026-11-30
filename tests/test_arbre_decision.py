"""Cadrage et arbre de décision : deux documents gardés dans l'étude pour ne pas dépendre d'une
conversation, montrés au relecteur ; l'arbre est tenu en accord avec les chemins de l'inventaire."""

from __future__ import annotations

from core import casemodel
from core import coverage as cov

TREE = (
    "La commande est-elle payée ? (commande.py:40)\n"
    "  oui → Le stock suffit-il ? (stock.py:12)\n"
    "    oui → F1 : expédiée\n"
    "    non → F2 : mise en attente <b>\n"
    "  non → F3 : refusée"
)


def _leaf(key: str) -> dict:
    return {"key": key, "label": f"Chemin {key}", "kind": "chemin", "source": {"ref": "commande.py:40"}}


def test_l_arbre_est_garde_tel_quel(api, study):
    sent = TREE.replace("\n", "\r\n") + "   \n\n"
    assert api.patch(f"/studies/{study}", {"decision_tree": sent})[0] == 200
    assert api.get(f"/studies/{study}")[1]["decision_tree"] == TREE, (
        "indentation gardée, fins de ligne unifiées"
    )
    assert api.patch(f"/studies/{study}", {"title": "Autre titre"})[0] == 200
    assert api.get(f"/studies/{study}")[1]["decision_tree"] == TREE, "un autre changement ne l'efface pas"
    assert api.patch(f"/studies/{study}", {"decision_tree": ""})[0] == 200
    assert api.get(f"/studies/{study}")[1]["decision_tree"] == ""


def test_un_arbre_trop_long_est_refuse_sans_etre_tronque(api, study):
    assert api.patch(f"/studies/{study}", {"decision_tree": TREE})[0] == 200
    status, error = api.patch(f"/studies/{study}", {"decision_tree": "x" * (casemodel.MAX_TREE_CHARS + 1)})
    detail = error["error"]["details"][0]
    assert status == 422 and (detail["path"], detail["code"]) == ("decision_tree", "type")
    assert api.get(f"/studies/{study}")[1]["decision_tree"] == TREE, "l'arbre précédent reste"


def test_une_etude_se_cree_avec_son_arbre(api):
    status, data = api.post("/studies", {"title": "Commandes", "decision_tree": TREE})
    assert status == 201 and api.get(f"/studies/{data['id']}")[1]["decision_tree"] == TREE


def test_les_chemins_et_le_document_se_repondent():
    leaves = [_leaf("F1"), _leaf("F2"), _leaf("F3")]
    assert cov.tree_findings(TREE, leaves) == []
    assert cov.tree_findings("", [{"key": "P1", "label": "x", "source": {"ref": "a"}}]) == [], (
        "sans chemin, rien"
    )
    missing = cov.tree_findings("", leaves)
    assert [f["code"] for f in missing] == ["decision_tree_missing"] and missing[0]["points"] == [
        "F1",
        "F2",
        "F3",
    ]
    unplaced = cov.tree_findings(TREE, [*leaves, _leaf("F4"), _leaf("F10")])
    assert [f["code"] for f in unplaced] == ["tree_leaf_unplaced"] and unplaced[0]["points"] == ["F4", "F10"]
    assert cov.tree_findings("F10 : seule", [_leaf("F1")])[0]["points"] == ["F1"], "F10 ne nomme pas F1"


def test_les_controles_de_l_etude_le_signalent(api, study):
    assert api.patch(f"/studies/{study}", {"inventory": [_leaf("F1"), _leaf("F9")]})[0] == 200
    codes = {f["code"] for f in api.get(f"/studies/{study}/checks")[1]["findings"]}
    assert "decision_tree_missing" in codes
    assert api.patch(f"/studies/{study}", {"decision_tree": TREE})[0] == 200
    findings = {f["code"]: f for f in api.get(f"/studies/{study}/checks")[1]["findings"]}
    assert "decision_tree_missing" not in findings and findings["tree_leaf_unplaced"]["points"] == ["F9"]


def test_le_relecteur_voit_l_arbre_sur_la_page_de_couverture(api, web, study):
    page = web("ana").get(f"/etudes/{study}/couverture/").content.decode()
    assert "Arbre de décision" not in page, "rien tant qu'aucun arbre n'est enregistré"
    assert api.patch(f"/studies/{study}", {"decision_tree": TREE})[0] == 200
    page = web("ana").get(f"/etudes/{study}/couverture/").content.decode()
    assert 'id="tree-title"' in page and "    oui → F1 : expédiée" in page
    assert "&lt;b&gt;" in page and "<b>\n" not in page, "le texte est échappé"


BRIEF = "Attendu : savoir quand une commande part.\nPérimètre : dedans, la France <i>.\nSources : commande.py"


def test_le_cadrage_est_garde_dans_l_etude(api, study):
    assert api.get(f"/studies/{study}")[1]["brief"] == ""
    assert api.patch(f"/studies/{study}", {"brief": BRIEF.replace("\n", "\r\n")})[0] == 200
    assert api.get(f"/studies/{study}")[1]["brief"] == BRIEF
    status, error = api.patch(f"/studies/{study}", {"brief": "x" * (casemodel.MAX_BRIEF_CHARS + 1)})
    detail = error["error"]["details"][0]
    assert status == 422 and (detail["path"], detail["code"]) == ("brief", "type")
    assert api.get(f"/studies/{study}")[1]["brief"] == BRIEF, "le cadrage précédent reste"
    created = api.post("/studies", {"title": "Commandes", "brief": BRIEF})
    assert created[0] == 201 and api.get(f"/studies/{created[1]['id']}")[1]["brief"] == BRIEF


def test_le_relecteur_voit_le_cadrage(api, web, study):
    assert "Cadrage de l" not in web("ana").get(f"/etudes/{study}/couverture/").content.decode()
    assert api.patch(f"/studies/{study}", {"brief": BRIEF})[0] == 200
    page = web("ana").get(f"/etudes/{study}/couverture/").content.decode()
    assert 'id="brief-title"' in page and "Périmètre : dedans, la France &lt;i&gt;." in page


def test_la_personne_corrige_cadrage_et_arbre_a_la_main(api, web, study):
    client = web("ana")
    page = client.get(f"/etudes/{study}/definitions/").content.decode()
    assert 'name="brief"' in page and 'name="decision_tree"' in page
    sent = {"action": "framing", "brief": BRIEF, "decision_tree": TREE.replace("\n", "\r\n")}
    assert client.post(f"/etudes/{study}/definitions/", sent).status_code in (200, 302)
    data = api.get(f"/studies/{study}")[1]
    assert data["brief"] == BRIEF and data["decision_tree"] == TREE


def test_le_cadrage_se_lit_seul_sans_l_arbre_ni_l_inventaire(api, study):
    assert (
        api.patch(f"/studies/{study}", {"brief": BRIEF, "decision_tree": TREE, "inventory": [_leaf("F1")]})[0]
        == 200
    )
    status, data = api.get(f"/studies/{study}/brief")
    assert status == 200 and set(data) == {"id", "title", "brief"} and data["brief"] == BRIEF
    assert "F1" not in str(data), "rien de ce que l'étude a tiré des sources"
    assert api.get("/studies/inconnue/brief")[0] == 404
