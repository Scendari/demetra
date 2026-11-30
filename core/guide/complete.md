# Étude complète : relever tous les cas, pas une sélection

Version {{version}}.

## Pourquoi une IA s'arrête à mi-chemin

Une IA qui analyse un code ou un processus existant a tendance à déposer quelques cas représentatifs, à tirer les dimensions de ces mêmes cas, puis à conclure. La couverture affiche alors 100 % sans rien mesurer : rien ne lui disait où était la fin.

Demetra donne cette fin, en quatre phases :

1. **Cadrage** : l'IA questionne la personne jusqu'à avoir compris l'attendu, le périmètre, les sources et le vocabulaire, puis enregistre ce cadrage dans l'étude (champ `brief`, chapitre `studies`). Aucune analyse avant.
2. **Arbre de décision** : relever dans les sources tout ce qui décide du comportement et le ranger en un arbre (chaque nœud une question que posent les sources, avec sa source ; chaque branche une réponse ; chaque feuille un chemin complet et son issue). Ce document est enregistré dans l'étude (champ `decision_tree`), relu par la personne, puis ses feuilles forment l'inventaire (champ `inventory`). Tout cela **avant** d'écrire un cas.
3. **Construction** : un cas au moins par feuille, déposé dans l'ordre de l'arbre ; chaque feuille est couverte (`covers`), exclue avec sa raison, ou marquée à confirmer. Le même prompt reprend un travail interrompu : tout ce qu'il lui faut est dans l'étude.
4. **Contre-vérification** : une autre session relit les sources sans regarder d'abord l'étude, dresse son propre arbre, et cherche les trous.

Le site rend le travail inachevé visible : `GET …/coverage` compte les points ouverts (`inventory.open`), `GET …/checks` signale `inventory_open` et une dimension qui recopie les cas (`dimension_echoes_cases`). Le travail est fini quand `inventory.open` vaut 0. Même alors, « couvert » veut dire « un cas le cite », pas « vérifié », et 100 % de couverture ne prouve pas que les sources ont toutes été relevées : seule la relecture humaine juge.

## Pourquoi cadrer d'abord

Une IA à qui l'on dit « analyse ce code » choisit seule ce qui compte, où s'arrêter et comment nommer les choses. Le cadrage fixe cela avec la personne, par questions, avant toute analyse : ce que l'étude doit permettre de juger, ce qui est dedans et dehors, où sont les sources et laquelle fait foi, quels noms employer. Enregistré dans l'étude, il sert à toutes les sessions suivantes, et le relecteur y lit ce que l'étude prétend couvrir.

## Pourquoi un arbre avant les cas

Une liste à plat de conditions dit lesquelles existent, pas comment elles s'enchaînent. Une IA peut citer chaque condition dans un cas et laisser de côté des chemins entiers ; et elle dépose les cas dans l'ordre où elle lit les sources, pas dans celui où une personne les comprend.

L'arbre règle les deux. Le nombre de feuilles est connu avant le premier cas : déclarées dans l'inventaire, elles sont comptées par le site, et une feuille sans cas reste ouverte. Le parcours de l'arbre donne l'ordre des cas (`number`) et leur regroupement (`family`, la branche de premier niveau). Et une personne relit un arbre d'une page bien plus vite que cinquante cas : une branche oubliée se voit à ce moment-là, quand la corriger ne coûte rien.

L'arbre est un document gardé dans l'étude, pas un message de la conversation : la session qui construit les cas et celle qui contre-vérifie le relisent, et le relecteur le voit sur la page de couverture. Le site le garde tel quel ; il signale seulement un chemin de l'inventaire que le document ne nomme pas.

Ce que l'arbre ne règle pas : une branche que ni l'IA ni la personne n'ont vue manque aussi dans les cas. La contre-vérification reste utile.

## Garder les noms des sources

Une IA a tendance à traduire ou à reformuler les noms qu'elle trouve : un statut `RUNNING` devient « En exécution », une option `always_run` devient « Tourne toujours ». Le relecteur ne retrouve plus ce qu'il lit dans le code ou dans le document. La règle : un nom qui existe dans les sources (statut, paramètre, option, fonction, terme du métier) est repris **tel quel**, dans les clés comme dans les libellés ; l'explication va dans la définition, jamais à la place du nom. Le cadrage note les exceptions voulues par la personne.

## Les prompts à copier

Chaque prompt se donne à l'IA tel quel. Seul le premier a des crochets à remplir ; les suivants ne demandent que l'identifiant de l'étude, que l'IA donne à la fin du cadrage. Aucun ne contient de secret : le jeton reste dans la variable `DEMETRA_TOKEN` (chapitre `agents`).

Les prompts conviennent à un code comme à un processus décrit dans des documents ; seule la façon d'énumérer change. Adaptez-les : ce sont des aides, pas une garantie.

### 1. Cadrage

```prompt
Mission : cadrer avec moi une étude à réaliser sur Demetra, AVANT toute analyse. Cible : [nouvelle étude « titre » | étude existante <identifiant>]. Sujet, en une phrase : [à préciser]. Mode d'emploi : {{origin}}/llms.txt — lis « Brancher une IA en sécurité », puis les chapitres « studies » et « complete ».

1. Pose-moi des questions jusqu'à avoir compris, sans rien supposer : l'attendu (ce que l'étude doit permettre de comprendre, de juger ou de décider, et pour qui) ; l'objet étudié ; le périmètre (ce qui est dedans, ce qui est dehors, et pourquoi) ; les sources (où elles sont, leur version ou leur date, laquelle fait foi si elles se contredisent) ; le niveau de détail attendu ; les preuves disponibles (tests, exécutions) ; les relecteurs et ce qu'ils connaissent du sujet.
2. Pose peu de questions à la fois (cinq au plus), les plus structurantes d'abord. Si tu as accès aux sources, parcours-les avant de me questionner : tes questions portent sur ce que tu y vois, pas sur des généralités. Ne commence ni arbre ni cas.
3. Vérifie que tu peux réellement lire chaque source citée, et dis-moi ce qui te manque.
4. Vocabulaire : par défaut, les noms qui existent dans les sources (statuts, paramètres, options, fonctions, termes du métier) seront repris tels quels, sans traduction ni reformulation. Cite-moi ceux que tu as vus et demande-moi s'il y a des exceptions.
5. Quand tu n'as plus de question, écris le cadrage en texte simple, sous ces titres : Attendu, Objet, Périmètre (dedans, dehors), Sources, Vocabulaire, Niveau de détail, Preuves, Relecteurs, Questions ouvertes. Montre-le-moi et corrige-le jusqu'à mon accord.
6. Après mon accord, enregistre-le dans l'étude (champ brief ; crée l'étude si elle n'existe pas) et donne-moi l'identifiant de l'étude. Arrête-toi là.
```

### 2. Arbre de décision

```prompt
Construis et documente l'arbre de décision complet de l'étude Demetra <identifiant>, AVANT d'écrire le moindre cas. Mode d'emploi : {{origin}}/llms.txt (chapitres « studies » et « complete »).

1. Lis l'étude et son cadrage (champ brief) : attendu, périmètre, sources, vocabulaire. S'il n'y a pas de cadrage, arrête-toi et demande-le-moi (prompt 1). Liste les sources que tu peux réellement lire, avec leur version ou leur date ; s'il en manque une que le cadrage cite, dis-le avant de continuer.
2. Relève source par source, sans choisir d'exemples, tout ce qui décide du comportement dans le périmètre. Pour du code : chaque condition, branche, exception, état et transition, paramètre et valeur limite. Pour un document : chaque phrase qui pose une condition, une exception, une obligation, un délai ou un seuil.
3. Range ce relevé en un arbre : chaque nœud est une question que les sources posent (« le montant dépasse-t-il le seuil ? »), avec sa source exacte (fichier et ligne, ou paragraphe) ; chaque branche une réponse ; chaque feuille un chemin complet avec son issue. Suis l'ordre dans lequel une personne raconterait le sujet : la question la plus structurante en premier ; sous chaque nœud, le déroulé normal d'abord, puis les variantes, puis les limites et les erreurs. Une règle qui ne s'enchaîne avec aucune autre forme sa propre branche de premier niveau.
4. Vérifie l'arbre contre ton relevé : chaque élément relevé est sur un nœud ou une feuille, sinon une branche manque ; chaque question a toutes ses réponses, y compris le « sinon » et l'erreur. Ne multiplie pas les facteurs indépendants : un facteur qui se combine avec tout sans changer le chemin (une devise, un canal) n'est pas un étage de l'arbre. Note-le comme future dimension.
5. Écris l'arbre en texte indenté (deux espaces par niveau), un nœud par ligne avec sa source, les feuilles numérotées dans l'ordre du parcours (F1, F2…) avec leur issue. Emploie les noms des sources tels quels. Enregistre-le aussitôt dans l'étude (PATCH avec decision_tree) : le travail ne doit pas dépendre de cette conversation.
6. Montre-moi l'arbre, avec le nombre de feuilles par branche de premier niveau et au total, les sources non lues et les questions ouvertes. Attends mon accord ou mes corrections. N'écris aucun cas à ce stade.
7. Après mon accord, enregistre l'arbre corrigé (decision_tree) et déclare l'inventaire de l'étude (PATCH avec la liste entière du champ inventory), dans l'ordre du parcours, une entrée par feuille : clé F1, F2…, kind « chemin », libellé = le chemin en 200 caractères au plus (« Commande payée › stock suffisant › livraison express »), source = l'endroit où l'issue se décide. Feuille hors périmètre : state excluded avec la raison. Feuille ambiguë ou contradictoire : state to_confirm avec la question à poser.
```

### 3. Construction

```prompt
Construis les cas de l'étude Demetra <identifiant> à partir de son cadrage, de son arbre de décision et de son inventaire. Ce prompt sert aussi à reprendre un travail interrompu. Mode d'emploi : {{origin}}/llms.txt (chapitres « cases », « coverage » et « complete »).

1. Ne pars pas de ta mémoire : lis l'étude (cadrage : champ brief ; arbre : champ decision_tree ; inventaire), GET …/coverage et GET …/checks. Les points de kind « chemin » sont les feuilles de l'arbre, dans l'ordre du parcours. Si l'étude n'a ni arbre ni chemins, arrête-toi et demande-moi l'arbre de décision (prompt 2). Si des cas existent déjà, ne les refais pas : continue avec les feuilles encore ouvertes (inventory.open_points).
2. Noms : reprends tels quels les noms des sources (statuts, paramètres, options, fonctions, termes du métier), dans les clés comme dans les libellés (label). Ne traduis et ne reformule aucun nom : un statut RUNNING reste RUNNING, une option always_run reste always_run. L'explication va dans la définition (text) ou dans une note, pas à la place du nom. Seules exceptions : celles que le cadrage prévoit.
3. Tire les dimensions des facteurs qui font varier le comportement (un réglage, un type d'élément, une erreur, une limite), jamais des cas eux-mêmes.
4. Écris un cas au moins par feuille, dans l'ordre des feuilles, par lots de [20] : number croissant dans cet ordre, family = la branche de premier niveau de l'arbre, titre qui dit le chemin en mots simples. Dans covers, cite la feuille. Les frontières (juste en dessous, juste au-dessus) et les erreurs d'une feuille sont des cas en plus, placés juste après le sien. Un cas ajouté plus tard prend un number qui le place à côté des cas de sa branche, pas à la fin.
5. Un point de l'inventaire qui n'est pas un chemin : un cas qui le cite, une exclusion motivée, ou to_confirm avec la question.
6. Si tu trouves un chemin absent de l'arbre : ajoute-le à l'inventaire (PATCH avec la liste entière), mets à jour l'arbre enregistré (decision_tree) et dis-moi où il s'y place, avant d'écrire son cas.
7. proof: observed seulement si un test ou une exécution le montre, cité dans references ; sinon asserted. N'invente ni source ni résultat.
8. Valide à blanc, dépose, puis lis GET …/coverage et GET …/checks : traite inventory_open, les combinaisons manquantes, dimension_echoes_cases et les écarts signalés.
9. Critère d'arrêt : inventory.open vaut 0, donc chaque feuille a son cas. Rends compte : nombre de feuilles, nombre de cas par famille, ce qui reste et pourquoi. Ne présente jamais une sélection d'exemples comme une étude complète. Tu ne rends aucun avis : la relecture est humaine.
```

### 4. Contre-vérification

```prompt
Tu vérifies une étude Demetra que tu n'as pas construite : <identifiant>. Mode d'emploi : {{origin}}/llms.txt (chapitres « coverage » et « complete »). Un jeton en lecture seule (portée studies:read) suffit.

1. Lis le cadrage de l'étude (champ brief) : il te donne l'attendu, le périmètre et les sources. Ne regarde pas encore son arbre, son inventaire ni ses cas.
2. Lis les sources, seules, et dresse ton propre arbre de décision, chaque nœud avec sa source.
3. Ensuite seulement, lis l'arbre de décision (decision_tree), l'inventaire et les cas de l'étude, et compare ton arbre au sien.
4. Rends la liste de ce qui manque ou cloche : branches et chemins absents de l'arbre ou de l'inventaire, chemins couverts par un cas qui ne les illustre pas vraiment, exclusions mal motivées, frontières et erreurs non testées, cas rangés dans un ordre qui ne suit pas l'arbre, noms traduits ou reformulés par rapport aux sources, écarts avec le cadrage.
5. N'écris rien dans l'étude sans mon accord. Tu ne rends aucun avis.
```
