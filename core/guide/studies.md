# Études : statuts, dimensions, règles de gestion

Version {{version}}.

Une étude porte les définitions que tous ses cas partagent. Déclarez-les **avant** de déposer des cas : un cas qui emploie un statut, une valeur de dimension ou une règle non déclarés est refusé.

## Créer

`POST /api/v1/studies`

```json
{
  "title": "Remboursement d'une commande",
  "description": "Règles d'éligibilité au remboursement.",
  "kind": "decision",
  "statuses": [
    {"key": "A_EVALUER", "label": "À évaluer", "role": "waiting", "default": true},
    {"key": "SATISFAITE", "label": "Satisfaite", "role": "success"},
    {"key": "NON_SATISFAITE", "label": "Non satisfaite", "role": "error"}
  ],
  "dimensions": [
    {"key": "delai", "label": "Délai depuis la livraison", "values": ["≤ 14 j", "15–30 j", "> 30 j"]},
    {"key": "etat", "label": "État du produit", "values": ["intact", "ouvert", "endommagé"]}
  ],
  "rules": [
    {"key": "R1", "title": "Rétractation sous 14 jours", "text": "Un produit intact est remboursé intégralement sous 14 jours."}
  ],
  "exclusions": [
    {"when": {"delai": "> 30 j", "etat": "ouvert"}, "reason": "Hors délai : l'état du produit n'est pas examiné."}
  ]
}
```

- `kind` : `workflow`, `decision`, `temporal` ou `mixed`. Sert de nature par défaut des cas.
- `statuses[].role` fixe l'apparence du statut : `neutral`, `waiting`, `active`, `success`, `warning`, `error`, `blocked`, `disabled`, `info`. Chaque rôle a une couleur **et** une icône ; une représentation ne peut pas changer le rôle d'un statut. `default: true` désigne le statut de départ des entités ; `short` (14 caractères au plus) donne un libellé abrégé.
- `dimensions` : les facteurs qui varient d'un cas à l'autre, chacun avec au moins deux valeurs. C'est sur elles que la couverture est mesurée : choisissez-les avec soin. Ajoutez `"highlight": true` à une dimension pour que sa valeur reste **visible sur tous les cas** de l'étude, à côté du résultat attendu (par exemple l'option dont dépend presque chaque cas) ; les autres caractéristiques sont repliées. Pour une mise en avant propre à un seul cas, utilisez le champ `highlights` du cas.
- `rules` : les règles de gestion en langage clair. Un cas cite les règles qu'il illustre.
- `exclusions` : combinaisons de valeurs déclarées impossibles, avec leur raison ; elles ne sont pas comptées comme manquantes.
- `attributes` : les **options portées par les entités** (leurs `attrs`), déclarées une fois pour l'étude. Voir ci-dessous.
- `brief` : le **cadrage** de l'étude, convenu avec la personne avant l'analyse. Voir ci-dessous.
- `inventory` : l'**inventaire des points de décision** relevés dans les sources, avant d'écrire les cas. Voir ci-dessous.
- `decision_tree` : le **document d'arbre de décision** de l'analyse, en texte indenté, gardé dans l'étude. Voir ci-dessous.

## Garder les noms des sources

Un nom qui existe dans les sources (statut, paramètre, option, fonction, terme du métier) se reprend **tel quel**, dans les clés comme dans les libellés : ne le traduisez pas, ne le reformulez pas. Un statut `RUNNING` s'appelle `RUNNING` (son `label` vaut sa clé par défaut : ne le remplacez pas par « En exécution »), une option `always_run` reste `always_run`. Le relecteur doit retrouver ce qu'il lit dans le code ou dans le document. L'explication va dans la définition (`text` d'une option, `text` d'une règle, note d'une étape), jamais à la place du nom. Seule exception : ce que le cadrage de l'étude prévoit (champ `brief`).

## Cadrage de l'étude (`brief`)

Avant toute analyse, convenez avec la personne de ce que l'étude doit faire, en la questionnant, puis enregistrez le résultat dans l'étude : toutes les sessions suivantes le relisent, et le relecteur le voit sur la page de couverture.

```json
"brief": "Attendu : savoir dans quels cas une commande est remboursée, pour le service client.\nPérimètre : dedans, les commandes livrées en France ; dehors, les commandes passées par téléphone.\nSources : remboursement.py (version du 12/03), Conditions générales §7 ; le code fait foi.\nVocabulaire : les noms du code sont repris tels quels (REFUNDED, partial_refund)."
```

- Un texte simple de 20 000 caractères au plus, gardé tel quel (au-delà : refus `type`, rien n'est tronqué). Titres conseillés : Attendu, Objet, Périmètre (dedans, dehors), Sources, Vocabulaire, Niveau de détail, Preuves, Relecteurs, Questions ouvertes.
- `PATCH /api/v1/studies/{id}` avec `brief` remplace le texte ; une chaîne vide l'efface. `GET /api/v1/studies/{id}` le rend. La personne peut le corriger dans l'onglet **Règles et définitions**.
- `GET /api/v1/studies/{id}/brief` rend le cadrage **seul** (`id`, `title`, `brief`), sans l'arbre, l'inventaire ni les cas : c'est ce que lit d'abord une session qui vérifie l'étude sans l'avoir construite, pour ne pas être influencée (chapitre `complete`).
- Le site ne juge pas le cadrage. N'y écrivez aucun secret ni donnée personnelle : tous les membres de l'étude le lisent.

## Nommer et définir les options des entités (`attributes`)

Les entités portent souvent des options techniques (`always_run`, `ignore_on_error`, `active`…) dont dépend le déroulé. Le relecteur ne connaît pas forcément leur effet : déclarez-les avec une définition, sans changer leur nom.

```json
"attributes": [
  {"key": "always_run", "label": "Toujours exécutée", "text": "La tâche s'exécute même si un de ses prérequis a échoué."},
  {"key": "ignore_on_error", "label": "Erreur ignorée", "text": "Un échec de la tâche n'arrête pas ses successeurs."}
]
```

- `key` : le nom de l'option, **exactement** comme dans les `attrs` des entités ; `label` : libellé lisible, 60 caractères au plus ; `text` : la définition, 300 caractères au plus, facultative ; `show` : voir ci-dessous. 40 options au plus.
- Effet à l'affichage : par défaut, une option s'écrit sous son **nom technique**, avec sa valeur **telle qu'elle est écrite** (« always_run : true ») — c'est le nom que les équipes lisent dans la configuration et le code. Le libellé et la définition s'affichent au survol, et l'onglet **Règles et définitions** les liste.
- `show` : `key` (par défaut) ou `label`. Avec `"show": "label"`, l'option s'écrit sous son libellé lisible, et une valeur vraie/fausse en oui / non (« Toujours exécutée : oui »). Choisissez-le quand le nom technique ne dit rien (`flg_x2`) ou quand les relecteurs sont des gens du métier, pas des techniciens ; gardez le nom technique quand le titre et le résumé des cas l'emploient.
- Dès qu'une option est déclarée, toute option d'entité **non déclarée** donne un avertissement `undeclared_attr` au dépôt : c'est souvent une faute de frappe (`alway_run`). Le cas est quand même écrit.
- `PATCH /api/v1/studies/{id}` avec `attributes` remplace la liste. Changer un libellé ou une définition ne touche pas aux avis.

## Inventaire des points de décision (`inventory`)

Une étude n'est complète que si chaque point de décision des sources a son cas, ou une raison de ne pas en avoir. Relevez d'abord ces points (chaque condition, branche, erreur, limite, paramètre qui change le comportement, ou chaque phrase « si », « sauf », « doit », « lorsque » d'un document), **puis** écrivez les cas qui les couvrent. Le site compte ce qui reste ouvert ; une étude à moitié faite se voit.

```json
"inventory": [
  {"key": "P1", "label": "Montant négatif refusé", "kind": "erreur",
   "source": {"ref": "facturation.py:120", "excerpt": "if montant < 0: raise MontantInvalide"}},
  {"key": "P2", "label": "Remise au-delà de 100 €", "source": {"ref": "Règlement §3.2"}},
  {"key": "P3", "label": "Devise étrangère", "source": {"ref": "facturation.py:88"},
   "state": "excluded", "reason": "Hors périmètre : la facturation en devises est traitée par un autre service."},
  {"key": "P4", "label": "Arrondi au centime inférieur ?", "source": {"ref": "Spécification v2, p. 7"},
   "state": "to_confirm", "reason": "Le texte et le code divergent ; question posée au métier."}
]
```

- `key` (format d'une clé de règle), `label` (200 caractères au plus) et `source.ref` (300 au plus : fichier et ligne, paragraphe, page) sont obligatoires : un point sans source ne se vérifie pas. `source.excerpt` (500 au plus) cite le passage ; `kind` (40 au plus) est une étiquette libre. 500 points au plus.
- Un point de `kind` « chemin » est une **feuille de l'arbre de décision** (ci-dessous) ; toute autre valeur de `kind` reste libre.
- `state` : `open` (par défaut), `excluded` ou `to_confirm` ; ces deux derniers exigent `reason`. Ne déclarez jamais « couvert » : le site le calcule. Un point est **couvert** dès qu'un cas actif le cite dans son champ `covers` (chapitre `cases`).
- `PATCH /api/v1/studies/{id}` avec `inventory` remplace la liste. Un point cité par un cas actif ne peut pas être retiré (`inventory_point_in_use`).
- Lecture : `GET …/coverage` porte `inventory` (compteurs et liste des points ouverts et à confirmer), `GET …/checks` signale `inventory_open` et `inventory_to_confirm` (chapitre `coverage`).
- « Couvert » veut dire « un cas le cite », pas « vérifié ». L'inventaire ne vaut que ce que vaut le relevé : dites à l'utilisateur ce que vous n'avez pas lu.

## Arbre de décision (`decision_tree`)

Avant d'écrire les cas, rangez en arbre tout ce qui décide du comportement dans les sources : chaque nœud une question que posent les sources, chaque branche une réponse, chaque feuille un chemin complet et son issue. Enregistrez le document dans l'étude dès qu'il est écrit : il ne dépend plus de la conversation, une autre session le relit, et la personne le relit dans l'onglet **Arbre** de l'étude (`{{origin}}/etudes/{id}/arbre/`), comme un plan qu'elle replie branche par branche.

```json
"decision_tree": "La commande est-elle payée ? (commande.py:40)\n  oui → Le stock suffit-il ? (stock.py:12)\n    oui → F1 : expédiée\n    non → F2 : mise en attente\n  non → F3 : refusée"
```

- Un texte de 60 000 caractères au plus, gardé tel quel (au-delà : refus `type`, rien n'est tronqué). Une ligne par nœud, indentée de deux espaces par niveau, avec sa source ; les feuilles numérotées dans l'ordre du parcours (`F1`, `F2`…) avec leur issue.
- Déclarez ensuite chaque feuille dans `inventory`, dans le même ordre : clé `F1`, `F2`…, `kind` « chemin », libellé = le chemin (« Commande payée › stock suffisant »). Chaque chemin attend alors son cas, et l'ordre des feuilles donne celui des cas (`number`, chapitre `cases`).
- L'onglet **Arbre** lit le document sans le modifier. Une ligne est un nœud ; le retrait donne la profondeur (un arbre dessiné avec `├──` ou une liste à puces se lisent aussi). Ce qui précède la première flèche (`→` ou `->`) est la réponse ; une parenthèse finale qui porte une référence (un chiffre, un point, `§`) est la source ; une ligne qui nomme la clé d'un chemin de l'inventaire est ce chemin. Écrivez donc `réponse → question (source)` et `réponse → F3 : issue`. Sous chaque chemin, la personne voit son sort (couvert par n cas, ouvert, exclu, à confirmer), les cas qui le citent (`covers`) et son propre avis sur chacun ; elle peut ne garder que les chemins à traiter (ouverts ou à confirmer). Un chemin que l'inventaire ne déclare pas s'affiche « hors inventaire ».
- `PATCH /api/v1/studies/{id}` avec `decision_tree` remplace le document ; une chaîne vide l'efface. `GET /api/v1/studies/{id}` le rend. La personne peut le corriger dans l'onglet **Règles et définitions**.
- Le site ne vérifie pas la structure de l'arbre. Il signale seulement (`GET …/checks`, chapitre `coverage`) des chemins déclarés sans document (`decision_tree_missing`) et un chemin que le document ne nomme pas (`tree_leaf_unplaced`) : quand vous ajoutez une feuille, mettez le document à jour.

## Pour les règles chiffrées, les jeux de règles et les cycles de vie

Trois déclarations facultatives. Une étude qui ne les emploie pas n'a rien à changer.

### Tranches d'une dimension numérique (`bands`)

Quand une dimension découpe un nombre en tranches (montant, âge, délai), déclarez les bornes : la représentation « axe à bandes » montre alors les seuils, et chaque cas peut porter sa valeur exacte (`measures`, chapitre `cases`).

```json
{"key": "montant", "label": "Montant de la note", "unit": "€", "inclusive": "from",
 "values": [{"value": "petit", "label": "Moins de 50 €"}, {"value": "moyen", "label": "De 50 à 500 €"}, {"value": "grand", "label": "500 € et plus"}],
 "bands": [{"value": "petit", "to": 50, "result": "Validation automatique"},
           {"value": "moyen", "from": 50, "to": 500, "result": "Responsable"},
           {"value": "grand", "from": 500, "result": "Direction"}]}
```

- Une tranche par valeur de la dimension (`missing_band` sinon), dans l'ordre croissant, sans trou ni recouvrement : chacune commence où la précédente finit (`gap`). Seule la première peut ne pas avoir de `from`, seule la dernière de `to`.
- `inclusive` dit à quelle tranche appartient une borne : `from` (par défaut) — 50 est dans la tranche qui **commence** à 50 ; `to` — 50 est dans celle qui **finit** à 50. C'est là que se cachent les erreurs de seuil : déposez un cas pile sur chaque borne et un de chaque côté.
- `unit` (12 caractères au plus) et `result` (ce que la tranche entraîne, 80 caractères au plus) sont facultatifs.

### Jeu de règles partagé (`ruleset`)

Une table de règles commune à tous les cas : chaque ligne teste des conditions et donne une conclusion.

```json
"ruleset": {
  "title": "Priorité d'un ticket", "policy": "priority",
  "conditions": [{"key": "client", "label": "Client"}, {"key": "gravite", "label": "Gravité"}],
  "rows": [
    {"key": "T1", "when": {"client": "Premium", "gravite": "Bloquant"}, "then": "Astreinte immédiate", "status": "P1"},
    {"key": "T2", "when": {"gravite": "Bloquant"}, "then": "Prise en charge sous 1 h"},
    {"key": "T3", "when": {}, "then": "File d'attente normale"}
  ]}
```

- `policy` dit quelle ligne l'emporte quand plusieurs correspondent : `unique` (une seule ligne peut correspondre), `first` (la première dans l'ordre), `priority` (la plus prioritaire, l'ordre des lignes donnant la priorité), `any` (toutes celles qui correspondent donnent la même conclusion), `collect` (toutes s'appliquent).
- `conditions` : 1 à 8, chacune avec `key` et `label`. Si la clé est aussi celle d'une dimension de l'étude, la représentation affiche la valeur du cas en tête de colonne.
- `rows[].when` : valeur attendue par condition ; une condition absente est **indifférente**. `then` est obligatoire ; `status` (facultatif) est un statut de l'étude qui colore la conclusion.
- Chaque cas dit ensuite le sort des lignes (`steps[].rows`, chapitre `cases`). Représentations : « table de règles » (toutes les lignes, la retenue et les écartées) et « arbre de décision » (jeu court, lu comme une suite de questions).

### Cycles de vie (`lifecycles`)

Les états possibles d'un type d'entité et les **seules transitions permises**.

```json
"lifecycles": [{"type": "commande", "title": "Cycle de vie d'une commande", "initial": "PANIER",
  "transitions": [
    {"from": "PANIER", "to": "PAIEMENT", "label": "valider le panier"},
    {"from": "PAIEMENT", "to": "PAIEMENT", "label": "paiement refusé"},
    {"from": "PAIEMENT", "to": "PAYEE", "label": "paiement accepté", "guard": "solde suffisant"},
    {"from": "PAIEMENT", "to": "PANIER", "label": "abandonner"}
  ]}]
```

- `type` désigne le champ `type` des entités des cas ; un cycle par type, 8 au plus.
- `from` et `to` sont des statuts de l'étude ; `label` nomme l'évènement (obligatoire) ; `guard` est une condition facultative. Depuis un même état, un même évènement ne mène qu'à un état (`ambiguous`). Une boucle sur soi (`from` = `to`) et un retour en arrière sont permis.
- Dès qu'un cycle est déclaré, chaque changement d'état d'une entité de ce type est contrôlé : une transition absente est refusée (`forbidden_transition`, avec les états permis dans `expected`), de même qu'un état de départ hors du cycle (`outside_lifecycle`).
- Représentations : « diagramme d'états » (peu de transitions) et « table d'états » (beaucoup de transitions : elle montre aussi ce qui n'est pas permis).

### Règles d'atelier (`workshop`)

Ce que le site **exécute** quand un humain construit une situation dans l'onglet « Atelier » : des briques, des liens et une table de règles (famille `linked`), ou des sources de périodes et la façon de les combiner (famille `periods`). Chapitre `atelier`. Une étude qui ne les déclare pas n'a pas d'atelier.

### Modifier ces déclarations

`PATCH /api/v1/studies/{id}` avec `dimensions`, `ruleset` ou `lifecycles`. Le site revalide les cas déjà déposés contre la nouvelle déclaration : si un cas cite une ligne retirée, porte une mesure hors de sa tranche ou emprunte une transition supprimée, la modification est refusée (`in_use`, avec les cas concernés) et rien ne change.

## Lire et modifier

- `GET /api/v1/studies` — mes études (vue sommaire).
- `GET /api/v1/studies/{id}` — définitions complètes et état de la revue.
- `GET /api/v1/studies/{id}/brief` — le cadrage seul.
- `PATCH /api/v1/studies/{id}` — envoyer seulement les champs à changer. Chaque liste envoyée **remplace** la liste existante : pour ajouter un statut, renvoyez la liste complète avec le nouveau. Retirer un statut, une valeur de dimension ou une règle encore utilisés par des cas est refusé (`in_use`).

## Supprimer et restaurer

Seul le **propriétaire** supprime une étude, et une suppression passe d'abord par la corbeille.

- `DELETE /api/v1/studies/{id}` met l'étude à la corbeille (portée `studies:write`, jeton du propriétaire). Elle
  disparaît aussitôt pour tous ses membres ; la réponse donne `purge_at`, la date à laquelle elle sera effacée.
- `GET /api/v1/trash` liste vos études à la corbeille ; `POST /api/v1/trash/{id}/restore` en rétablit une, avec ses
  cas, ses avis et son historique intacts.
- **L'effacement définitif n'est pas dans l'API.** Il se fait dans l'interface (*Études › Corbeille*), par une
  personne, ou d'office à la fin du délai (30 jours par défaut). Ne supprimez une étude que si la personne vous
  l'a demandé, et dites-lui qu'elle peut la restaurer.
- Dans l'interface, le message « mise à la corbeille » porte un bouton **Annuler**, qui la restaure aussitôt.

## Trois familles, un seul format

- **Workflows et états** : entités = tâches ; liens = prérequis ; étapes = changements de statut.
- **Règles de décision** : entités = conditions et résultat (`type: "condition"`, `type: "result"`, valeur dans `attrs.value`) ; dimensions = les conditions ; `outcome` = le résultat du cas.
- **Règles temporelles** : entités = périodes (`attrs.start`, `attrs.end`) et échéances (`attrs.at`) ; chaque étape porte `at`, sa position sur l'axe du temps.
- **Calculs, seuils, objets métier, processus entre acteurs** : mêmes cas, avec des champs en plus — `values`, `measures`, `fields`, `messages`, `rows` (chapitre `cases`).
