"""Couverture des dimensions et contrôles d'une étude."""

from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .. import coverage as cov
from .. import services as svc
from .commun import actor, study_nav, web


def _tree_summary(study) -> dict:
    """Ce que la page de couverture dit de l'arbre de décision : ses comptes, et les chemins qu'il place."""
    if not study.decision_tree:
        return {"tree": None, "tree_declared": False, "tree_keys": []}
    tree = svc.decision_tree_report(study)
    return {"tree": tree["totals"], "tree_declared": tree["declared"], "tree_keys": tree["placed"]}


@login_required
@web
def study_coverage(request, sid: str):
    study = svc.get_study(actor(request), sid)
    try:
        strength = max(1, min(3, int(request.GET.get("force", "2"))))
    except ValueError:
        strength = 2
    report = svc.coverage_report(study, strength)
    labels = {
        d["key"]: {
            "label": d.get("label") or d["key"],
            "values": {v["value"]: v["label"] for v in d["values"]},
        }
        for d in study.dimensions
    }
    hints = report.get("workshop") or []
    missing = [
        {
            "parts": [
                {"dim": labels[k]["label"], "value": labels[k]["values"].get(v, v)} for k, v in combo.items()
            ],
            "workshop": hints[n] if n < len(hints) else None,
        }
        for n, combo in enumerate(report["missing"][:60])
    ]
    keys = [d["key"] for d in study.dimensions]
    row_key = request.GET.get("lignes") if request.GET.get("lignes") in keys else (keys[0] if keys else None)
    col_key = (
        request.GET.get("colonnes")
        if request.GET.get("colonnes") in keys
        else next((k for k in keys if k != row_key), None)
    )
    table = (
        cov.matrix(study.dimensions, study.exclusions, svc._case_rows(study, variants=True), row_key, col_key)
        if row_key and col_key
        else None
    )
    if table:
        for row in table["rows"]:
            row["label"] = labels[row_key]["values"].get(row["value"], row["value"])
        table["col"]["labels"] = [labels[col_key]["values"].get(v, v) for v in table["col"]["values"]]
    for dim in report["by_dimension"]:
        info = labels.get(dim["key"], {"label": dim["key"], "values": {}})
        dim["label"] = info["label"]
        for value in dim["values"]:
            value["label"] = info["values"].get(value["value"], value["value"])
    pct = round(report["ratio"] * 100) if report["ratio"] is not None else None
    exclusions = [
        {
            "when": [
                {"dim": labels[k]["label"], "value": labels[k]["values"].get(v, v)}
                for k, v in e["when"].items()
                if k in labels
            ],
            "reason": e.get("reason", ""),
        }
        for e in study.exclusions
    ]
    return render(
        request,
        "core/coverage.html",
        {
            **study_nav(study, "coverage"),
            **_tree_summary(study),
            "report": report,
            "missing": missing,
            "pct": pct,
            "strength": strength,
            "table": table,
            "row_key": row_key,
            "col_key": col_key,
            "dimension_choices": [(k, labels[k]["label"]) for k in keys],
            "checks": svc.checks_report(study),
            "exclusions": exclusions,
            "nav": "studies",
            "strength_labels": [(1, "Chaque valeur"), (2, "Chaque paire"), (3, "Chaque triplet")],
        },
    )


TREE_FILTERS = {"a-traiter": "pending", "a-analyser": "to_analyze"}
# Le sort d'un chemin, tel qu'il s'affiche : rôle de couleur, icône et libellé vont ensemble.
LEAF_MARKS = {
    "open": ("warning", "ui-warning", "Ouvert, aucun cas"),
    "excluded": ("disabled", "ic-disabled", "Exclu"),
    "to_confirm": ("info", "ui-info", "À confirmer"),
    "undeclared": ("neutral", "ui-info", "Hors inventaire"),
}


def _leaf_mark(leaf: dict, declared: bool) -> dict | None:
    """La marque d'un chemin. Tant que l'inventaire ne déclare aucun chemin, il n'y a rien à en dire."""
    if leaf["state"] == "covered":
        return {"role": "success", "icon": "ui-check", "label": f"{len(leaf['cases'])} cas"}
    if leaf["state"] == "undeclared" and not declared:
        return None
    role, icon, label = LEAF_MARKS[leaf["state"]]
    return {"role": role, "icon": icon, "label": label}


@login_required
@web
def study_tree(request, sid: str):
    study = svc.get_study(actor(request), sid)
    nav = study_nav(study, "tree")
    choice = request.GET.get("voir", "")
    only = TREE_FILTERS.get(choice, "")
    if only == "to_analyze" and not nav["can_review"]:
        choice, only = "", ""
    outline = svc.decision_tree_report(study, request.user if nav["can_review"] else None, only)
    anchored: set[str] = set()
    for leaf in [leaf for row in outline["rows"] for leaf in row["leaves"]] + outline["unplaced"]:
        leaf["mark"] = _leaf_mark(leaf, outline["declared"])
        leaf["anchor"] = bool(leaf["key"]) and leaf["key"] not in anchored  # un seul id par clé dans la page
        anchored.add(leaf["key"])
    totals = outline["totals"]
    filters = [
        ("", "Tous les chemins", totals["paths"], ""),
        ("a-traiter", "À traiter", totals["pending"], "Chemins ouverts ou à confirmer : aucun cas"),
    ]
    if nav["can_review"] and totals["cases"]:
        waiting = "Chemins dont un cas attend votre avis"
        filters.append(("a-analyser", "À analyser", totals["to_analyze"], waiting))
    return render(
        request,
        "core/tree.html",
        {**nav, "outline": outline, "totals": totals, "choice": choice, "filters": filters, "nav": "studies"},
    )
