# Étude complète : relever tous les cas, pas une sélection

Version {{version}}.

## Pourquoi une IA s'arrête à mi-chemin

Une IA qui analyse un code ou un processus existant a tendance à déposer quelques cas représentatifs, à tirer les dimensions de ces mêmes cas, puis à conclure. La couverture affiche alors 100 % sans rien mesurer : rien ne lui disait où était la fin.

Demetra donne cette fin, en cinq phases :

1. **Inventaire** : relever chaque point de décision des sources, avec sa source, **avant** d'écrire un cas (champ `inventory`, chapitre `studies`).
2. **Arbre de décision** : ranger ces points en un arbre (chaque nœud une question que posent les sources, chaque branche une réponse, chaque feuille un chemin complet et son issue), enregistrer ce document dans l'étude (champ `decision_tree`), le faire relire par la personne, puis ajouter ses feuilles à l'inventaire. Toujours **avant** d'écrire un cas.
3. **Construction** : un cas au moins par feuille, déposé dans l'ordre de l'arbre ; chaque point est couvert (`covers`), exclu avec sa raison, ou marqué à confirmer.
4. **Reprise** : quand le sujet dépasse une conversation, repartir des points encore ouverts, pas de sa mémoire.
5. **Contre-vérification** : une autre session relit les sources sans regarder d'abord l'étude, et cherche les trous.

Le site rend le travail inachevé visible : `GET …/coverage` compte les points ouverts (`inventory.open`), `GET …/checks` signale `inventory_open` et une dimension qui recopie les cas (`dimension_echoes_cases`). Le travail est fini quand `inventory.open` vaut 0. Même alors, « couvert » veut dire « un cas le cite », pas « vérifié », et 100 % de couverture ne prouve pas que les sources ont toutes été relevées : seule la relecture humaine juge.

## Pourquoi un arbre avant les cas

Un inventaire à plat dit quelles conditions existent, pas comment elles s'enchaînent. Une IA peut citer chaque condition dans un cas et laisser de côté des chemins entiers ; et elle dépose les cas dans l'ordre où elle lit les sources, pas dans celui où une personne les comprend.

L'arbre règle les deux. Le nombre de feuilles est connu avant le premier cas : déclarées dans l'inventaire, elles sont comptées par le site comme les autres points, et une feuille sans cas reste ouverte. Le parcours de l'arbre donne l'ordre des cas (`number`) et leur regroupement (`family`, la branche de premier niveau). Et une personne relit un arbre d'une page bien plus vite que cinquante cas : une branche oubliée se voit à ce moment-là, quand la corriger ne coûte rien.

L'arbre est un document gardé dans l'étude, pas un message de la conversation : la session qui construit les cas, celle qui reprend et celle qui contre-vérifie le relisent, et le relecteur le voit sur la page de couverture. Le site le garde tel quel ; il signale seulement un chemin de l'inventaire que le document ne nomme pas.

Ce que l'arbre ne règle pas : une branche que ni l'IA ni la personne n'ont vue manque aussi dans les cas. La contre-vérification reste utile.

## Les prompts à copier

Chaque prompt se donne à l'IA tel quel, après avoir rempli les crochets. Aucun ne contient de secret : le jeton reste dans la variable `DEMETRA_TOKEN` (chapitre `agents`). Pour la cible, écrivez soit `nouvelle étude « titre »`, soit `étude existante <identifiant>` : l'IA vérifie l'étude avant d'y écrire.

Les prompts conviennent à un code comme à un processus décrit dans des documents ; seule la façon d'énumérer change. Adaptez-les : ce sont des aides, pas une garantie.

### 1. Inventaire

```prompt
Mission : relever TOUS les points de décision de [code, fonction, workflow ou processus], à partir de [sources accessibles : dépôt, fichiers, documents, règles métier], dans le périmètre [à préciser], pour [nouvelle étude « titre » | étude existante <identifiant>] sur Demetra. Mode d'emploi : {{origin}}/llms.txt — lis « Brancher une IA en sécurité », puis les chapitres « studies » et « complete ».

1. Liste les sources que tu peux réellement lire, avec leur version ou leur date, et ce qui est hors périmètre. S'il manque une source essentielle, demande-la avant de continuer.
2. Énumère source par source, sans choisir d'exemples. Pour du code : chaque condition, branche, exception, état et transition, paramètre et valeur limite. Pour un document : chaque phrase qui pose une condition, une exception, une obligation, un délai ou un seuil.
3. Pour chaque point : une clé stable (P1, P2…), un libellé court, la source exacte (fichier et ligne, ou paragraphe) et un court extrait. N'écris aucun cas à ce stade.
4. Déclare l'inventaire dans l'étude (champ inventory). Hors périmètre : state excluded avec la raison. Ambigu ou contradictoire : state to_confirm avec la question à poser.
5. Rends compte : nombre de points par source, sources non lues, points exclus et questions ouvertes.
```

### 2. Arbre de décision

```prompt
Avant d'écrire un cas, construis et documente l'arbre de décision complet de l'étude Demetra <identifiant>, à partir de son inventaire et des sources [à préciser]. Mode d'emploi : {{origin}}/llms.txt (chapitres « studies » et « complete »).

1. Lis l'inventaire de l'étude. Range ses points en un arbre : chaque nœud est une question que les sources posent (« le montant dépasse-t-il le seuil ? »), chaque branche une réponse, chaque feuille un chemin complet avec son issue. Suis l'ordre dans lequel une personne raconterait le sujet : la question la plus structurante en premier ; sous chaque nœud, le déroulé normal d'abord, puis les variantes, puis les limites et les erreurs.
2. Vérifie dans les deux sens. Chaque point de l'inventaire est sur au moins un nœud ou une feuille : un point sans place révèle une branche oubliée. Chaque branche renvoie à un point : une branche sans point révèle un point oublié, ajoute-le à l'inventaire avec sa source. Chaque question a toutes ses réponses, y compris le « sinon » et l'erreur.
3. Ne multiplie pas les facteurs indépendants : un facteur qui se combine avec tout sans changer le chemin (une devise, un canal) n'est pas un étage de l'arbre. Note-le comme future dimension.
4. Écris l'arbre en texte indenté (deux espaces par niveau), un nœud par ligne avec sa source, les feuilles numérotées dans l'ordre du parcours (F1, F2…) avec leur issue. Enregistre-le aussitôt dans l'étude (PATCH avec decision_tree) : le travail ne doit pas dépendre de cette conversation. Donne le nombre de feuilles, par branche de premier niveau et au total.
5. Montre l'arbre à la personne et attends son accord ou ses corrections. N'écris aucun cas à ce stade.
6. Après accord, enregistre l'arbre corrigé (decision_tree), puis ajoute les feuilles à l'inventaire, dans l'ordre du parcours (PATCH de l'étude avec la liste entière de l'inventaire) : clé F1, F2…, kind « chemin », libellé = le chemin en 200 caractères au plus (« Commande payée › stock suffisant › livraison express »), source = l'endroit où l'issue se décide. Feuille impossible ou hors périmètre : state excluded avec la raison.
```

### 3. Construction

```prompt
Construis les cas de l'étude Demetra <identifiant> à partir de son inventaire et de son arbre de décision. Mode d'emploi : {{origin}}/llms.txt (chapitres « cases », « coverage » et « complete »).

1. Lis l'étude (son arbre : champ decision_tree ; son inventaire) et GET …/coverage. Les points de kind « chemin » sont les feuilles de l'arbre, dans l'ordre du parcours. Si l'étude n'a ni arbre ni chemins, arrête-toi et demande l'arbre de décision avant d'écrire un cas.
2. Tire les dimensions des facteurs qui font varier le comportement (un réglage, un type d'élément, une erreur, une limite), jamais des cas eux-mêmes.
3. Écris un cas au moins par feuille, dans l'ordre des feuilles : number croissant dans cet ordre, family = la branche de premier niveau de l'arbre, titre qui dit le chemin en mots simples. Dans covers, cite la feuille et les points traversés. Les frontières (juste en dessous, juste au-dessus) et les erreurs d'une feuille sont des cas en plus, placés juste après le sien.
4. Un point qui n'est sur aucun chemin : un cas qui le cite, une exclusion motivée, ou to_confirm avec la question.
5. proof: observed seulement si un test ou une exécution le montre, cité dans references ; sinon asserted. N'invente ni source ni résultat.
6. Valide à blanc, dépose, puis lis GET …/coverage et GET …/checks : traite inventory_open, les combinaisons manquantes, dimension_echoes_cases et les écarts signalés.
7. Critère d'arrêt : inventory.open vaut 0, donc chaque feuille a son cas. Rends compte : nombre de feuilles, nombre de cas par famille, ce qui reste et pourquoi. Ne présente jamais une sélection d'exemples comme une étude complète. Tu ne rends aucun avis : la relecture est humaine.
```

### 4. Reprise

```prompt
Reprends l'étude Demetra <identifiant> là où elle s'est arrêtée. Mode d'emploi : {{origin}}/llms.txt (chapitre « complete »).

1. Ne repars pas de ta mémoire : lis l'étude (son arbre de décision, champ decision_tree), GET …/coverage (inventory.open_points) et GET …/checks.
2. Traite les points ouverts par lots de [20], dans l'ordre de l'inventaire, comme pour la construction : cas qui les citent dans covers, exclusion motivée ou question à confirmer. Garde l'ordre de l'arbre : le number d'un nouveau cas le place à côté des cas de sa branche, pas à la fin.
3. Si tu trouves un point de décision ou un chemin absent de l'inventaire, ajoute-le (PATCH de l'étude avec la liste entière de l'inventaire) avant d'écrire son cas, mets à jour l'arbre enregistré (decision_tree) et dis à la personne où il s'y place.
4. Termine par l'état des compteurs de l'inventaire et la liste de ce qui reste.
```

### 5. Contre-vérification

```prompt
Tu vérifies une étude Demetra que tu n'as pas construite : <identifiant>. Mode d'emploi : {{origin}}/llms.txt (chapitres « coverage » et « complete »). Un jeton en lecture seule (portée studies:read) suffit.

1. Lis d'abord les sources [à préciser], seules, et dresse ta propre liste de points de décision et ton propre arbre de décision.
2. Ensuite seulement, lis l'arbre de décision (decision_tree), l'inventaire et les cas de l'étude, et compare ton arbre au sien.
3. Rends la liste de ce qui manque ou cloche : points et chemins absents de l'inventaire, points couverts par un cas qui ne les illustre pas vraiment, exclusions mal motivées, frontières et erreurs non testées, cas rangés dans un ordre qui ne suit pas l'arbre.
4. N'écris rien dans l'étude sans l'accord de la personne. Tu ne rends aucun avis.
```
