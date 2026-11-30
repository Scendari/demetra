# Étude complète : relever tous les cas, pas une sélection

Version {{version}}.

## Pourquoi une IA s'arrête à mi-chemin

Une IA qui analyse un code ou un processus existant a tendance à déposer quelques cas représentatifs, à tirer les dimensions de ces mêmes cas, puis à conclure. La couverture affiche alors 100 % sans rien mesurer : rien ne lui disait où était la fin.

Demetra donne cette fin, en quatre phases :

1. **Arbre de décision** : relever dans les sources tout ce qui décide du comportement et le ranger en un arbre (chaque nœud une question que posent les sources, avec sa source ; chaque branche une réponse ; chaque feuille un chemin complet et son issue). Ce document est enregistré dans l'étude (champ `decision_tree`), relu par la personne, puis ses feuilles forment l'inventaire (champ `inventory`, chapitre `studies`). Tout cela **avant** d'écrire un cas.
2. **Construction** : un cas au moins par feuille, déposé dans l'ordre de l'arbre ; chaque feuille est couverte (`covers`), exclue avec sa raison, ou marquée à confirmer.
3. **Reprise** : quand le sujet dépasse une conversation, repartir de l'arbre enregistré et des feuilles encore ouvertes, pas de sa mémoire.
4. **Contre-vérification** : une autre session relit les sources sans regarder d'abord l'étude, dresse son propre arbre, et cherche les trous.

Le site rend le travail inachevé visible : `GET …/coverage` compte les points ouverts (`inventory.open`), `GET …/checks` signale `inventory_open` et une dimension qui recopie les cas (`dimension_echoes_cases`). Le travail est fini quand `inventory.open` vaut 0. Même alors, « couvert » veut dire « un cas le cite », pas « vérifié », et 100 % de couverture ne prouve pas que les sources ont toutes été relevées : seule la relecture humaine juge.

## Pourquoi un arbre avant les cas

Une liste à plat de conditions dit lesquelles existent, pas comment elles s'enchaînent. Une IA peut citer chaque condition dans un cas et laisser de côté des chemins entiers ; et elle dépose les cas dans l'ordre où elle lit les sources, pas dans celui où une personne les comprend.

L'arbre règle les deux. Le nombre de feuilles est connu avant le premier cas : déclarées dans l'inventaire, elles sont comptées par le site, et une feuille sans cas reste ouverte. Le parcours de l'arbre donne l'ordre des cas (`number`) et leur regroupement (`family`, la branche de premier niveau). Et une personne relit un arbre d'une page bien plus vite que cinquante cas : une branche oubliée se voit à ce moment-là, quand la corriger ne coûte rien.

L'arbre est un document gardé dans l'étude, pas un message de la conversation : la session qui construit les cas, celle qui reprend et celle qui contre-vérifie le relisent, et le relecteur le voit sur la page de couverture. Le site le garde tel quel ; il signale seulement un chemin de l'inventaire que le document ne nomme pas.

Ce que l'arbre ne règle pas : une branche que ni l'IA ni la personne n'ont vue manque aussi dans les cas. La contre-vérification reste utile.

## Les prompts à copier

Chaque prompt se donne à l'IA tel quel, après avoir rempli les crochets. Aucun ne contient de secret : le jeton reste dans la variable `DEMETRA_TOKEN` (chapitre `agents`). Pour la cible, écrivez soit `nouvelle étude « titre »`, soit `étude existante <identifiant>` : l'IA vérifie l'étude avant d'y écrire.

Les prompts conviennent à un code comme à un processus décrit dans des documents ; seule la façon d'énumérer change. Adaptez-les : ce sont des aides, pas une garantie.

### 1. Arbre de décision

```prompt
Mission : construire et documenter l'arbre de décision complet de [code, fonction, workflow ou processus], à partir de [sources accessibles : dépôt, fichiers, documents, règles métier], dans le périmètre [à préciser], pour [nouvelle étude « titre » | étude existante <identifiant>] sur Demetra, AVANT d'écrire le moindre cas. Mode d'emploi : {{origin}}/llms.txt — lis « Brancher une IA en sécurité », puis les chapitres « studies » et « complete ».

1. Liste les sources que tu peux réellement lire, avec leur version ou leur date, et ce qui est hors périmètre. S'il manque une source essentielle, demande-la avant de continuer.
2. Relève source par source, sans choisir d'exemples, tout ce qui décide du comportement. Pour du code : chaque condition, branche, exception, état et transition, paramètre et valeur limite. Pour un document : chaque phrase qui pose une condition, une exception, une obligation, un délai ou un seuil.
3. Range ce relevé en un arbre : chaque nœud est une question que les sources posent (« le montant dépasse-t-il le seuil ? »), avec sa source exacte (fichier et ligne, ou paragraphe) ; chaque branche une réponse ; chaque feuille un chemin complet avec son issue. Suis l'ordre dans lequel une personne raconterait le sujet : la question la plus structurante en premier ; sous chaque nœud, le déroulé normal d'abord, puis les variantes, puis les limites et les erreurs. Une règle qui ne s'enchaîne avec aucune autre forme sa propre branche de premier niveau.
4. Vérifie l'arbre contre ton relevé : chaque élément relevé est sur un nœud ou une feuille, sinon une branche manque ; chaque question a toutes ses réponses, y compris le « sinon » et l'erreur. Ne multiplie pas les facteurs indépendants : un facteur qui se combine avec tout sans changer le chemin (une devise, un canal) n'est pas un étage de l'arbre. Note-le comme future dimension.
5. Écris l'arbre en texte indenté (deux espaces par niveau), un nœud par ligne avec sa source, les feuilles numérotées dans l'ordre du parcours (F1, F2…) avec leur issue. Enregistre-le aussitôt dans l'étude (champ decision_tree ; crée l'étude si elle n'existe pas) : le travail ne doit pas dépendre de cette conversation.
6. Montre l'arbre à la personne, avec le nombre de feuilles par branche de premier niveau et au total, les sources non lues et les questions ouvertes. Attends son accord ou ses corrections. N'écris aucun cas à ce stade.
7. Après accord, enregistre l'arbre corrigé (decision_tree) et déclare l'inventaire de l'étude (PATCH avec la liste entière du champ inventory), dans l'ordre du parcours, une entrée par feuille : clé F1, F2…, kind « chemin », libellé = le chemin en 200 caractères au plus (« Commande payée › stock suffisant › livraison express »), source = l'endroit où l'issue se décide. Feuille hors périmètre : state excluded avec la raison. Feuille ambiguë ou contradictoire : state to_confirm avec la question à poser.
```

### 2. Construction

```prompt
Construis les cas de l'étude Demetra <identifiant> à partir de son inventaire et de son arbre de décision. Mode d'emploi : {{origin}}/llms.txt (chapitres « cases », « coverage » et « complete »).

1. Lis l'étude (son arbre : champ decision_tree ; son inventaire) et GET …/coverage. Les points de kind « chemin » sont les feuilles de l'arbre, dans l'ordre du parcours. Si l'étude n'a ni arbre ni chemins, arrête-toi et demande l'arbre de décision (prompt 1) avant d'écrire un cas.
2. Tire les dimensions des facteurs qui font varier le comportement (un réglage, un type d'élément, une erreur, une limite), jamais des cas eux-mêmes.
3. Écris un cas au moins par feuille, dans l'ordre des feuilles : number croissant dans cet ordre, family = la branche de premier niveau de l'arbre, titre qui dit le chemin en mots simples. Dans covers, cite la feuille. Les frontières (juste en dessous, juste au-dessus) et les erreurs d'une feuille sont des cas en plus, placés juste après le sien.
4. Un point de l'inventaire qui n'est pas un chemin : un cas qui le cite, une exclusion motivée, ou to_confirm avec la question.
5. proof: observed seulement si un test ou une exécution le montre, cité dans references ; sinon asserted. N'invente ni source ni résultat.
6. Valide à blanc, dépose, puis lis GET …/coverage et GET …/checks : traite inventory_open, les combinaisons manquantes, dimension_echoes_cases et les écarts signalés.
7. Critère d'arrêt : inventory.open vaut 0, donc chaque feuille a son cas. Rends compte : nombre de feuilles, nombre de cas par famille, ce qui reste et pourquoi. Ne présente jamais une sélection d'exemples comme une étude complète. Tu ne rends aucun avis : la relecture est humaine.
```

### 3. Reprise

```prompt
Reprends l'étude Demetra <identifiant> là où elle s'est arrêtée. Mode d'emploi : {{origin}}/llms.txt (chapitre « complete »).

1. Ne repars pas de ta mémoire : lis l'étude (son arbre de décision, champ decision_tree), GET …/coverage (inventory.open_points) et GET …/checks.
2. Traite les points ouverts par lots de [20], dans l'ordre de l'inventaire, comme pour la construction : cas qui les citent dans covers, exclusion motivée ou question à confirmer. Garde l'ordre de l'arbre : le number d'un nouveau cas le place à côté des cas de sa branche, pas à la fin.
3. Si tu trouves un point de décision ou un chemin absent de l'inventaire, ajoute-le (PATCH de l'étude avec la liste entière de l'inventaire) avant d'écrire son cas, mets à jour l'arbre enregistré (decision_tree) et dis à la personne où il s'y place.
4. Termine par l'état des compteurs de l'inventaire et la liste de ce qui reste.
```

### 4. Contre-vérification

```prompt
Tu vérifies une étude Demetra que tu n'as pas construite : <identifiant>. Mode d'emploi : {{origin}}/llms.txt (chapitres « coverage » et « complete »). Un jeton en lecture seule (portée studies:read) suffit.

1. Lis d'abord les sources [à préciser], seules, et dresse ton propre arbre de décision, chaque nœud avec sa source.
2. Ensuite seulement, lis l'arbre de décision (decision_tree), l'inventaire et les cas de l'étude, et compare ton arbre au sien.
3. Rends la liste de ce qui manque ou cloche : branches et chemins absents de l'arbre ou de l'inventaire, chemins couverts par un cas qui ne les illustre pas vraiment, exclusions mal motivées, frontières et erreurs non testées, cas rangés dans un ordre qui ne suit pas l'arbre.
4. N'écris rien dans l'étude sans l'accord de la personne. Tu ne rends aucun avis.
```
