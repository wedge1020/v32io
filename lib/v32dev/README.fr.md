# v32dev

[English](README.md) | [Español](README.es.md) | **Français** <!-- langlinks -->

Pilotes et bibliothèques C pour Vircon32, destinés aux programmes qui parlent
au monde extérieur par la **carte mémoire** : lire et écrire des fichiers de
l'ordinateur hôte (`storage.h`), un terminal (`serial.h`) et, plus tard, un
réseau (`network.h`, `netplay.h`). Les périphériques sont modelés sur ceux
d'unix : chacun des 4 canaux de la boîte aux lettres est un périphérique *bloc*,
*caractère*, un *tube* ou un *socket*, annoncé par l'hôte.

Voici la moitié **v32dev** du projet. Son frère, **v32io** (un clavier et une
souris par les ports de manette), se trouve dans `../v32io/` : voir
`../README.md` pour les deux bibliothèques côte à côte, et le README à la racine
du projet pour leur installation. v32io fonctionne sur du matériel réel ; v32dev
est une fonctionnalité de l'émulateur qui nécessite le correctif de
`emulator/v32dev/`, et offre une entrée et une sortie de données rapides et
bidirectionnelles avec l'émulateur.

## PILOTES

| Fichier | Ce que c'est |
| --- | --- |
| `v32dev.h` | noyau : canaux, types de périphériques, flux, messages |
| `storage.h` | périphérique bloc : secteurs d'un fichier de l'hôte |
| `serial.h` | périphérique caractère : un flux de type terminal |

Les pilotes incluent `v32dev.h` pour gérer les canaux, de la même façon que
`keyboard.h` et `mouse.h` incluent `v32io.h`. Un programme n'inclut que le ou
les pilotes dont il a besoin. Chaque pilote s'utilise par sa propre instance
(`storage_init (channel)`, `serial_init (channel)`) sur un canal de la carte, et
plusieurs peuvent servir en même temps, un par canal.

## FONCTIONNEMENT

Les 64 derniers Kio de la carte mémoire forment une boîte aux lettres de 4
**canaux** ; chacun est une paire d'anneaux (de l'hôte vers le programme, du
programme vers l'hôte) plus des mots de contrôle. Un émulateur corrigé maintient
la boîte aux lettres synchronisée avec le fichier de la carte sur le disque, et
un programme hôte (`tools/v32dev.py`) dessert un périphérique sur chaque canal.
Le programme ne fait que lire et écrire la mémoire de la carte.

| Couche | Où | Ce qu'elle fait |
| --- | --- | --- |
| Transport | `emulator/v32dev/v32dev.patch` | maintient la boîte aux lettres synchronisée avec le fichier, dans un ordre sûr à lire |
| Noyau des périphériques | `v32dev.h`, `tools/v32dev.py` (ou l'hôte intégré à l'émulateur par `emulator/v32dev-server/v32dev-server.patch`) | canaux, types de périphériques (classe et genre), ouverture, vitalité, flux et messages |
| Pilotes de périphériques | `storage.h`, `serial.h` (plus tard `network.h`, `netplay.h`) | ce que signifie une classe de périphérique (secteurs, caractères, connexions) |

Une requête et sa réponse prennent au moins une image (l'hôte ne voit que ce que
le programme a écrit à la fin d'une image, et le programme ne voit que ce que
l'hôte a écrit au début d'une image). **Chaque pilote doit être sondé une fois à
chaque image** ; les appels qui attendent (`storage_wait_ready`,
`storage_read`...) terminent eux-mêmes des images et sondent au passage. La
description complète de la disposition, des classes de périphériques, des
anneaux et des protocoles de redémarrage se trouve dans
`docs/v32dev/PROTOCOL.md`.

### Classes de périphériques

| Classe | Valeur | Comme | Pilote |
| --- | --- | --- | --- |
| block | 1 | un disque : secteurs de taille fixe, accès aléatoire | `storage.h` |
| char | 2 | un terminal ou un port série : un flux de mots | `serial.h` |
| pipe | 3 | un flux unidirectionnel avec fin de fichier | réservée |
| socket | 4 | connexions et datagrammes | prévue : `network.h`, `netplay.h` |
| custom | 128-255 | n'importe quoi | le vôtre, sur `v32dev.h` |

Un programme dit quelle classe il attend (`v32dev_init (channel, class)`, ce que
font pour lui `storage_init` et `serial_init`), et le canal est signalé comme
`V32DEV_WRONG` si l'hôte en dessert une autre. Quel périphérique se trouve sur
quel canal est décidé par celui qui formate la carte et démarre l'hôte.

### États d'un canal

| État | Signification |
| --- | --- |
| `V32DEV_NOCARD` | aucune carte mémoire n'est connectée |
| `V32DEV_NOEMU` | la carte n'a pas de boîte aux lettres active : non formatée, `V32DEV_DISABLE` positionné, ou émulateur sans le correctif |
| `V32DEV_NOHOST` | la boîte aux lettres est active mais personne ne dessert ce canal |
| `V32DEV_WRONG` | un hôte dessert un périphérique d'une autre classe |
| `V32DEV_READY` | le canal est utilisable |

`v32dev_state()` donne l'état, et `v32dev_events()` ce qui s'est passé lors du
dernier sondage (`V32DEV_EV_OPEN`, `V32DEV_EV_LOST`, `V32DEV_EV_RESET` quand
l'hôte a redémarré).

## DÉMARRAGE RAPIDE

1. Appliquez le correctif aux sources de l'émulateur et compilez-le :
   `cd ComputerSoftware && patch -p0 < v32dev.patch` (essayez d'abord avec
   `--dry-run`). Il ne touche que
   `DesktopEmulator/ConsoleLogic/V32Console.{cpp,hpp}` et
   `V32MemoryCardController.{cpp,hpp}`. Voir `emulator/v32dev/README.md`.
   Pour que l'émulateur desserve lui-même la carte (les étapes 2 et 3 ci-dessous
   se font alors depuis son menu **Memory card → v32dev server**, avec n'importe
   quelle carte), appliquez aussi par-dessus
   `emulator/v32dev-server/v32dev-server.patch` : voir
   `emulator/v32dev-server/README.md`.
2. Formatez une carte et servez-y un fichier (un fichier texte, en mode octets,
   un caractère par mot) :

   ```
   tools/v32dev.py format game.memc --ch0 storage --ch1 serial
   tools/v32dev.py serve  game.memc --ch0 storage:notes.txt,bytes --ch1 serial:stdio
   ```
3. Exécutez un programme qui l'utilise avec `game.memc` comme carte mémoire.
   Formatez avant que l'émulateur ne charge la carte (ne formatez jamais une
   carte que l'émulateur a chargée). L'hôte peut être démarré avant ou après le
   programme, et redémarré pendant qu'il s'exécute.

Dans un programme :

```c
#include "storage.h"

void main (void)
{
    int [128] words;
    storage  *disk = storage_init (0);            // channel 0

    if (storage_wait_ready (&disk, 600))          // waits for the host
    {
        storage_read_words (&disk, 0, words, 128);     // first 128 words of the file
        storage_write_words (&disk, 0, words, 128);    // and write them back
        storage_flush (&disk);
    }
    storage_free (&disk);
}
```

`storage_probe()` (ou les autres appels bloquants, qui le font) doit s'exécuter
une fois par image, comme `v32io_probe()`. Tout appel qui attend termine des
images entre-temps ; la famille non bloquante `storage_read_begin()` permet au
programme de continuer à dessiner.

## QUOI UTILISER DANS UN PROGRAMME

| Vous voulez | Utilisez |
| --- | --- |
| savoir si la boîte aux lettres fonctionne | `v32dev_state()` : `NOCARD`, `NOEMU`, `NOHOST`, `WRONG`, `READY` |
| un fichier ou une image de disque | `storage.h` |
| un terminal | `serial.h` |
| un nouveau genre de périphérique | `v32dev.h` (`v32dev_init`, `v32dev_probe`, `v32dev_send`/`v32dev_recv`, ou `v32dev_read`/`v32dev_write`) plus une classe de périphérique sur l'hôte (`Device` dans `tools/v32dev.py`) |

L'API de chaque en-tête est documentée dans les pages de manuel : `man v32dev`,
`man v32dev.h`, `man storage.h`, `man serial.h`, et une page pour chaque
fonction (`man storage_read`) et constante (`man V32DEV_READY`). Elles se
trouvent dans `man/v32dev/man3` et sont installées avec la bibliothèque. La vue
d'ensemble (`man v32dev`) existe aussi en espagnol et en français
(`man/v32dev/es`, `man/v32dev/fr`) ; les autres pages sont en anglais.

## L'OUTIL HÔTE

`tools/v32dev.py` (Python 3, sans dépendances ; il ne fait que lire et écrire le
fichier de la carte, il fonctionne donc aussi sous Windows) :

```
v32dev.py format game.memc --ch0 storage --ch1 serial     # declare types (creates the card if needed)
v32dev.py serve  game.memc --ch0 storage:disk.img --ch1 serial:stdio
v32dev.py info   game.memc
```

Périphériques pour `serve` : `storage:FILE[,bytes][,ro][,sector=N][,create=SECTORS]`,
`serial:stdio`, `serial:echo`. Il peut aussi s'utiliser comme module (`Host`,
`Channel`, `StorageDevice`, `SerialDevice`) pour écrire d'autres périphériques.

## VERSION, COMPILATION ET INSTALLATION

La version de la bibliothèque est celle du projet entier (`../../VERSION`).
`make version` à la racine du projet l'estampille dans la bannière `File
version` de chaque en-tête et dans les pages de manuel. (`V32DEV_VERSION` dans
`v32dev.h` est la version du **protocole** de la boîte aux lettres, pas de la
publication ; la bibliothèque la vérifie.)

`lib/v32dev/Makefile` (ce dossier) s'occupe de la bibliothèque seul (le Makefile
à la racine du projet l'appelle, ajoute les pages de manuel et les documents, et
choisit si v32io, v32dev ou les deux sont installés) :

| Commande | Ce qu'elle fait |
| --- | --- |
| `make` | construit la cartouche de démonstration dans `demos/bin` (nécessite les DevTools) |
| `make check` | compile seulement les en-têtes et les démonstrations |
| `make version` | estampille la date dans les en-têtes |
| `make install` | copie les en-têtes dans le dossier `include/` des DevTools |
| `make uninstall` | les supprime |

Les outils du compilateur (`compile`, `assemble`, `packrom`) sont pris dans
`DEVTOOLS=<dossier>` s'il est donné, puis dans le `PATH`. Les en-têtes sont
installés dans le dossier où les DevTools de Vircon32 gardent les leurs
(`/usr/local/Vircon32/DevTools/include` sous Linux et macOS,
`<prefix>/DevTools/include` sous Windows ; `PREFIX`, `INCDIR` et `DESTDIR`
fonctionnent comme d'habitude), à côté de ceux de v32io : pas de sous-dossier.
Le compilateur de Vircon32 n'a pas d'option `-I` et trouve dans ce dossier les
en-têtes qu'inclut un programme ; une fois installés, un programme n'a donc
besoin que de

```
#include "storage.h"
```

La démonstration de ce dossier inclut `"../storage.h"` à la place, puisqu'elle
se trouve à côté des en-têtes dans l'arborescence des sources.

## DÉMONSTRATIONS

| Fichier | Ce que c'est |
| --- | --- |
| `storage.c` | parcourir (et marquer) un fichier de l'hôte à l'écran |

Elle attend le périphérique de stockage sur le canal 0 de la carte, et un hôte
qui y dessert un fichier (un fichier texte convient mieux en mode octets, comme
l'indique son source). La cartouche `demos/bin/storage.v32` fait partie de
l'arborescence des sources, elle peut donc s'utiliser sans les DevTools.

## TESTS

`tests/v32dev/run.sh <ComputerSoftware avec le correctif appliqué>` construit le
code corrigé de la console et exécute les tests unitaires du correctif, un test
d'ordre d'écriture, un test de transport de bout en bout avec l'hôte dans un
processus distinct, et de vraies cartouches compilées avec ces en-têtes (voir
`tests/README.md` et le début de `tests/v32dev/run.sh`).
