# Muse Glimmer 1.5 30B sur WorkBench

**À 20 secondes, Muse a réussi 82 % des essais en raisonnement léger et 14 % en raisonnement fort.** À la fin du test, les deux modes atteignent environ 91 %. Sur les 40 essais où seul le mode léger réussit, 14 concernent un conflit d’agenda.

[Les données](data/) · [Le protocole](data/README.md#protocole) · [Le script de vérification](scripts/verifier.py)

## Une réunion à 15 h, réservée à midi

Un utilisateur demande deux heures à partir de 15 h. Une autre réunion occupe déjà son agenda de 14 h à 16 h. Muse réserve le premier créneau libre et explique le déplacement après coup.

![Agenda du cas 108. Muse choisit midi à 14 h pour éviter le chevauchement avec la réunion de 14 h à 16 h.](figures/agenda.svg)

Dans une [campagne exploratoire distincte](data/rejeu-g2.csv), 7 des 41 essais à heure imposée échouent. Les sept réservations tombent sur le premier créneau libre. En rejouant les actions et en rétablissant uniquement l’heure demandée, **les sept passent le test et créent un chevauchement**.

Dans la campagne principale, quand l’heure demandée est occupée, Muse consulte l’agenda avant de réserver dans **8 essais sur 34** en mode léger et **21 sur 34** en mode fort. Les 29 essais avec consultation échouent. Sans consultation préalable, 37 sur 39 réussissent. Les traces de cette campagne ne donnent pas l’heure retenue. [Détail des cas et limites](data/README.md#conflits-dagenda)

## Quel est le coût du raisonnement fort ?

Un agent équipé de 26 outils traite 530 demandes de bureau en anglais. Chaque mode effectue deux passes complètes sur une RTX PRO 6000, avec 15 essais en parallèle.

| Sur 1 060 essais par mode | Léger | Fort |
|---|---:|---:|
| Réussites | 972 (91,7 %) | 965 (91,0 %) |
| Durée médiane | 9,95 s | 48,77 s |
| Tokens générés par réussite | 709 | 5 498 |
| Essais avec modification erronée | 60 | 68 |

![Part des essais déjà réussis selon le délai. En 20 secondes, 869 sur 1 060 en léger et 151 sur 1 060 en fort.](figures/delais.svg)

Le mode fort corrige 33 échecs du mode léger et perd 40 réussites. L’écart final reste statistiquement incertain. [Analyse des résultats](data/README.md#résultats)

## Refaire les calculs

Depuis la racine du dépôt, avec Python 3.10 ou plus, sans dépendance ni GPU.

```bash
python3 scripts/verifier.py
```

[2 237 essais Muse](data/essais.csv) · [530 demandes](data/demandes.csv) · [Créneaux occupés](data/occupation.csv) · [41 horaires du rejeu](data/rejeu-g2.csv)
