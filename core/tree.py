"""Lecture de l'arbre de décision d'une étude, pour l'afficher comme un plan.

Le document (`Study.decision_tree`) est un texte libre écrit par une IA : Demetra le garde tel quel et ne le
corrige jamais. Ce module le lit, sans rien en retirer : une ligne par nœud, la profondeur donnée par le
retrait, la réponse avant la première flèche, la source dans la parenthèse finale, les chemins reconnus à
leur clé. Ce qu'il ne sait pas ranger reste dans le texte du nœud.
"""

from __future__ import annotations

import re

PATH_KIND = "chemin"  # un point d'inventaire de ce genre est une feuille de l'arbre de décision
MAX_DEPTH = 24
MAX_ANSWER_CHARS = 80
LIVE_STATES = ("covered", "open", "excluded", "to_confirm", "undeclared")

_WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-]*")
# Le retrait : espaces, tabulations, traits d'un arbre dessiné (│ ├── └──, |-- +--), puce de liste.
_INDENT = re.compile(r"^[ \t│┃|]*(?:[├└┣┗+`\\]?[─━\-]{1,3}[ \t]+)?(?:[*•][ \t]+)?")
_ARROW = re.compile(r"\s*(?:→|⇒|->|=>)\s*")
_SOURCE = re.compile(r"^(.*\S)\s*\(([^()]{1,200})\)$")
_LOOKS_LIKE_REF = re.compile(r"[\d§/:.]")
_GUESSED_KEY = re.compile(r"^([A-Za-z]{1,4}[-_]?\d{1,4}[a-z]?)\s*(?=[:：.)\-–—]|$)")
_AFTER_KEY = re.compile(r"^\s*[:：.)\-–—]?\s*")


def named_keys(text: str) -> list[str]:
    """Les mots d'un texte qui peuvent être une clé, dans l'ordre, sans le point ou le tiret qui les suit."""
    return [word.rstrip(".-") for word in _WORD.findall(text or "")]


def path_keys(points: list[dict]) -> list[str]:
    return [p["key"] for p in points if p.get("kind") == PATH_KIND]


def _lines(text: str) -> list[tuple[int, str]]:
    """Chaque ligne utile avec la largeur de son retrait ; lignes vides et clôtures de bloc sautent."""
    out = []
    for raw in (text or "").splitlines():
        prefix = _INDENT.match(raw).group(0)
        body = raw[len(prefix) :].strip()
        if not body or body.startswith("```"):
            continue
        out.append((len(prefix.expandtabs(2)), body))
    return out


def _split(body: str, known: set[str]) -> dict:
    """Une ligne en réponse, texte, source et clés de chemin. Rien n'est perdu : ce qui ne se range pas reste
    dans le texte."""
    answer = ""
    arrow = _ARROW.search(body)
    if arrow and 0 < arrow.start() <= MAX_ANSWER_CHARS:
        head = body[: arrow.start()].strip()
        if not _GUESSED_KEY.match(head) and not any(word in known for word in named_keys(head)):
            answer, body = head, body[arrow.end() :].strip()
    keys = list(dict.fromkeys(word for word in named_keys(body) if word in known))
    source = ""
    found = _SOURCE.match(body)
    if found and _LOOKS_LIKE_REF.search(found.group(2)) and found.group(2).strip() not in known:
        body, source = found.group(1), found.group(2).strip()
    return {"answer": answer, "text": body, "source": source, "keys": keys}


def parse(text: str, known: set[str] | frozenset = frozenset()) -> list[dict]:
    """Les nœuds dans l'ordre du document, chacun avec sa profondeur et l'indice de son parent."""
    nodes: list[dict] = []
    stack: list[tuple[int, int]] = []  # (retrait, indice du nœud)
    for indent, body in _lines(text):
        while stack and (stack[-1][0] >= indent or len(stack) >= MAX_DEPTH):
            stack.pop()
        node = _split(body, set(known))
        node.update(index=len(nodes), depth=len(stack), parent=stack[-1][1] if stack else None, children=0)
        if stack:
            nodes[stack[-1][1]]["children"] += 1
        nodes.append(node)
        stack.append((indent, len(nodes) - 1))
    for node in nodes:
        _name_leaf(node)
    return nodes


def _name_leaf(node: dict) -> None:
    """Une ligne sans enfant qui commence par « F3 : » est un chemin, même si l'inventaire ne le connaît pas
    encore. La clé sort du texte quand elle l'ouvre, pour s'aligner d'une feuille à l'autre."""
    if not node["keys"] and not node["children"]:
        guessed = _GUESSED_KEY.match(node["text"])
        if guessed:
            node["keys"] = [guessed.group(1)]
    if len(node["keys"]) == 1 and node["text"].startswith(node["keys"][0]):
        rest = node["text"][len(node["keys"][0]) :]
        if not rest or not (rest[0].isalnum() or rest[0] in "_"):
            node["text"] = _AFTER_KEY.sub("", rest, count=1)


def _leaf(key: str | None, points: dict[str, dict], cited: dict[str, list[dict]]) -> dict:
    """Le sort d'un chemin : couvert quand un cas le cite, sinon ce que l'inventaire en dit ; « undeclared »
    quand l'inventaire ne le connaît pas."""
    point = points.get(key) if key else None
    cases = cited.get(key, []) if point else []
    if not point:
        state = "undeclared"
    elif cases:
        state = "covered"
    else:
        state = point.get("state", "open")
    leaf = {"key": key or "", "state": state, "cases": cases, "reason": (point or {}).get("reason", "")}
    if point:
        leaf["label"] = point["label"]
    return leaf


def _cited(cases: list[dict]) -> dict[str, list[dict]]:
    cited: dict[str, list[dict]] = {}
    for case in cases:
        for key in dict.fromkeys(case.get("covers") or []):
            cited.setdefault(key, []).append(case)
    return cited


def _tally(leaves: list[dict]) -> dict:
    """Les comptes de plusieurs chemins : par sort, et l'avis du lecteur sur leurs cas (chacun une fois)."""
    tally = {"paths": len(leaves), **{state: 0 for state in LIVE_STATES}}
    seen: dict[str, str] = {}
    for leaf in leaves:
        tally[leaf["state"]] += 1
        for case in leaf["cases"]:
            seen[case["key"]] = case.get("decision") or ""
    tally["pending"] = tally["open"] + tally["to_confirm"]
    tally["cases"] = len(seen)
    for decision in ("to_analyze", "rejected", "accepted"):
        tally[decision] = sum(1 for d in seen.values() if d == decision)
    return tally


def _wanted(leaf: dict, only: str) -> bool:
    if only == "pending":
        return leaf["state"] in ("open", "to_confirm")
    if only == "to_analyze":
        return any(case.get("decision") == "to_analyze" for case in leaf["cases"])
    return True


def _keep(nodes: list[dict], only: str) -> list[dict]:
    """Les nœuds qui portent un chemin recherché, et leurs ancêtres."""
    kept: set[int] = set()
    for node in nodes:
        if any(_wanted(leaf, only) for leaf in node["leaves"]):
            walk: int | None = node["index"]
            while walk is not None and walk not in kept:
                kept.add(walk)
                walk = nodes[walk]["parent"]
    return [node for node in nodes if node["index"] in kept]


def _rows(nodes: list[dict]) -> list[dict]:
    """Les nœuds gardés, prêts pour un gabarit sans récursion : chacun dit s'il ouvre une branche et combien
    de branches se ferment après lui. Les comptes d'une branche portent sur ses chemins gardés."""
    under: dict[int, list[dict]] = {node["index"]: list(node["leaves"]) for node in nodes}
    shown: dict[int, int] = {node["index"]: 0 for node in nodes}
    for node in reversed(nodes):
        if node["parent"] is not None:
            under[node["parent"]] += under[node["index"]]
            shown[node["parent"]] += 1
    rows = []
    for position, node in enumerate(nodes):
        following = nodes[position + 1]["depth"] if position + 1 < len(nodes) else 0
        branch = shown[node["index"]] > 0
        # Une branche se ferme pour chaque niveau remonté ; un nœud sans enfant ne s'est pas ouvert.
        closes = node["depth"] - following + (1 if branch else 0)
        rows.append(
            {
                **node,
                "branch": branch,
                "closes": range(max(0, closes)),
                "rollup": _tally(under[node["index"]]) if branch else None,
            }
        )
    return rows


def outline(text: str, points: list[dict], cases: list[dict], only: str = "") -> dict:
    """Le plan de l'arbre : ses nœuds, le sort de chaque chemin et les cas qui le citent.

    `cases` : liste de {key, covers, …} ; ce qui s'y trouve d'autre (numéro, titre, avis du lecteur) est
    rendu tel quel avec le chemin. `only` ne garde que les chemins ouverts ou à confirmer
    (`pending`), ou ceux dont un cas reste à analyser (`to_analyze`), avec les branches qui y mènent.
    """
    declared = {p["key"]: p for p in points if p.get("kind") == PATH_KIND}
    cited = _cited(cases)
    nodes = parse(text, set(declared))
    placed: set[str] = set()
    for node in nodes:
        placed.update(node["keys"])
        if node["keys"]:
            node["leaves"] = [_leaf(key, declared, cited) for key in node["keys"]]
        else:
            node["leaves"] = [] if node["children"] else [_leaf(None, declared, cited)]
    leaves = [leaf for node in nodes for leaf in node["leaves"]]
    unplaced = [_leaf(key, declared, cited) for key in declared if key not in placed]
    kept = _keep(nodes, only) if only else nodes
    return {
        "rows": _rows(kept),
        "nodes": len(nodes),
        "declared": bool(declared),
        "totals": _tally(leaves + unplaced),
        "placed": sorted(placed & set(declared)),
        "unplaced": [leaf for leaf in unplaced if _wanted(leaf, only)],
    }
