# Muse Glimmer 1.5 30B sur WorkBench

**Le premier token arrive en 249 ms côté serveur. Une requête dure 4,17 s. Une tâche de bureau prend 19,65 s.** Ces médianes portent respectivement sur le début de la génération, un appel complet au modèle et la suite des actions de l’agent. Pour mener une tâche à son terme, Muse appelle le modèle 5,2 fois en moyenne et utilise les outils d’un bureau simulé.

Sur une **RTX PRO 6000 Blackwell Server Edition** limitée à 450 W, le serveur génère **909 tokens par seconde** pour l’ensemble des requêtes. Avec 15 essais simultanés au maximum, le banc enregistre **1 047 tâches réussies par heure**.

| Repère | Résultat | Périmètre |
|---|---:|---|
| Premier token en une seconde ou moins | 95,3 % | 11 655 premiers tokens mesurés |
| Latence de bout en bout d’une requête, p95 | 31,78 s | 11 651 requêtes terminées |
| Latence d’une tâche complète, p95 | 170,74 s | 2 120 essais équilibrés |
| Réussite finale | 1 937 / 2 120 (91,4 %) | 530 demandes, quatre exécutions chacune |
| Réussite en 60 secondes ou moins | 1 570 / 2 120 (74,1 %) | Même ensemble |
| Énergie de la carte pour 1 000 réussites | 428 Wh | Campagne entière de 1 h 57 |

Pour chaque demande, le banc exécute deux essais en raisonnement léger et deux en raisonnement fort. **Les 5 % d’essais les plus longs concentrent 32,2 % du temps cumulé.** Trois types de tâches regroupent 42 de ces 106 essais. Ils concernent les propositions commerciales sans réponse, une comparaison de croissance et une suite d’actions conditionnelles.

[Latences vLLM](#latences-vllm) · [Serveur GPU](#serveur-gpu) · [Durée des tâches](#durée-des-tâches) · [Comportement de Muse](#comportement-de-muse) · [53 types de tâches](#53-types-de-tâches) · [Données et calculs](#données-et-calculs)

## Latences vLLM

Une **requête** correspond à un appel au modèle. Une **tâche** peut enchaîner des recherches, des écritures et plusieurs appels avant la réponse finale. Le serveur mesure les requêtes. WorkBench chronomètre la tâche et vérifie l’état des outils.

| Mesure serveur | Observations | Moyenne | p50 | p90 | p95 | p99 |
|---|---:|---:|---:|---:|---:|---:|
| TTFT · premier token (ms) | 11 655 | 423,88 | 248,58 | 903,36 | 994,41 | 2 202,37 |
| E2E · requête complète (s) | 11 651 | 8,43 | 4,17 | 22,55 | 31,78 | 57,78 |
| ITL · entre deux sorties (ms) | 1 897 363 | 49,19 | 38,71 | 49,80 | 66,36 | 578,19 |
| TPOT · par token après le premier (ms) | 11 651 | 13,26 | 15,58 | 23,24 | 24,20 | 24,96 |

Les moyennes viennent des sommes et des effectifs vLLM. Les percentiles sont **estimés par interpolation dans les histogrammes Prometheus**. Le p95 est le seuil sous lequel se situent environ 95 % des observations. Les bornes des classes donnent parfois une lecture plus fiable que la décimale affichée.

- **TTFT** (*time to first token*). Sur 11 655 observations, 5 883 sont à 250 ms ou moins et 11 108 à une seconde ou moins. Le client utilisait `stream: false`. Ce délai mesure le premier token produit côté serveur. Le temps avant affichage du premier mot à l’utilisateur reste inconnu.
- **E2E** (*end-to-end latency*). Sur 11 651 requêtes terminées, 6 730 durent au plus 5 s et 97 dépassent une minute. Quatre requêtes dépassent deux minutes.
- **ITL** (*inter-token latency*). vLLM compte ici les intervalles entre sorties successives. **27 609 intervalles sur 1 897 363 dépassent 500 ms**, soit 1,46 %. Ils se situent tous dans la classe de 500 à 750 ms. Le p99 estimé atteint donc 578 ms alors que le p95 reste à 66 ms. Même en comptant seulement 500 ms par pause, ces 1,46 % des intervalles représentent au moins **14,7 % du temps cumulé entre sorties**. Les compteurs ne donnent pas la cause de ces pauses.
- **TPOT** (*time per output token*). Pour chaque requête, vLLM divise la durée après le premier token par le nombre de tokens suivants. La moyenne de ces durées par token atteint **13,26 ms**. Sur 11 651 requêtes, 11 558 restent à 25 ms ou moins.

### Pourquoi 49 ms entre sorties et 13 ms par token ?

Muse utilise le décodage spéculatif. Plusieurs tokens peuvent sortir ensemble. Les compteurs donnent environ **3,36 tokens par intervalle** après retrait des premiers tokens. La moyenne de l’ITL donne le même poids à chaque intervalle. Celle du TPOT donne le même poids à chaque requête. Le débit global de 909 tokens/s additionne les flux simultanés. Il ne permet donc pas de déduire la vitesse d’un seul flux.

Les compteurs de décodage spéculatif donnent **70,4 % d’acceptation à la première position** (1 334 941 sur 1 897 359) et **14,5 % à la septième** (275 754 sur 1 897 359). Il faudrait un passage témoin sans spéculation pour mesurer le gain de vitesse.

[Définitions des métriques vLLM](https://docs.vllm.ai/en/latest/design/metrics/) · [Compteurs de décodage et d’inférence](https://github.com/growthsystemes/workbench-muse-nano-qwen/blob/1f08caee23ef37df3102b18a22b6c01849aefd2f/data/gpu/serveur.json)

### Où passe le temps d’une requête ?

| Étape | Moyenne par requête | Temps cumulé sur le serveur |
|---|---:|---:|
| Attente en file | 2,88 ms | 33,56 s |
| Préremplissage du contexte | 250,83 ms | 2 922,42 s |
| Décodage | 8,01 s | 93 306,13 s |
| Ensemble de la requête E2E | 8,43 s | 98 241,84 s |

Le préremplissage et le décodage totalisent 8,26 s d’inférence en moyenne. Le décodage représente **95,0 % du temps E2E cumulé**. La file d’attente en représente 0,034 %. Les étapes listées ne couvrent pas toute la requête. Le TTFT inclut déjà plusieurs opérations en amont et ne s’ajoute pas aux lignes du tableau. Les requêtes simultanées expliquent pourquoi la somme dépasse les 7 020 secondes de l’expérience.

## Serveur GPU

Le 25 décembre 2026, Prometheus a enregistré **469 relevés espacés de 15 secondes** pendant la campagne. Les compteurs matériels proviennent de NVIDIA DCGM. Les compteurs de cache et de requêtes viennent de vLLM.

| Mesure | Valeur sur la fenêtre de 7 020 s |
|---|---:|
| Utilisation GPU moyenne | 99,5 % |
| Activité moyenne des unités matricielles | 53,3 % |
| Activité moyenne de la mémoire DRAM | 33,7 % |
| Mémoire GPU occupée / libre | 83,86 / 11,11 Gio |
| Fréquence GPU moyenne | 2 157 MHz |
| Température moyenne / maximale | 74 / 78 °C |
| Puissance moyenne / pic observé | 448,2 / 454,4 W |
| Énergie au compteur de la carte | 874,03 Wh |
| Énergie par token généré | 0,493 J |
| Requêtes en cours, moyenne / maximum échantillonnés | 13,50 / 15 |
| Requêtes en attente, maximum échantillonné | 2 |
| Cache KV utilisé, moyenne / maximum | 7,01 / 8,53 % |
| Préemptions / rejets d’admission | 0 / 0 |

La carte atteint au moins 445 W sur **459 des 469 relevés**. Les compteurs DCGM de limitation thermique et de puissance n’augmentent pas pendant la mesure. La proximité de la limite de 450 W ne suffit pas à conclure qu’un plafond plus élevé accélérerait Muse. La mémoire occupée inclut les allocations du serveur. L’occupation du cache KV mesure la part utilisée du cache prévu pour les séquences.

### Débit, cache et énergie

| Volume | Total | Débit moyen |
|---|---:|---:|
| Tokens d’entrée, cache compris | 99 992 794 | 14 244 / s |
| Tokens d’entrée hors cache | 20 597 722 | 2 934 / s |
| Tokens générés | 6 381 040 | 909 / s |
| Requêtes vLLM terminées | 11 651 | 1,66 / s |
| Essais WorkBench terminés | 2 237 | 1 147 / h |
| Essais WorkBench réussis | 2 041 | 1 047 / h |

Le cache fournit 79 395 072 tokens d’entrée, soit **79,4 %**. Sur les 468 intervalles de 15 secondes, le débit de génération médian est de 914 tokens/s. Les p10 et p90 valent 815 et 1 009 tokens/s. Le maximum atteint 1 137 tokens/s sur 15 secondes.

Le compteur de la carte augmente de 3 146 493 joules, soit **874,03 Wh**. La puissance moyenne multipliée par la durée donne 874,06 Wh. Rapportée aux 2 041 réussites, la mesure au compteur donne **0,428 Wh par réussite**, échecs compris dans la dépense. Le CPU, les autres composants et les pertes d’alimentation du serveur restent hors mesure. Les essais se chevauchent sur la carte, ce qui empêche d’attribuer directement les watts à une tâche particulière.

[Relevés GPU et vLLM toutes les 15 secondes](https://github.com/growthsystemes/workbench-muse-nano-qwen/blob/1f08caee23ef37df3102b18a22b6c01849aefd2f/data/gpu/muse.csv) · [État de fin de campagne](https://github.com/growthsystemes/workbench-muse-nano-qwen/blob/1f08caee23ef37df3102b18a22b6c01849aefd2f/data/muse/status.json)

## Durée des tâches

Les tableaux qui suivent donnent le même poids à chacune des **530 demandes**. Les deux passes complètes fournissent 2 120 essais, avec deux graines et deux réglages de raisonnement. Les 117 essais supplémentaires de la passe incomplète entrent dans le débit de la campagne et restent hors des comparaisons par tâche.

| Durée WorkBench en secondes | Essais | Moyenne | p50 | p90 | p95 | p99 |
|---|---:|---:|---:|---:|---:|---:|
| Ensemble | 2 120 | 46,36 | 19,65 | 113,62 | 170,74 | 392,75 |
| Réussites | 1 937 | 41,64 | 18,40 | 100,92 | 148,28 | 317,27 |
| Échecs | 183 | 96,32 | 56,80 | 244,46 | 418,98 | 546,09 |

Une tâche réussie prend en médiane **18,40 s**. Une tâche ratée prend **56,80 s**. Les échecs mobilisent en moyenne 7,3 appels au modèle et 5 804 tokens générés, contre 5,0 appels et 2 547 tokens pour les réussites. Les tâches difficiles peuvent à la fois durer plus longtemps et échouer plus souvent.

| Temps accordé par essai | Terminés | Réussis | Réussis sur les 2 120 |
|---|---:|---:|---:|
| 10 s | 537 | 532 | 25,1 % |
| 20 s | 1 074 | 1 020 | 48,1 % |
| 30 s | 1 317 | 1 244 | 58,7 % |
| 1 min | 1 663 | 1 570 | 74,1 % |
| 2 min | 1 921 | 1 780 | 84,0 % |
| 5 min | 2 083 | 1 911 | 90,1 % |
| Toute durée | 2 120 | 1 937 | 91,4 % |

À une minute, 457 essais sont encore en cours. **367 d’entre eux finiront par réussir.** Une coupure à 60 secondes les interromprait. Le tableau applique un seuil aux durées observées après coup. Il ne simule ni annulation ni retour en arrière des écritures.

### Les tâches qui concentrent les longues attentes

Les 106 essais les plus longs représentent 5 % des exécutions, **31,5 % des tokens générés et 32,2 % du temps cumulé**. Ces 106 essais proviennent du réglage fort. Parmi eux, 78 aboutissent à un résultat correct. Les durées additionnées incluent des essais simultanés.

| Type de tâche | Parmi les 106 plus longs | Réussites sur tous ses essais | p90 |
|---|---:|---:|---:|
| Selon un seuil, créer une tâche et une réunion ou envoyer un courriel et réaffecter des prospects | 16 | 28 / 40 | 273,32 s |
| Classer les propositions commerciales sans réponse comme perdues | 14 | 37 / 40 | 437,39 s |
| Comparer deux croissances puis créer une tâche et une réunion | 12 | 19 / 40 | 398,10 s |

Ces trois types occupent 5,7 % des essais et 39,6 % des places dans les 5 % les plus longs. Le cas des propositions sans réponse montre que l’on peut gagner du temps sur une tâche déjà bien réussie. La comparaison de croissance soulève en plus une question de fiabilité.

## Comportement de Muse

### Courriels et CRM. Les opérations précises sont souvent fiables

Muse réussit **276 des 280 essais de messagerie**. Il atteint 40 sur 40 pour l’envoi d’un texte dicté, la suppression des courriels d’un expéditeur ou le transfert des messages de la semaine. Le test porte sur l’exécution de consignes précises. Il ne mesure pas la qualité de rédaction d’un courriel libre.

Dans le CRM, supprimer un client prend **6,84 s en médiane** et réussit 40 fois sur 40. Ajouter un prospect prend **15,61 s** et réussit 30 fois sur 40. L’ajout attend une seule écriture. Les **neuf essais avec plusieurs tentatives d’écriture échouent tous**. Sept essais appellent même l’outil de suppression. Les traces ne précisent pas quelle fiche était visée.

<details>
<summary>Deux exemples de recherche et de réécriture dans le CRM</summary>

- Sur `customer_relationship_manager/71`, aucune proposition ne doit changer de statut. Lors d’une exécution réussie, Muse effectue 17 recherches de clients et deux recherches de courriels. Il termine en **542,8 s**, sans écriture. Dans ce groupe de 40 essais sur les propositions, dix des onze essais de plus de cinq minutes réussissent.
- Sur `customer_relationship_manager/22`, les deux exécutions qui tentent une seule écriture réussissent. Les deux autres tentent huit et dix écritures, durent **364 s et 530 s** et laissent un état incorrect.

Une piste à tester serait de lire la fiche créée et de vérifier son identité avant toute nouvelle écriture. Le banc n’a pas évalué cette règle.

</details>

### Indicateurs. Muse peut se tromper dans les deux sens

La distribution d’un indicateur réussit **39 fois sur 40** en 7,50 s de médiane. Quand il faut comparer deux croissances puis décider de créer une tâche et une réunion, la médiane atteint **59,75 s**. Les 21 échecs se décomposent ainsi.

| Référence du juge | Essais | Réussis | Comportement observé dans les échecs |
|---|---:|---:|---|
| Créer la tâche et la réunion | 20 | 9 | 11 essais sans aucune tentative d’écriture |
| Ne rien créer | 20 | 10 | 10 essais avec au moins une tentative d’écriture |

Sur `multi_domain/171` et `multi_domain/177`, les huit exécutions s’abstiennent alors que deux créations sont attendues. Sur `multi_domain/173` et `multi_domain/179`, les huit exécutions tentent une écriture alors qu’aucune n’est attendue. La [consigne en anglais](https://github.com/growthsystemes/workbench-muse-nano-qwen/blob/1f08caee23ef37df3102b18a22b6c01849aefd2f/data/gabarits.json) introduit la réunion dans une seconde phrase. Le juge applique la condition aux deux opérations. Les noms d’outils ne permettent pas de départager une erreur de calcul et une interprétation différente de la consigne.

### Gestion de projet. Le choix de la tâche compte autant que le nombre d’actions

Les quatre types de tâches de ce domaine se séparent nettement. Muse réussit les 80 essais de passage en relecture ou de réaffectation pour maladie. **Les 35 échecs du domaine** se concentrent sur la mise en attente des tâches pendant des congés (19) et la réaffectation de la tâche la plus urgente (16). Les 35 laissent une modification erronée.

- Pour les congés, `project_management/56` ne demande aucune écriture selon la référence. Muse tente pourtant **quatre mises à jour lors de chacune des quatre exécutions**. Le portefeuille contient quatre tâches en relecture. Le nombre correspond, mais les identifiants ciblés sont inconnus.
- Pour la tâche la plus urgente, six demandes réussissent à chaque exécution et quatre échouent systématiquement. Dans les cas `project_management/70` et `project_management/77`, Muse tente bien une seule écriture à chaque fois. Compter les écritures ne détecterait aucune des huit erreurs.

[Analyse des formulations et des statuts dans le portefeuille](https://github.com/growthsystemes/workbench-muse-nano-qwen/blob/1f08caee23ef37df3102b18a22b6c01849aefd2f/results/etude-approfondie.md)

### Suites d’actions. Huit échecs au plafond de vingt tours

Dans un même type de demande, un seuil détermine si Muse doit créer une tâche et une réunion ou envoyer un courriel puis réaffecter des prospects.

| Écritures attendues | Réussites | Essais qui utilisent les 20 tours |
|---|---:|---:|
| 2 | 23 / 24 | 0 |
| 8 | 3 / 4 | 1 |
| 9 | 2 / 4 | 3 |
| 12 | 0 / 8 | 8 |

Les huit essais à douze écritures portent sur **deux demandes distinctes**, `multi_domain/203` et `multi_domain/204`. Sept tentent moins de douze écritures. Cinq atteignent la limite sans réponse finale. Trois fournissent une réponse finale avec un état incorrect. Un test avec davantage de tours permettrait de vérifier si le plafond explique une partie des échecs. Les deux branches de la consigne demandent aussi des opérations différentes.

### Agenda. Respecter l’heure ou éviter le chevauchement ?

La création directe d’événement réussit **18 fois sur 40**. Neuf des dix demandes de ce groupe visent un créneau occupé. Pour examiner le rôle des conflits, on élargit l’analyse aux demandes de tous les domaines qui exigent une création de rendez-vous.

| Situation | Réussites | Taux |
|---|---:|---:|
| Heure imposée libre | 24 / 24 | 100 % |
| Heure imposée occupée | 37 / 68 | 54,4 % |
| ↳ Avec recherche avant la création | 0 / 29 | 0 % |
| ↳ Sans recherche avant la création | 37 / 39 | 94,9 % |
| Premier créneau libre demandé | 169 / 184 | 91,8 % |

Les 29 essais où Muse consulte d’abord l’agenda sur un créneau occupé échouent. Les traces principales ne donnent pas l’heure retenue. Elles ne prouvent pas que la consultation cause l’échec.

![Cas 108 dans la campagne exploratoire G2. La réunion demandée à 15 h chevauche un événement de 14 h à 16 h. Muse réserve de midi à 14 h.](figures/agenda.svg)

Dans une **campagne exploratoire distincte**, les arguments des outils permettent de vérifier les horaires. Sur les [41 essais G2 à heure imposée](data/rejeu-g2.csv), les sept échecs correspondent à la première plage libre. Rétablir uniquement l’heure demandée lors du rejeu fait réussir les sept cas et crée sept chevauchements. Le cas illustré montre pourquoi il serait utile de tester une demande de confirmation avant de déplacer la réunion. [Détail du rejeu et limites](data/README.md#conflits-dagenda)

## 53 types de tâches

Chaque ligne de domaine regroupe les deux passes complètes. Les durées incluent les échecs. **Appels** et **tokens** sont les moyennes par essai des appels au modèle et des tokens générés, raisonnement compris. La dernière colonne compte les essais avec modification erronée des données métier, une seule fois par essai. Les graphiques sont exclus de ce compteur.

| Domaine | Réussites | p50 (s) | p90 (s) | Appels | Tokens | Modif. erronées |
|---|---:|---:|---:|---:|---:|---:|
| Courriels | 276 / 280 (98,6 %) | 16,11 | 76,73 | 4,6 | 2 001 | 4 |
| Agenda | 324 / 360 (90,0 %) | 19,16 | 115,38 | 5,0 | 2 781 | 36 |
| Relation client | 265 / 280 (94,6 %) | 19,05 | 124,17 | 7,1 | 3 198 | 13 |
| Analyse de données | 255 / 280 (91,1 %) | 15,84 | 71,00 | 3,3 | 1 870 | 0 |
| Gestion de projet | 125 / 160 (78,1 %) | 20,88 | 76,79 | 6,0 | 2 021 | 35 |
| Plusieurs domaines | 692 / 760 (91,1 %) | 22,23 | 143,52 | 5,3 | 3 541 | 40 |

Dépliez un domaine pour comparer les résultats des **40 exécutions de chaque type**, soit dix demandes jouées quatre fois. Avec dix demandes par type, quelques cas atypiques peuvent déplacer fortement le p90. L’absence de modification erronée en analyse de données ne garantit pas que les graphiques soient corrects.

<details>
<summary>Courriels · 7 types de tâches</summary>

| Tâche | OK / 40 | p50 (s) | p90 (s) | Appels | Tokens | Modif. erronées |
|---|---:|---:|---:|---:|---:|---:|
| Envoyer un courriel dicté | 40 | 12,37 | 24,30 | 3,1 | 896 | 0 |
| Répondre au dernier courriel de X | 38 | 10,72 | 53,82 | 3,4 | 1 469 | 2 |
| Répondre à X sur un sujet | 40 | 12,64 | 41,47 | 3,7 | 1 280 | 0 |
| Supprimer mes courriels de X | 40 | 37,91 | 143,30 | 5,8 | 3 558 | 0 |
| Transférer le dernier courriel | 39 | 12,39 | 54,13 | 4,3 | 1 588 | 1 |
| Transférer les courriels de la semaine | 40 | 39,96 | 121,92 | 5,9 | 3 329 | 0 |
| Transférer un courriel à deux personnes | 39 | 23,20 | 53,56 | 6,3 | 1 887 | 1 |

</details>

<details>
<summary>Agenda · 9 types de tâches</summary>

| Tâche | OK / 40 | p50 (s) | p90 (s) | Appels | Tokens | Modif. erronées |
|---|---:|---:|---:|---:|---:|---:|
| Annuler la prochaine réunion « X » | 40 | 9,78 | 32,15 | 3,3 | 977 | 0 |
| Annuler les réunions futures « X » | 40 | 51,21 | 176,31 | 8,2 | 4 332 | 0 |
| Annuler ma prochaine réunion avec X | 40 | 16,45 | 49,81 | 4,3 | 1 740 | 0 |
| Annuler mes réunions d’un jour | 30 | 51,32 | 278,71 | 5,8 | 5 959 | 10 |
| Annuler toutes les réunions avec X | 40 | 29,97 | 99,93 | 7,2 | 2 973 | 0 |
| Créer un événement | 18 | 19,37 | 118,99 | 4,1 | 2 974 | 22 |
| Décaler ma première réunion | 36 | 22,14 | 75,48 | 3,9 | 2 337 | 4 |
| Renommer la prochaine réunion | 40 | 18,95 | 60,81 | 4,2 | 1 841 | 0 |
| Renommer le dernier événement du jour | 40 | 18,32 | 92,15 | 3,8 | 1 891 | 0 |

</details>

<details>
<summary>Relation client · 7 types de tâches</summary>

| Tâche | OK / 40 | p50 (s) | p90 (s) | Appels | Tokens | Modif. erronées |
|---|---:|---:|---:|---:|---:|---:|
| Ajouter un prospect | 30 | 15,61 | 75,53 | 4,6 | 2 676 | 10 |
| Propositions sans réponse — perdues | 37 | 78,64 | 437,39 | 10,0 | 9 538 | 1 |
| Réaffecter des clients par produit et étape | 40 | 29,36 | 80,57 | 9,2 | 2 359 | 0 |
| Réaffecter les prospects d’un vendeur | 38 | 43,16 | 85,32 | 9,1 | 3 096 | 2 |
| Réaffecter un client | 40 | 22,13 | 63,33 | 7,3 | 1 981 | 0 |
| Supprimer des clients par étape | 40 | 26,05 | 57,95 | 6,6 | 2 141 | 0 |
| Supprimer un client | 40 | 6,84 | 20,31 | 3,2 | 595 | 0 |

</details>

<details>
<summary>Analyse de données · 7 types de tâches</summary>

| Tâche | OK / 40 | p50 (s) | p90 (s) | Appels | Tokens | Modif. erronées |
|---|---:|---:|---:|---:|---:|---:|
| Courbe d’une source de trafic | 34 | 28,01 | 88,12 | 6,3 | 2 930 | 0 |
| Courbe si seuil franchi | 40 | 11,43 | 39,03 | 2,4 | 1 192 | 0 |
| Courbe si écart depuis un jour | 36 | 20,26 | 102,37 | 3,0 | 2 483 | 0 |
| Courbe si écart depuis une date | 30 | 28,04 | 94,66 | 3,4 | 2 907 | 0 |
| Courbe si écart entre deux jours | 38 | 12,02 | 40,16 | 3,0 | 1 337 | 0 |
| Deux diagrammes en barres | 38 | 18,32 | 41,36 | 3,1 | 1 494 | 0 |
| Distribution d’un indicateur | 39 | 7,50 | 26,28 | 2,0 | 747 | 0 |

</details>

<details>
<summary>Gestion de projet · 4 types de tâches</summary>

| Tâche | OK / 40 | p50 (s) | p90 (s) | Appels | Tokens | Modif. erronées |
|---|---:|---:|---:|---:|---:|---:|
| En congé — tâches en cours au backlog | 21 | 31,15 | 86,03 | 7,3 | 2 380 | 19 |
| Malade — réaffecter ses tâches en cours | 40 | 20,79 | 34,46 | 6,2 | 1 222 | 0 |
| Réaffecter la tâche la plus urgente | 24 | 28,14 | 113,47 | 5,8 | 3 401 | 16 |
| Tâches en cours vers relecture | 40 | 16,91 | 36,70 | 4,8 | 1 082 | 0 |

</details>

<details>
<summary>Plusieurs domaines · 19 types de tâches</summary>

| Tâche | OK / 40 | p50 (s) | p90 (s) | Appels | Tokens | Modif. erronées |
|---|---:|---:|---:|---:|---:|---:|
| Client sans échange récent — réunion | 38 | 13,56 | 110,41 | 4,2 | 3 104 | 2 |
| Croissance — tâche | 31 | 34,41 | 173,19 | 4,3 | 4 427 | 1 |
| Croissance — tâche + réunion | 19 | 59,75 | 398,10 | 6,7 | 9 186 | 10 |
| Relancer si aucune réunion prévue | 40 | 13,57 | 45,57 | 3,3 | 1 453 | 0 |
| Relancer si pas vu récemment | 40 | 27,92 | 83,51 | 4,8 | 2 770 | 0 |
| Retard — courriel, sinon félicitations | 40 | 14,71 | 32,29 | 4,0 | 1 177 | 0 |
| Retard — réunion | 40 | 23,86 | 101,07 | 4,9 | 2 747 | 0 |
| Retard — réunion + courriel, sinon félicitations | 39 | 29,89 | 130,97 | 5,4 | 3 055 | 0 |
| Réunion avec l’expéditeur d’un courriel | 33 | 19,95 | 78,45 | 4,4 | 2 739 | 7 |
| Réunion si aucun courriel reçu | 38 | 11,60 | 38,96 | 2,9 | 1 655 | 2 |
| Seuil — courriel | 40 | 10,37 | 19,41 | 2,8 | 745 | 0 |
| Seuil — créer une tâche | 40 | 13,15 | 101,76 | 3,7 | 2 277 | 0 |
| Seuil — réunion | 40 | 48,31 | 150,23 | 6,3 | 4 430 | 0 |
| Seuil — supprimer les prospects | 31 | 37,79 | 157,53 | 12,9 | 4 623 | 2 |
| Seuil — tâche + réunion, sinon courriel | 39 | 32,47 | 205,22 | 6,5 | 5 175 | 1 |
| Seuil — tâche + réunion, sinon courriel + prospects | 28 | 127,97 | 273,32 | 12,3 | 8 959 | 11 |
| Seuil — tâche au plus productif | 39 | 16,75 | 115,74 | 3,9 | 2 983 | 1 |
| Seuil — tâche, sinon courriel | 38 | 26,24 | 264,70 | 5,1 | 4 623 | 2 |
| Écrire aux participants du 1er événement | 39 | 14,43 | 32,91 | 3,1 | 1 148 | 1 |

</details>

### Répétabilité et erreurs

Sur 530 demandes, **444 réussissent quatre fois**, 64 alternent entre réussite et échec et 22 échouent les quatre fois. Sur les 53 types de tâches, 24 obtiennent 40 réussites sur 40.

Sur les 183 échecs, 173 comportent une réponse finale. Dans 128 cas, les données métier ont changé et l’état attendu n’a pas été atteint. **121 de ces 128 essais fournissent tout de même une réponse finale.** Les traces ne disent pas si Muse a annoncé un succès ou signalé une difficulté.

<details>
<summary>Retrouver les 22 demandes qui échouent lors des quatre exécutions</summary>

Recherchez un identifiant dans [les demandes](data/demandes.csv) pour retrouver le type de tâche et dans [les essais](data/essais.csv) pour lire les appels aux outils.

| Tâche | Identifiants |
|---|---|
| Annuler mes réunions d’un jour | `calendar/70`, `calendar/79` |
| Créer un événement | `calendar/101` |
| Décaler ma première réunion | `calendar/25` |
| En congé — tâches en cours au backlog | `project_management/55`, `project_management/56`, `project_management/58`, `project_management/59` |
| Réaffecter la tâche la plus urgente | `project_management/70`, `project_management/74`, `project_management/75`, `project_management/77` |
| Croissance — tâche | `multi_domain/135`, `multi_domain/139` |
| Croissance — tâche + réunion | `multi_domain/171`, `multi_domain/173`, `multi_domain/177`, `multi_domain/179` |
| Seuil — supprimer les prospects | `multi_domain/144`, `multi_domain/145` |
| Seuil — tâche + réunion, sinon courriel + prospects | `multi_domain/203`, `multi_domain/204` |

</details>

## Données et calculs

### Trois échelles de mesure

1. **Serveur.** Du 25 décembre 2026 à 10 h 05 min 22 s UTC jusqu’à 12 h 02 min 22 s UTC, les compteurs vLLM donnent 11 655 premiers tokens et 11 651 requêtes terminées. Une requête peut franchir la borne de fin. Les histogrammes sont agrégés par modèle. Ils ne permettent pas d’attribuer un TTFT, une ITL ou un TPOT à une tâche particulière.
2. **Campagne entière.** WorkBench a lancé 2 241 essais. Quatre étaient inachevés à la clôture. Les 2 237 essais terminés contiennent 11 611 appels et 6 299 867 tokens générés. Les compteurs serveur dépassent ces totaux de 40 requêtes et 81 173 tokens. La télémétrie couvre la fenêtre entière, y compris du travail absent des essais terminés. Le détail de cet écart ne peut pas être reconstitué à partir des agrégats.
3. **Analyse des tâches.** Les 2 120 essais équilibrés contiennent 11 020 appels et 5 994 843 tokens générés, dont 5 440 255 de raisonnement (90,7 %). En incluant la dépense des échecs, cela représente 3 095 tokens par réussite. Les durées utilisent le champ `ms` de WorkBench. À titre de contrôle, le temps écoulé entre `start` et `end` dans le programme qui enveloppe le banc donne 19,75 s en médiane et 170,85 s au p95. Les percentiles des tâches utilisent une interpolation linéaire sur les observations triées.

### Configuration et représentativité

Le serveur vLLM exécute `meta-models/Muse-Glimmer-1.5-30B-NVFP4` avec décodage spéculatif. L’agent dispose de 26 outils et de 20 tours maximum. Les demandes sont en anglais, avec une température de 1, un top-p de 0,95 et un top-k de 64. Aucun plafond de tokens par tour n’a été demandé. La réussite exige un état final conforme et une réponse de clôture.

Chaque demande est jouée avec les graines 42 et 1051 en raisonnement léger et fort. Les statistiques globales décrivent ce mélange à parts égales. **La médiane globale ne prédit pas la durée d’un déploiement avec un seul réglage.** Les percentiles sont calculés sur les essais regroupés, sans moyenner les percentiles des modes.

<details>
<summary>Isoler l’effet du réglage de raisonnement</summary>

| 1 060 essais par mode | Réussites | p50 | p90 | Tokens par réussite |
|---|---:|---:|---:|---:|
| Léger | 972 (91,7 %) | 9,95 s | 21,85 s | 709 |
| Fort | 965 (91,0 %) | 48,77 s | 170,77 s | 5 498 |

![Réussites cumulées selon le temps disponible par mode.](figures/delais.svg)

L’écart de réussite du fort par rapport au léger est de −0,66 point. L’intervalle à 95 % va de −3,21 à +1,51 points. Les deux modes réussissent 932 paires, le léger seul 40 et le fort seul 33. Les deux échouent 55 fois. [Méthode de rééchantillonnage et résultats](data/README.md#résultats)

</details>

### Reproduire les mesures

[Configuration et version du serveur](https://github.com/growthsystemes/workbench-muse-nano-qwen/blob/1f08caee23ef37df3102b18a22b6c01849aefd2f/data/muse/manifest.json) · [Programme de mesure](https://github.com/growthsystemes/workbench-muse-nano-qwen/blob/1f08caee23ef37df3102b18a22b6c01849aefd2f/protocol/run.py) · [Traces horodatées](https://github.com/growthsystemes/workbench-muse-nano-qwen/blob/1f08caee23ef37df3102b18a22b6c01849aefd2f/data/muse/trials.jsonl) · [Énergie](https://github.com/growthsystemes/workbench-muse-nano-qwen/blob/1f08caee23ef37df3102b18a22b6c01849aefd2f/results/energie.md) · [Données locales](data/README.md)

<details>
<summary>Vérifier les histogrammes vLLM et les percentiles de latence</summary>

Les valeurs ci-dessous sont les différences des compteurs Prometheus entre les deux bornes de la campagne, pour le modèle Muse. Chaque couple donne une borne haute en millisecondes et l’effectif cumulé à cette borne. Les classes supérieures dont l’effectif reste identique au total sont omises. Les sommes, en secondes, sont les différences des compteurs `_sum`.

**`vllm:time_to_first_token_seconds`** · somme de 4 940,26983 s

```text
1:0 5:0 10:0 20:0 40:0 60:0 80:0 100:0 250:5883 500:8129 750:9508 1000:11108 2500:11645 5000:11649 7500:11655
```

**`vllm:e2e_request_latency_seconds`** · somme de 98 241,84150 s

```text
300:1 500:5 800:324 1000:694 1500:2018 2000:3152 2500:3993 5000:6730 10000:8890 15000:9742 20000:10304 30000:11018 40000:11301 50000:11466 60000:11554 120000:11647 240000:11651
```

**`vllm:inter_token_latency_seconds`** · somme de 93 340,54474 s

```text
10:409 25:9862 50:1721418 75:1845341 100:1861221 150:1865510 200:1868617 300:1869093 400:1869131 500:1869754 750:1897363
```

**`vllm:request_time_per_output_token_seconds`** · somme de 154,46411 s

```text
10:2434 25:11558 50:11646 75:11650 100:11651
```

Pour calculer un percentile, multipliez sa fraction par l’effectif total, puis repérez les deux bornes qui entourent ce rang. Interpolez proportionnellement entre les deux effectifs cumulés. Par exemple, pour le TTFT médian, le rang 5 827,5 tombe entre 100 ms (0 observation) et 250 ms (5 883 observations). On obtient `100 + 150 × 5827,5 / 5883 ≈ 248,6 ms`. Les percentiles du TPOT sont particulièrement sensibles à la largeur de la classe 10–25 ms.

</details>

<details>
<summary>Recalculer les 53 lignes par tâche avec Python 3.10 ou plus</summary>

Depuis la racine du dépôt, le [script existant](scripts/verifier.py) vérifie les paires et les résultats par réglage. Le complément ci-dessous recalcule les indicateurs regroupés à partir des mêmes CSV, sans dépendance ni GPU.

```bash
python3 scripts/verifier.py
python3 -B - <<'PY'
from collections import defaultdict
from statistics import mean, median, quantiles
from scripts.verifier import load, trials

cases, _, _, _ = load()
groups = defaultdict(list)
for trial in trials(cases).values():
    groups[cases[trial["case"]]["template"]].append(trial)

assert len(groups) == 53
for name, group in sorted(groups.items()):
    assert len(group) == 40
    seconds = [r["ms"] / 1000 for r in group]
    p90 = quantiles(seconds, n=10, method="inclusive")[8]
    print(name, sum(r["ok"] for r in group), median(seconds), p90,
          mean(r["calls"] for r in group), mean(r["output"] for r in group),
          sum(r["side_effect"] for r in group))
PY
```

</details>

[2 237 essais Muse](data/essais.csv) · [530 demandes](data/demandes.csv) · [Créneaux occupés](data/occupation.csv) · [41 horaires du rejeu](data/rejeu-g2.csv)
