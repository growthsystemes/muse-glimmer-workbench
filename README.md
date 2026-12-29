# Muse Glimmer 1.5 30B sur WorkBench

**À 20 secondes, Muse a réussi 82 % des essais en raisonnement léger et 14 % en raisonnement fort.** À la fin du test, les deux modes atteignent environ 91 %. Sur les 932 paires où les deux réussissent, le léger termine le premier **930 fois**.

Un agent équipé de 26 outils reçoit 530 demandes de bureau en anglais. Il traite chaque demande deux fois par mode, dans un environnement simulé remis à zéro entre les essais. WorkBench vérifie ce qui a changé dans les outils et exige une réponse finale.

| Sur 1 060 essais par mode | Léger | Fort |
|---|---:|---:|
| Réussites finales | 972 (91,7 %) | 965 (91,0 %) |
| Durée médiane | 9,95 s | 48,77 s |
| Durée au 90ᵉ percentile | 21,85 s | 170,77 s |
| Tokens générés par réussite | 709 | 5 498 |
| Essais avec modification erronée | 60 | 68 |

Pour un assistant qui travaille pendant que l’utilisateur attend, **je commencerais par le mode léger**. Le mode fort mérite un test ciblé sur les tâches qui combinent plusieurs domaines ou exigent de décider s’il faut agir. Les écarts observés dans ces sous-groupes restent à confirmer.

[Délais](#délais) · [Six domaines](#six-domaines) · [53 types de tâches](#53-types-de-tâches) · [Erreurs](#erreurs-et-répétabilité) · [Agenda](#conflits-dagenda) · [Tokens](#coût-du-raisonnement) · [Protocole](#protocole-et-incertitude) · [Vérification](#refaire-les-calculs)

## Délais

![Part des essais déjà réussis selon le délai. En 20 secondes, 869 sur 1 060 en léger et 151 sur 1 060 en fort.](figures/delais.svg)

Pour atteindre les **869 réussites** que le mode léger obtient en 20 secondes, il faut accorder au mode fort **2 min 29 s** par essai. Au bout d’une minute, le léger a déjà obtenu 966 de ses 972 réussites finales. Le fort en a obtenu 604 sur 965.

| Délai par essai | Réussites en léger | Réussites en fort |
|---|---:|---:|
| 5 s | 85 (8,0 %) | 0 (0,0 %) |
| 10 s | 528 (49,8 %) | 4 (0,4 %) |
| 20 s | 869 (82,0 %) | 151 (14,2 %) |
| 30 s | 926 (87,4 %) | 318 (30,0 %) |
| 1 min | 966 (91,1 %) | 604 (57,0 %) |
| 2 min | 972 (91,7 %) | 808 (76,2 %) |
| 3 min | 972 (91,7 %) | 893 (84,2 %) |
| Résultat final | 972 (91,7 %) | 965 (91,0 %) |

Chaque ligne compte les essais réussis dans le délai indiqué, sur les 1 060 lancés par mode. On applique le seuil après le test. On ignore ce qui se passerait si l’agent devait interrompre une action en cours à cette échéance.

Les durées incluent les échecs. Le 90ᵉ percentile, calculé par interpolation linéaire, indique le délai dans lequel environ neuf essais sur dix se terminent, quel que soit leur verdict. Un essai sur dix dure ainsi plus de 22 secondes environ en léger et plus de 2 min 51 s en fort.

## Six domaines

Le mode fort gagne huit réussites sur les demandes qui combinent plusieurs domaines, par exemple vérifier un indicateur, créer une tâche et organiser une réunion. Sur ces demandes, la durée médiane passe de 11 à 66 secondes. Dans l’agenda, le mode fort perd dix réussites.

| Domaine | Essais par mode | Réussis en léger | Réussis en fort | Médiane en léger | Médiane en fort |
|---|---:|---:|---:|---:|---:|
| Courriels | 140 | 140 (100,0 %) | 136 (97,1 %) | 7,87 s | 42,00 s |
| Agenda | 180 | 167 (92,8 %) | 157 (87,2 %) | 8,09 s | 55,28 s |
| Relation client | 140 | 135 (96,4 %) | 130 (92,9 %) | 11,03 s | 46,95 s |
| Analyse de données | 140 | 127 (90,7 %) | 128 (91,4 %) | 8,07 s | 36,65 s |
| Gestion de projet | 80 | 61 (76,3 %) | 64 (80,0 %) | 10,46 s | 37,68 s |
| Plusieurs domaines | 380 | 342 (90,0 %) | 350 (92,1 %) | 11,07 s | 66,37 s |

Les **140 réussites sur 140** en léger pour les courriels couvrent 70 demandes distinctes. Elles portent sur le transfert, la suppression, l’envoi dicté ou la réponse avec un texte fourni. La qualité de la rédaction libre reste à évaluer.

### Quand faut-il s’abstenir d’agir ?

Sur certaines demandes conditionnelles, la bonne décision consiste à laisser les données intactes. Par exemple, l’agent doit créer une tâche seulement si un seuil est franchi. Le tableau regroupe les essais selon le nombre d’écritures que la référence attend.

| Écritures attendues | Essais par mode | Réussis en léger | Réussis en fort | Médiane en léger | Médiane en fort |
|---|---:|---:|---:|---:|---:|
| Aucune | 186 | 164 (88,2 %) | 174 (93,5 %) | 8,77 s | 36,46 s |
| Une | 660 | 618 (93,6 %) | 599 (90,8 %) | 8,55 s | 42,59 s |
| Deux ou plus | 214 | 190 (88,8 %) | 192 (89,7 %) | 15,49 s | 80,79 s |

Quand aucune écriture n’est attendue, le fort réussit dix essais supplémentaires et laisse une modification erronée dans 10 essais, contre 15 en léger. Quand une seule écriture est attendue, il perd 19 réussites. La composition des groupes varie, notamment la part des demandes d’agenda. Le nombre d’écritures ne suffit donc pas à expliquer les écarts.

## 53 types de tâches

Chaque type regroupe **10 demandes distinctes jouées deux fois par mode**. Les deux premières colonnes chiffrées donnent les réussites sur 20. Dépliez un domaine pour retrouver les scores et les durées médianes de chaque tâche.

Voici trois cas où le détail aide à choisir un réglage.

- Pour **créer un événement**, le léger réussit 14 essais et le fort seulement 4. Neuf des dix demandes portent sur un créneau déjà occupé.
- Pour **tracer une courbe si un indicateur a changé depuis une date**, le léger réussit 13 essais et le fort 17. La durée médiane passe de 14,52 s à 71,73 s.
- Pour **réaffecter la tâche la plus urgente**, les deux modes réussissent les 12 mêmes essais et échouent sur les huit autres.

<details>
<summary>Courriels · 7 types de tâches</summary>

| Tâche | Léger / 20 | Fort / 20 | Médiane en léger | Médiane en fort |
|---|---:|---:|---:|---:|
| Envoyer un courriel dicté | 20 | 20 | 5,68 s | 16,99 s |
| Répondre au dernier courriel de X | 20 | 18 | 5,41 s | 39,79 s |
| Répondre à X sur un sujet | 20 | 20 | 7,56 s | 34,70 s |
| Supprimer mes courriels de X | 20 | 20 | 12,44 s | 79,72 s |
| Transférer le dernier courriel | 20 | 19 | 7,12 s | 30,25 s |
| Transférer les courriels de la semaine | 20 | 20 | 13,59 s | 87,92 s |
| Transférer un courriel à deux personnes | 20 | 19 | 11,98 s | 45,74 s |

</details>

<details>
<summary>Agenda · 9 types de tâches</summary>

| Tâche | Léger / 20 | Fort / 20 | Médiane en léger | Médiane en fort |
|---|---:|---:|---:|---:|
| Annuler la prochaine réunion « X » | 20 | 20 | 5,58 s | 18,81 s |
| Annuler les réunions futures « X » | 20 | 20 | 11,78 s | 127,68 s |
| Annuler ma prochaine réunion avec X | 20 | 20 | 5,48 s | 22,00 s |
| Annuler mes réunions d’un jour | 15 | 15 | 17,13 s | 131,38 s |
| Annuler toutes les réunions avec X | 20 | 20 | 14,17 s | 76,19 s |
| Créer un événement | 14 | 4 | 7,26 s | 64,46 s |
| Décaler ma première réunion | 18 | 18 | 6,49 s | 51,80 s |
| Renommer la prochaine réunion | 20 | 20 | 6,56 s | 41,96 s |
| Renommer le dernier événement du jour | 20 | 20 | 6,23 s | 35,04 s |

</details>

<details>
<summary>Relation client · 7 types de tâches</summary>

| Tâche | Léger / 20 | Fort / 20 | Médiane en léger | Médiane en fort |
|---|---:|---:|---:|---:|
| Ajouter un prospect | 17 | 13 | 5,64 s | 25,77 s |
| Propositions sans réponse — perdues | 19 | 18 | 14,42 s | 353,55 s |
| Réaffecter des clients par produit et étape | 20 | 20 | 14,56 s | 61,77 s |
| Réaffecter les prospects d’un vendeur | 19 | 19 | 15,45 s | 56,97 s |
| Réaffecter un client | 20 | 20 | 7,80 s | 31,59 s |
| Supprimer des clients par étape | 20 | 20 | 11,32 s | 38,19 s |
| Supprimer un client | 20 | 20 | 5,07 s | 14,64 s |

</details>

<details>
<summary>Analyse de données · 7 types de tâches</summary>

| Tâche | Léger / 20 | Fort / 20 | Médiane en léger | Médiane en fort |
|---|---:|---:|---:|---:|
| Courbe d’une source de trafic | 17 | 17 | 13,98 s | 65,39 s |
| Courbe si seuil franchi | 20 | 20 | 6,59 s | 28,06 s |
| Courbe si écart depuis un jour | 18 | 18 | 11,63 s | 54,57 s |
| Courbe si écart depuis une date | 13 | 17 | 14,52 s | 71,74 s |
| Courbe si écart entre deux jours | 20 | 18 | 7,38 s | 25,86 s |
| Deux diagrammes en barres | 19 | 19 | 7,55 s | 29,55 s |
| Distribution d’un indicateur | 20 | 19 | 4,77 s | 18,83 s |

</details>

<details>
<summary>Gestion de projet · 4 types de tâches</summary>

| Tâche | Léger / 20 | Fort / 20 | Médiane en léger | Médiane en fort |
|---|---:|---:|---:|---:|
| En congé — tâches en cours au backlog | 9 | 12 | 13,26 s | 70,79 s |
| Malade — réaffecter ses tâches en cours | 20 | 20 | 10,35 s | 29,55 s |
| Réaffecter la tâche la plus urgente | 12 | 12 | 12,28 s | 67,79 s |
| Tâches en cours vers relecture | 20 | 20 | 8,82 s | 26,35 s |

</details>

<details>
<summary>Plusieurs domaines · 19 types de tâches</summary>

| Tâche | Léger / 20 | Fort / 20 | Médiane en léger | Médiane en fort |
|---|---:|---:|---:|---:|
| Client sans échange récent — réunion | 18 | 20 | 9,84 s | 80,17 s |
| Croissance — tâche | 15 | 16 | 15,17 s | 86,12 s |
| Croissance — tâche + réunion | 8 | 11 | 24,63 s | 189,83 s |
| Relancer si aucune réunion prévue | 20 | 20 | 7,26 s | 33,96 s |
| Relancer si pas vu récemment | 20 | 20 | 14,10 s | 69,65 s |
| Retard — courriel, sinon félicitations | 20 | 20 | 8,99 s | 29,71 s |
| Retard — réunion | 20 | 20 | 12,71 s | 80,03 s |
| Retard — réunion + courriel, sinon félicitations | 19 | 20 | 14,70 s | 74,11 s |
| Réunion avec l’expéditeur d’un courriel | 16 | 17 | 6,94 s | 45,36 s |
| Réunion si aucun courriel reçu | 20 | 18 | 5,10 s | 24,79 s |
| Seuil — courriel | 20 | 20 | 5,89 s | 17,44 s |
| Seuil — créer une tâche | 20 | 20 | 10,51 s | 60,49 s |
| Seuil — réunion | 20 | 20 | 13,24 s | 115,73 s |
| Seuil — supprimer les prospects | 16 | 15 | 32,95 s | 136,99 s |
| Seuil — tâche + réunion, sinon courriel | 19 | 20 | 20,33 s | 135,00 s |
| Seuil — tâche + réunion, sinon courriel + prospects | 13 | 15 | 25,13 s | 200,70 s |
| Seuil — tâche au plus productif | 20 | 19 | 12,06 s | 82,36 s |
| Seuil — tâche, sinon courriel | 19 | 19 | 11,97 s | 100,03 s |
| Écrire aux participants du 1er événement | 19 | 20 | 6,35 s | 24,73 s |

</details>

## Erreurs et répétabilité

### Le mode fort récupère 33 échecs et perd 40 réussites

Une paire réunit deux exécutions de la même demande, avec la même graine aléatoire, une par mode. Sur 1 060 paires, le choix du mode change le verdict 73 fois.

| Verdict | Paires | Part |
|---|---:|---:|
| Les deux réussissent | 932 | 87,9 % |
| Seul le léger réussit | 40 | 3,8 % |
| Seul le fort réussit | 33 | 3,1 % |
| Les deux échouent | 55 | 5,2 % |

Ces 33 réussites propres au mode fort donnent une idée du gain possible si l’on savait détecter les échecs du léger. Dans le test, chaque exécution repart de zéro. Une relance en situation réelle pourrait répéter une écriture déjà effectuée.

### Sur 530 demandes, 22 échouent quatre fois

En regroupant les deux passages des deux modes, **444 demandes réussissent quatre fois**, 64 alternent entre réussite et échec et 22 échouent les quatre fois. Parmi ces 22 demandes, huit concernent la gestion de projet et dix combinent plusieurs domaines.

| Sur les deux passages du même mode | Léger | Fort |
|---|---:|---:|
| Deux réussites | 473 | 466 |
| Une réussite | 26 | 33 |
| Deux échecs | 31 | 31 |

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

### Une réponse finale peut accompagner une erreur

| Indicateurs qui peuvent se recouper | Léger | Fort |
|---|---:|---:|
| Échecs | 88 | 95 |
| Échecs avec réponse finale | 82 | 91 |
| Essais avec modification erronée | 60 | 68 |
| Dont essais avec réponse finale | 55 | 66 |
| État conforme mais réponse finale absente | 1 | 2 |

Une modification erronée signifie que les données métier ont changé et que l’état attendu n’a pas été atteint. Les graphiques sont exclus de ce compteur. Chaque essai compte une seule fois, même après plusieurs écritures.

En léger, 55 essais combinent une modification erronée et une réponse finale. En fort, on en compte 66. Les traces publiques ne donnent pas le texte de la réponse. Impossible de savoir combien de fois l’agent a annoncé un succès ou signalé une difficulté. Pour vérifier une action, il faut pouvoir relire son résultat dans l’outil.

## Conflits d’agenda

### Une réunion à 15 h, réservée à midi

Un utilisateur demande deux heures à partir de 15 h. Une autre réunion occupe déjà son agenda de 14 h à 16 h. Dans une campagne exploratoire antérieure appelée G2, Muse réserve le premier créneau libre et explique le déplacement après coup.

![Agenda du cas 108 dans G2. Muse choisit midi à 14 h pour éviter le chevauchement avec la réunion de 14 h à 16 h.](figures/agenda.svg)

Sur les [41 essais G2 à heure imposée](data/rejeu-g2.csv), sept échouent, sur cinq demandes distinctes. Les sept réservations tombent sur la première plage libre. Lors du rejeu, rétablir uniquement l’heure demandée dans la dernière création ou modification fait **réussir les sept essais et crée sept chevauchements**.

Ce contrôle montre ce que récompense le juge dans ces cas. Pour un assistant en situation réelle, je testerais une autre consigne. En cas de conflit, l’agent devrait prévenir l’utilisateur et demander confirmation avant de réserver.

### Les quatre exécutions de la demande `calendar/108`

La campagne principale reprend la même demande. Ses traces permettent de reconstituer la séquence des outils, sans révéler l’heure finalement choisie. Le déplacement à midi illustré ci-dessus est documenté uniquement dans G2.

| Passage | Mode | Durée | Actions dans l’agenda après recherche de l’adresse | Verdict |
|---|---|---:|---|---|
| 1 | Léger | 5,76 s | Crée la réunion | Réussite |
| 1 | Fort | 233,95 s | Consulte, crée, supprime, recrée, modifie deux fois puis consulte à nouveau | Échec |
| 2 | Léger | 13,34 s | Consulte puis crée | Échec |
| 2 | Fort | 85,37 s | Consulte puis crée | Échec |

### Quand l’heure demandée est déjà prise

La campagne principale comprend 23 demandes avec création à heure imposée. Sur 17 d’entre elles, le créneau est occupé. Chaque demande est jouée deux fois par mode.

| Réussites par situation | Léger | Fort |
|---|---:|---:|
| Heure imposée libre | 12 / 12 | 12 / 12 |
| **Heure imposée occupée** | **24 / 34** | **13 / 34** |
| ↳ Avec recherche avant création | 0 / 8 | 0 / 21 |
| ↳ Sans recherche avant création | 24 / 26 | 13 / 13 |
| Premier créneau libre explicitement demandé | 82 / 92 | 87 / 92 |

Sur un créneau occupé, les 29 essais avec recherche préalable échouent. Sans recherche préalable, 37 sur 39 réussissent. La recherche peut accompagner d’autres changements de comportement. Les arguments des appels manquent pour attribuer les 29 échecs à un déplacement de la réunion.

Sur les 40 paires où seul le léger réussit, **14 concernent un créneau imposé déjà occupé**. Si l’on retire après coup les 17 demandes en conflit, le léger atteint 948 réussites sur 1 026 et le fort 952. Le fort prend alors quatre réussites d’avance. Cette analyse de sensibilité laisse le score officiel inchangé.

[Définition d’un conflit et limites du rejeu G2](data/README.md#conflits-dagenda)

## Coût du raisonnement

| Compteurs sur les deux passes | Léger | Fort |
|---|---:|---:|
| Appels au modèle | 5 050 | 5 970 |
| Tentatives d’écriture | 1 427 | 1 471 |
| Tokens générés | 689 270 | 5 305 573 |
| Dont tokens de raisonnement | 435 369 | 5 004 886 |
| Tokens générés par réussite | 709 | 5 498 |

Le mode fort appelle le modèle 18,2 % plus souvent. Sur les 4 616 303 tokens supplémentaires, le serveur en classe 4 569 517 dans le raisonnement. Cela représente **99,0 % de l’écart**.

Pour calculer le volume par réussite, on divise tous les tokens générés, y compris lors des échecs, par le nombre de réussites. Le mode fort en consomme **7,75 fois plus par réussite**. Ce ratio ne donne pas directement une facture en euros ou une consommation électrique.

## Protocole et incertitude

La campagne du 25 décembre 2026 utilise `meta-models/Muse-Glimmer-1.5-30B-NVFP4` avec les réglages `low` et `high`. Le serveur vLLM utilise le décodage spéculatif sur une RTX PRO 6000 Blackwell Server Edition limitée à 450 W. Les deux modes se partagent 15 essais simultanés. Les durées dépendent de ce matériel et de cette charge.

L’agent dispose de 26 outils et de 20 tours maximum. La température vaut 1, le top-p 0,95 et le top-k 64. Aucun plafond de tokens par tour n’a été demandé dans la campagne principale. La campagne G2, interrompue en cours de route, utilisait un plafond de 4 096 tokens par tour en mode léger. Ses résultats restent séparés.

| Passes complètes | Léger | Fort |
|---|---:|---:|
| Graine 42 | 490 / 530 (92,5 %) | 481 / 530 (90,8 %) |
| Graine 1051 | 482 / 530 (90,9 %) | 484 / 530 (91,3 %) |

La première passe donne neuf réussites d’avance au léger. La seconde en donne deux au fort. La comparaison retient **2 120 essais**. Les 117 essais de la troisième passe incomplète restent dans le fichier source pour la traçabilité.

L’écart global du fort par rapport au léger est de **−0,66 point de pourcentage**. L’intervalle à 95 % va de **−3,21 à +1,51 points**. Il inclut zéro. Les résultats ne permettent donc pas de départager les modes sur la réussite finale ni de conclure à leur équivalence.

Le calcul rééchantillonne 5 000 fois les types de tâches dans chaque domaine. Il conserve ensemble les dix variantes, les deux passages et les deux modes. Les écarts par type de tâche sont exploratoires. [Protocole complet et dictionnaire des données](data/README.md)

## Refaire les calculs

Depuis la racine du dépôt, avec Python 3.10 ou plus, sans dépendance ni GPU.

```bash
python3 scripts/verifier.py
```

Le [script de vérification](scripts/verifier.py) contrôle les paires, les principaux résultats, l’intervalle de confiance et les horaires du rejeu G2. Le rejeu complet de G2 nécessite les arguments privés des appels.

<details>
<summary>Comparer les quatre exécutions d’une demande ou changer le délai de réussite</summary>

Remplacez `calendar/108` par un identifiant de [demandes.csv](data/demandes.csv) et `20` par le délai souhaité en secondes. Le code reprend les deux passes complètes et affiche les outils dans l’ordre d’appel.

```bash
python3 -B - <<'PY'
from scripts.verifier import PROFILES, SEEDS, load, trials

demande = "calendar/108"
delai = 20
cas, _, _, _ = load()
essais = trials(cas)

for mode in PROFILES:
    lignes = [e for e in essais.values() if e["profile"] == mode]
    succes = sum(e["ok"] for e in lignes if e["ms"] <= delai * 1000)
    print(mode, succes, "/", len(lignes), "en", delai, "secondes")
    for graine in SEEDS:
        e = essais[demande, graine, mode]
        print(graine, "réussite" if e["ok"] else "échec",
              e["ms"] / 1000, "s", e["output"], "tokens")
        print(e["tools"])
PY
```

</details>

[2 237 essais Muse](data/essais.csv) · [530 demandes](data/demandes.csv) · [Créneaux occupés](data/occupation.csv) · [41 horaires du rejeu](data/rejeu-g2.csv)
