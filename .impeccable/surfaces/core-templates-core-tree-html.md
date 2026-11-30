---
version: 1
slug: "core-templates-core-tree-html"
primary_target: "core/templates/core/tree.html"
related_targets: ["core/templates/core/coverage.html"]
---

# Arbre de décision d'une étude — brief de surface

Mode : Read, dans une application Operate. Cible principale : core/templates/core/tree.html (onglet « Arbre » d'une étude). Monde visuel hérité de DESIGN.md, sans jeton nouveau.

Lecteurs : le relecteur métier, qui veut savoir si l'analyse a pris tous les chemins et où en est sa relecture ; l'auteur, qui cherche les chemins sans cas. Source : le texte indenté du champ `decision_tree`, écrit par une IA, que Demetra garde tel quel ; l'inventaire (points de genre « chemin ») ; les cas et l'avis du lecteur.

## Direction contract

THESIS : l'arbre se lit comme le réseau des lignes de l'étude, de haut en bas, dans l'ordre du parcours ; chaque question est un embranchement, chaque feuille un terminus où attendent ses cas. Refusé : le schéma en boîtes et flèches, illisible passé trente feuilles, et le bloc de texte brut.

OWN-WORLD : un plan à traits d'un pixel (`field-line`, lisibles à 3:1) coudés à angle droit ; la réponse dans une étiquette rectangulaire sur `sunken` ; la question en 620 ; la source en `ink-3` ; la clé du chemin dans une capsule cernée ; l'état du chemin en triple marque (rôle, icône, libellé) ; les cas repris tels qu'ils sont dans la liste (numéro resserré, titre, avis).

STORY : le lecteur voit d'un coup combien de chemins existent et combien n'ont pas de cas ; il replie ce qui est lu, suit une branche, ouvre un cas depuis sa feuille, revient. Il peut ne garder que les chemins à traiter (ouverts ou à confirmer) ou ceux qu'il lui reste à analyser.

FIRST VIEWPORT : sous les onglets de l'étude, le titre « Arbre de décision », la ligne de comptes (chemins, avec cas, sans cas, exclus, à confirmer), le filtre segmenté et les deux boutons « Tout replier / Tout déplier », puis l'arbre sur toute la largeur, premier embranchement visible sans défiler.

FORM : plan repliable, choisi par la personne contre le schéma et contre « les deux ». seed: none (pinned) — « Plan repliable (Recommandé) », « Onglet « Arbre » (Recommandé) », « Cas et avis (Recommandé) ». Geste : ← → replient et déplient l'embranchement focalisé, ↑ ↓ passent d'une ligne à l'autre. Mouvement : le chevron tourne (140 ms), rien d'autre.

FINISH : unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
