"""Onglet « Arbre » : le document de l'arbre de décision lu comme un plan repliable, chaque chemin relié à
son sort dans l'inventaire, aux cas qui le citent et à l'avis du lecteur. Le document n'est jamais modifié."""

from __future__ import annotations

import json
import re

from core import tree as dtree
from tests.conftest import make_case

TREE = (
    "La commande est-elle payée ? (commande.py:40)\n"
    "  oui → Le stock suffit-il ? (stock.py:12)\n"
    "    oui → F1 : expédiée\n"
    "    non → F2 : mise en attente <b>\n"
    "  non → F3 : refusée (jusqu'au paiement)\n"
    "Le client est-il bloqué ? (§ 4.2)\n"
    "  oui → F4 : statut RUNNING → BLOCKED"
)


def _leaf(key: str, **extra) -> dict:
    return {
        "key": key,
        "label": f"Chemin {key}",
        "kind": "chemin",
        "source": {"ref": "commande.py:40"},
        **extra,
    }


def _shape(nodes: list[dict]) -> list[tuple]:
    return [(n["depth"], n["parent"], n["answer"], n["keys"], n["text"], n["source"]) for n in nodes]


def test_le_document_se_lit_ligne_a_ligne():
    assert _shape(dtree.parse(TREE)) == [
        (0, None, "", [], "La commande est-elle payée ?", "commande.py:40"),
        (1, 0, "oui", [], "Le stock suffit-il ?", "stock.py:12"),
        (2, 1, "oui", ["F1"], "expédiée", ""),
        (2, 1, "non", ["F2"], "mise en attente <b>", ""),
        (1, 0, "non", ["F3"], "refusée (jusqu'au paiement)", ""),
        (0, None, "", [], "Le client est-il bloqué ?", "§ 4.2"),
        (1, 5, "oui", ["F4"], "statut RUNNING → BLOCKED", ""),
    ], "la parenthèse sans référence reste dans le texte ; la flèche d'une issue n'est pas une réponse"


def test_rien_du_document_n_est_perdu():
    for line, node in zip(TREE.splitlines(), dtree.parse(TREE), strict=True):
        shown = " ".join([node["answer"], *node["keys"], node["text"], node["source"]])
        assert set(re.findall(r"\w+", line)) <= set(re.findall(r"\w+", shown)), line


def test_un_arbre_dessine_ou_en_liste_donne_la_meme_forme():
    drawn = (
        "La commande est-elle payée ? (commande.py:40)\n"
        "├── oui → Le stock suffit-il ? (stock.py:12)\n"
        "│   ├── oui → F1 : expédiée\n"
        "│   └── non → F2 : mise en attente <b>\n"
        "└── non → F3 : refusée (jusqu'au paiement)\n"
        "```\n\n"
        "Le client est-il bloqué ? (§ 4.2)\n"
        "\t- oui → F4 : statut RUNNING → BLOCKED"
    )
    assert _shape(dtree.parse(drawn)) == _shape(dtree.parse(TREE))


def test_une_cle_de_l_inventaire_se_reconnait_ou_qu_elle_soit():
    nodes = dtree.parse("Paiement ?\n  oui → livrée, chemin LIV-1.\n  non → F1 → suite", {"LIV-1", "F1"})
    assert [n["keys"] for n in nodes] == [[], ["LIV-1"], ["F1"]]
    assert nodes[2]["answer"] == "non", "la réponse s'arrête à la première flèche"
    assert dtree.named_keys("voir F1. et F2-") == ["voir", "F1", "et", "F2"]


def test_un_document_tres_profond_reste_lisible():
    deep = "\n".join(" " * n + f"niveau {n}" for n in range(200))
    nodes = dtree.parse(deep)
    assert len(nodes) == 200 and max(n["depth"] for n in nodes) == dtree.MAX_DEPTH - 1
    rows = dtree.outline(deep, [], [])["rows"]
    opened = sum(1 for row in rows if row["branch"])
    assert opened == sum(len(row["closes"]) for row in rows), "chaque branche ouverte se referme"


def test_le_sort_de_chaque_chemin():
    points = [
        _leaf("F1"),
        _leaf("F2"),
        _leaf("F3", state="excluded", reason="Hors périmètre."),
        _leaf("F9", state="to_confirm", reason="À demander."),
        {"key": "P1", "label": "Montant négatif", "kind": "erreur", "source": {"ref": "a.py:1"}},
    ]
    cases = [
        {"key": "a", "covers": ["F1"], "decision": "accepted"},
        {"key": "b", "covers": ["F1", "P1"], "decision": "to_analyze"},
    ]
    out = dtree.outline(TREE, points, cases)
    states = {leaf["key"]: leaf["state"] for row in out["rows"] for leaf in row["leaves"]}
    assert states == {"F1": "covered", "F2": "open", "F3": "excluded", "F4": "undeclared"}
    assert [leaf["key"] for leaf in out["unplaced"]] == ["F9"] and out["placed"] == ["F1", "F2", "F3"]
    totals = out["totals"]
    assert (totals["paths"], totals["covered"], totals["pending"], totals["excluded"]) == (5, 1, 2, 1)
    parts = ("covered", "excluded", "to_confirm", "open", "undeclared")
    assert sum(totals[part] for part in parts) == totals["paths"], "les comptes affichés font le total"
    assert (totals["cases"], totals["accepted"], totals["to_analyze"]) == (2, 1, 1)
    root = out["rows"][0]["rollup"]
    assert (root["paths"], root["open"], root["to_analyze"]) == (3, 1, 1)
    assert out["declared"] and not dtree.outline(TREE, [], [])["declared"]


def test_le_filtre_garde_les_branches_qui_menent_aux_chemins_cherches():
    points = [_leaf("F1"), _leaf("F2"), _leaf("F3"), _leaf("F4")]
    cases = [{"key": k.lower(), "covers": [k], "decision": "accepted"} for k in ("F1", "F3", "F4")]
    rows = dtree.outline(TREE, points, cases, "pending")["rows"]
    assert [row["text"] for row in rows] == [
        "La commande est-elle payée ?",
        "Le stock suffit-il ?",
        "mise en attente <b>",
    ]
    assert rows[0]["rollup"]["paths"] == 1 and len(rows[-1]["closes"]) == 2
    assert dtree.outline(TREE, points, cases, "to_analyze")["rows"] == []
    lost = dtree.outline(TREE, [*points, _leaf("F9")], cases, "pending")
    assert [leaf["key"] for leaf in lost["unplaced"]] == ["F9"], "absent du document, il reste à traiter"
    assert dtree.outline(TREE, [*points, _leaf("F9")], cases, "to_analyze")["unplaced"] == []


def _study_with_tree(api, study):
    points = [_leaf("F1"), _leaf("F2"), _leaf("F3", state="excluded", reason="Hors périmètre <i>.")]
    assert api.patch(f"/studies/{study}", {"decision_tree": TREE, "inventory": points})[0] == 200
    cases = [make_case("a", covers=["F1"], title="Commande payée, stock suffisant")]
    assert api.post(f"/studies/{study}/cases/batch", {"cases": cases})[0] == 200


def test_l_onglet_arbre_montre_le_plan_les_cas_et_l_avis(api, web, study):
    _study_with_tree(api, study)
    client = web("ana")
    page = client.get(f"/etudes/{study}/arbre/").content.decode()
    assert f'href="/etudes/{study}/arbre/" aria-current="page"' in page
    assert page.count("<details open data-n=") == 3 and page.count("</details>") == 4, (
        "trois branches et le texte"
    )
    assert '<span class="tn-answer">oui</span>' in page and '<span class="tn-src">stock.py:12</span>' in page
    assert 'id="chemin-F1"' in page and "1 cas" in page and "Ouvert, aucun cas" in page and "Exclu" in page
    assert "Hors périmètre &lt;i&gt;." in page and "mise en attente &lt;b&gt;" in page and "<b>\n" not in page
    assert f'href="/etudes/{study}/?cas=a"' in page and "Commande payée, stock suffisant" in page
    assert "vstate-to_analyze" in page and "Hors inventaire" in page, "F4 n'est pas dans l'inventaire"
    client.post(
        f"/etudes/{study}/cas/a/avis/",
        json.dumps({"decision": "accepted"}),
        content_type="application/json",
        HTTP_X_REQUESTED_WITH="fetch",
    )
    assert "vstate-accepted" in client.get(f"/etudes/{study}/arbre/").content.decode()
    assert "    oui → F1 : expédiée" in page, "le texte enregistré reste lisible tel quel"


def test_ne_garder_que_les_chemins_a_traiter(api, web, study):
    _study_with_tree(api, study)
    page = web("ana").get(f"/etudes/{study}/arbre/?voir=a-traiter").content.decode()
    assert 'id="chemin-F2"' in page and 'id="chemin-F1"' not in page and 'id="chemin-F3"' not in page
    assert re.search(r'name="voir" value="a-traiter" title="[^"]+" aria-pressed="true"', page)
    page = web("ana").get(f"/etudes/{study}/arbre/?voir=nimporte").content.decode()
    assert 'id="chemin-F1"' in page, "un filtre inconnu montre tout l'arbre"


def test_sans_arbre_la_page_dit_comment_en_obtenir_un(web, study):
    page = web("ana").get(f"/etudes/{study}/arbre/").content.decode()
    assert "pas encore d'arbre de décision" in page and "/guide/complete/" in page
    assert f"/etudes/{study}/definitions/#cadrage" in page


def test_avant_la_declaration_des_chemins_la_page_le_dit(api, web, study):
    assert api.patch(f"/studies/{study}", {"decision_tree": TREE})[0] == 200
    page = web("ana").get(f"/etudes/{study}/arbre/").content.decode()
    assert "ne déclare encore aucun chemin" in page and "Hors inventaire" not in page
    assert 'name="voir"' not in page and '<span class="tn-key" id="chemin-F2">F2</span>' in page


def test_l_arbre_d_une_etude_privee_reste_introuvable(api, web, study):
    assert api.patch(f"/studies/{study}", {"decision_tree": TREE})[0] == 200
    assert web("ben").get(f"/etudes/{study}/arbre/").status_code == 404


def test_la_couverture_renvoie_vers_l_arbre(api, web, study):
    _study_with_tree(api, study)
    page = web("ana").get(f"/etudes/{study}/couverture/").content.decode()
    assert f'href="/etudes/{study}/arbre/"' in page and f'href="/etudes/{study}/arbre/#chemin-F2"' in page
