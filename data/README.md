# Données et méthode

[Retour à la synthèse](../README.md) · [Vérifier les chiffres](../scripts/verifier.py)

## Protocole

Le 25 décembre 2026, un agent a travaillé dans le bureau simulé de [WorkBench](https://github.com/olly-styles/WorkBench/tree/49c7dfd00c03d384ec59ea57374f50b766aa5613). Les 530 demandes couvrent 53 types de tâches et six domaines. Le simulateur réinitialise les données à chaque essai. Le juge exige que l’état final corresponde à la référence et que l’agent fournisse une réponse de clôture.

| Paramètre | Valeur |
|---|---|
| Modèle | `meta-models/Muse-Glimmer-1.5-30B-NVFP4` |
| Raisonnement | `low` (léger) et `high` (fort) |
| Serveur | vLLM avec décodage spéculatif, RTX PRO 6000 Blackwell Server Edition limitée à 450 W |
| Agent | 26 outils, 20 tours maximum, 15 essais simultanés, modes mélangés |
| Génération | Température 1, top-p 0,95, top-k 64, aucun plafond de tokens demandé par tour |
| Passes | Graines 42 et 1051 complètes, 117 essais supplémentaires avec la graine 2077 |

La [campagne principale](https://github.com/growthsystemes/workbench-muse-nano-qwen/tree/1f08caee23ef37df3102b18a22b6c01849aefd2f/data/muse) compte 2 237 essais terminés. La comparaison retient 2 120 essais, soit 1 060 paires de même demande et même graine. Les 117 essais de la passe incomplète restent dans le CSV pour la traçabilité. Les durées incluent les échecs. Le total de tokens générés, échecs compris, est divisé par le nombre de réussites. Une modification erronée compte une fois par essai si les données métier ont changé et que l’état attendu n’est pas atteint. Les graphiques sont exclus de ce compteur.

## Résultats

| Verdict sur la même demande et la même graine | Paires |
|---|---:|
| Les deux modes réussissent | 932 |
| Seul le mode léger réussit | 40 |
| Seul le mode fort réussit | 33 |
| Les deux modes échouent | 55 |

L’écart du mode fort par rapport au léger est de −0,66 point de pourcentage. L’[intervalle à 95 %](https://github.com/growthsystemes/workbench-muse-nano-qwen/blob/1f08caee23ef37df3102b18a22b6c01849aefd2f/results/raisonnement/intervalles.csv#L2) va de −3,21 à +1,51 points. L’étude d’origine rééchantillonne 5 000 fois les types de tâches par domaine, en conservant ensemble les variantes, les modes et les répétitions.

- **Raisonnement.** Le serveur compte 4 569 517 tokens de raisonnement supplémentaires en mode fort, soit 99 % des 4 616 303 tokens générés en plus.
- **Courriels.** Le mode léger réussit 140 essais sur 140, le fort 136. Il s’agit de 70 demandes distinctes de transfert, suppression, envoi dicté ou réponse avec texte fourni. La rédaction libre reste à évaluer.
- **Clôture.** En mode léger, 82 des 88 échecs comportent une réponse finale, dont 55 avec modification erronée. La présence d’une réponse ne dit pas si l’agent a annoncé un succès ou signalé une difficulté.

## Conflits d’agenda

Une heure est imposée quand la demande précise l’heure et que la référence attend une création. Deux événements sont en conflit si leurs plages ont une durée commune strictement positive. Les 23 demandes concernées comprennent 17 créneaux occupés et 6 libres. Elles sont répétées deux fois par mode.

| Réussites par situation | Léger | Fort |
|---|---:|---:|
| Heure imposée libre | 12/12 | 12/12 |
| Heure imposée occupée, avec recherche préalable | 0/8 | 0/21 |
| Heure imposée occupée, sans recherche préalable | 24/26 | 13/13 |
| Premier créneau libre explicitement demandé, création attendue | 82/92 | 87/92 |

Une recherche préalable désigne un appel à `calendar.search_events` avant le premier `calendar.create_event`. L’association entre recherche et échec a été observée après le test. On ignore les arguments des appels. La recherche peut accompagner d’autres changements de comportement.

En excluant les 17 demandes à heure imposée occupée, le léger réussit 948 essais sur 1 026, le fort 952. Le faible écart change de signe. Cette analyse de sensibilité ne change pas le score publié.

### Le contrôle G2

La [campagne antérieure G2](rejeu-g2.csv) a été interrompue en cours de route. Parmi 966 essais terminés en mode léger avec un plafond de 4 096 tokens par tour, 41 comportent une création à heure imposée. Les 7 échecs portent sur 5 demandes distinctes. Les résultats G2 ne sont jamais additionnés à la campagne principale.

Nous avons rejoué les 41 séquences d’actions avec le [juge WorkBench](https://github.com/olly-styles/WorkBench/blob/49c7dfd00c03d384ec59ea57374f50b766aa5613/src/evals/evaluation.py). Pour les 7 échecs, nous avons changé uniquement l’heure de début dans le dernier appel de création ou de modification. Le juge valide ensuite les 7 séquences. Ce contrôle isole l’effet de l’heure sur le verdict. Il ne prédit pas comment l’agent réagirait à une autre consigne.

Le script public recalcule la première plage libre à la minute près entre 9 h et 18 h, vérifie les conflits et compare les horaires aux verdicts archivés. Le rejeu complet nécessite les arguments privés des appels. L’export exclut les participants, les adresses, le texte des messages et les traces brutes de G2.

## Lire les CSV

Les fichiers sont encodés en UTF-8, avec la virgule comme séparateur. Les indicateurs binaires utilisent 1 pour oui et 0 pour non.

| Fichier | Clé et contenu |
|---|---|
| [essais.csv](essais.csv) | Une ligne par triplet `case`, `seed`, `profile`. `line` renvoie à la ligne du [JSONL d’origine](https://github.com/growthsystemes/workbench-muse-nano-qwen/blob/1f08caee23ef37df3102b18a22b6c01849aefd2f/data/muse/trials.jsonl). |
| [demandes.csv](demandes.csv) | Une ligne par `case`. Le numéro `template_id` suit l’ordre des types dans le [fichier source](https://github.com/growthsystemes/workbench-muse-nano-qwen/blob/1f08caee23ef37df3102b18a22b6c01849aefd2f/data/gabarits.json). `expected` compte les écritures attendues. `schedule` vaut `fixed` pour une heure imposée, `free` pour le premier créneau libre attendu, sinon la case est vide. |
| [occupation.csv](occupation.csv) | Les 52 événements initiaux des dates concernées. Joindre sur `date`. `start` est l’heure locale du simulateur, `minutes` la durée. Les dates de 2023 sont fictives. |
| [rejeu-g2.csv](rejeu-g2.csv) | Une ligne par demande et graine de G2. `searched` indique une recherche préalable. `requested`, `booked` et `first_free` donnent les heures demandée, réservée et disponible. `mentions_conflict` signale la mention d’un conflit dans la réponse. `ok` et `ok_restored` donnent les verdicts initial et après rétablissement de l’heure. |

Dans `essais.csv`, `ok` désigne la réussite, `state` la conformité de l’état final, `terminal` la présence d’une réponse de clôture et `side_effect` une modification erronée. `ms` mesure la durée en millisecondes. `output` inclut les tokens de raisonnement comptés dans `reasoning`. `calls` compte les appels au modèle, `writes` les tentatives d’écriture et `tools` liste les outils dans l’ordre, séparés par des espaces.

Les données d’agenda proviennent de WorkBench, distribuées sous [licence MIT](LICENCE-WorkBench.txt). Voir aussi le [protocole d’origine](https://github.com/growthsystemes/workbench-muse-nano-qwen/tree/1f08caee23ef37df3102b18a22b6c01849aefd2f/protocol).
