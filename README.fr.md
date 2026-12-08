# v32io et v32dev

[English](README.md) | [Español](README.es.md) | **Français** <!-- langlinks -->

Des moyens pour un programme Vircon32 d'aller au-delà de la console : des
accessoires matériels et des fonctionnalités de l'émulateur, et les pilotes C de
Vircon32 pour l'environnement lui-même (des en-têtes que l'on inclut dans son
CART ou son BIOS) qui les exploitent.

Le projet a deux composants. Ils sont indépendants, partagent la même version et
la même disposition d'installation, et peuvent être installés ensemble ou l'un
après l'autre.

| | **v32io** | **v32dev** |
| --- | --- | --- |
| Ce qu'il donne à un programme | un clavier et une souris | des fichiers de l'hôte, un terminal, plus tard un réseau |
| Transporté par | les 11 contrôles d'un port de manette | la carte mémoire (une boîte aux lettres dans ses 64 derniers Kio) |
| Nécessite | un adaptateur RP2350-USB-A / -USB-C / -USB-CM *ou* un émulateur avec les correctifs v32io | un émulateur avec le correctif v32dev, et l'outil hôte *ou* le correctif v32dev-server (un hôte intégré à l'émulateur) |
| Fonctionne sur du matériel réel | oui (avec l'adaptateur) | non (c'est une fonctionnalité de l'émulateur) |
| Pilotes C | `v32io.h`, `keyboard.h`, `mouse.h` | `v32dev.h`, `storage.h`, `serial.h` |
| Manuel | `man v32io` | `man v32dev` |
| Pour commencer | [`lib/v32io/README.fr.md`](lib/v32io/README.fr.md) | [`lib/v32dev/README.fr.md`](lib/v32dev/README.fr.md) |

## v32io : clavier et souris par les ports de manette

Un périphérique v32io est vu par la console comme une manette ordinaire, mais
ses 11 contrôles portent des données (un événement de touche, un mouvement de
souris) au lieu d'appuis de jeu, et un pilote du programme les décode. Les
bibliothèques sont `v32io` (le noyau, qui lit et empaquette les boutons),
`v32kbd` (le clavier complet, y compris les caractères saisis hors ASCII) et
`v32mouse` (un pointeur à trois boutons).

Le conduit hors de la console est l'un des suivants :

* **L'adaptateur matériel** : un micrologiciel pour une carte Waveshare RP2350
  (une carte de la classe Pi Pico 2) qui présente à l'ordinateur un clavier ou
  une souris USB comme une manette USB. Il fonctionne avec n'importe quel
  émulateur Vircon32, standard ou modifié, qui ne sait pas que c'est autre chose
  qu'une manette. Trois cartes sont prises en charge, toutes avec la même
  manette et le même comportement :

  | Carte | Côté ordinateur | Côté clavier / souris | À lire d'abord |
  | --- | --- | --- | --- |
  | RP2350-USB-A | prise femelle type C (native) | type A (hôte PIO ; R13 retirée) | [`firmware/RP2350-USB-A/README.md`](firmware/RP2350-USB-A/README.md) |
  | RP2350-USB-C | prise femelle type C (native) | prise femelle type C (hôte PIO ; R13 retirée) | [`firmware/RP2350-USB-C/README.md`](firmware/RP2350-USB-C/README.md) |
  | RP2350-USB-CM | **fiche mâle** type C (périphérique PIO) | prise femelle type C (hôte natif) | [`firmware/RP2350-USB-CM/README.md`](firmware/RP2350-USB-CM/README.md) |

  Sur la -CM les ports ont les rôles opposés à ceux des deux autres.
* **Le correctif de l'émulateur** (`v32io.patch`) : un DesktopEmulator modifié
  qui a `v32kbd` et `v32mouse` dans son menu Gamepads et utilise le clavier et
  la souris de l'ordinateur, sans matériel. Voir
  [`emulator/v32io/README.md`](emulator/v32io/README.md).

Le fonctionnement des périphériques, les codes de touches, le codage du
mouvement et l'API sont dans [`lib/v32io/README.fr.md`](lib/v32io/README.fr.md) ;
les protocoles dans [`docs/v32io/PROTOCOLS.md`](docs/v32io/PROTOCOLS.md) ; la
saisie de caractères spéciaux sur l'adaptateur dans
[`docs/v32io/COMPOSE.md`](docs/v32io/COMPOSE.md) ; la compilation de l'adaptateur pour
une disposition de clavier autre que US (espagnol, allemand, français, Dvorak...
350 au total) dans [`docs/v32io/LAYOUTS.md`](docs/v32io/LAYOUTS.md).

## v32dev : fichiers, un terminal et plus encore par la carte mémoire

v32dev permet à un programme d'échanger des données avec l'ordinateur qui
exécute l'émulateur, par sa **carte mémoire**. Un DesktopEmulator corrigé
maintient synchronisés les 64 derniers Kio du fichier de la carte pendant que le
programme s'exécute, et un programme *hôte* (`tools/v32dev.py`) lit et écrit ce
fichier. Le programme ne fait que lire et écrire la mémoire de la carte : pas de
nouveaux ports d'E/S, pas de nouveau matériel.

La boîte aux lettres a 4 canaux, et chacun est un périphérique à la manière des
périphériques unix, annoncé par l'hôte : un périphérique *bloc* (`storage.h` :
secteurs d'un fichier), un périphérique *caractère* (`serial.h` : un terminal),
et plus tard des périphériques *tube* et *socket* (`network.h`, `netplay.h`). Du
côté C il y a un noyau, `v32dev.h`, que les pilotes incluent, comme `keyboard.h`
et `mouse.h` incluent `v32io.h`.

Le démarrage rapide, l'API en un coup d'œil et l'outil hôte se trouvent dans
[`lib/v32dev/README.fr.md`](lib/v32dev/README.fr.md) ; le correctif de
l'émulateur dans [`emulator/v32dev/README.md`](emulator/v32dev/README.md) ; la
description complète de la disposition et du protocole dans
[`docs/v32dev/PROTOCOL.md`](docs/v32dev/PROTOCOL.md).

L'hôte n'a pas besoin d'être un programme séparé : un second correctif,
[`emulator/v32dev-server/`](emulator/v32dev-server/README.md), l'intègre au
DesktopEmulator. Son menu **Memory card → v32dev server** place un fichier de
l'ordinateur, ou un terminal (entrée et sortie standard, ou un port TCP local),
sur chaque canal, avec n'importe quelle carte, sans rien à formater et sans
`v32dev.py` à lancer.

## Organisation

Tout ce qui appartient à un composant se trouve sous un dossier de son nom, de
sorte que chaque partie puisse être trouvée, installée ou laissée de côté
séparément.

| Dossier | Ce qu'il contient |
| --- | --- |
| `lib/v32io/`, `lib/v32dev/` | les bibliothèques C de Vircon32 (en-têtes, démonstrations, un `Makefile` et un README chacune) ; `lib/README.md` est l'index |
| `man/v32io/man3/`, `man/v32dev/man3/` | les pages de manuel de chaque composant, section `3v32` ; `man/<composant>/es/man3/` et `fr/man3/` contiennent les traductions espagnole et française de la page de vue d'ensemble (`man v32io`, `man v32dev`) |
| `docs/v32io/`, `docs/v32dev/` | références des protocoles (v32io : protocoles, saisie de caractères spéciaux ; v32dev : le protocole) |
| `emulator/v32io/`, `emulator/v32dev/`, `emulator/v32dev-server/` | les correctifs du DesktopEmulator (`v32dev-server` est un ajout à `v32dev` : l'hôte intégré à l'émulateur) |
| `tests/v32io/`, `tests/v32dev/` | les tests de bout en bout de chaque composant ; voir `tests/README.md` |
| `firmware/` | micrologiciel de l'adaptateur RP2350-USB-A, -USB-C et -USB-CM (v32io seulement) |
| `tools/` | `v32dev.py`, l'outil hôte de v32dev ; le générateur de la table de caractères (v32io) ; `v32io-encode.py`, l'encodeur de référence du protocole (v32io ; vecteurs dans `tests/vectors/`) ; `check-firmware-sync.sh` (v32io) ; les outils de pages de manuel, de version et d'installation des documents, qui servent aux deux |
| `cmake/` | le script de désinstallation de CMake |
| `.github/` | le workflow de publication (`workflows/release-builds.yml`) et le texte de la page de publication (`release-notes.md`) |

## Compilation et installation

Il n'y a rien à compiler dans les bibliothèques elles-mêmes : ce sont des
en-têtes C de Vircon32. Le projet a un `Makefile` et, comme alternative donnant
le même résultat, un `CMakeLists.txt`. Les deux peuvent installer **v32io seul
(par défaut), v32dev seul, ou les deux** ; les pages de manuel, les documents et
les démonstrations d'un composant ne sont installés que lorsque ses en-têtes le
sont.

```
make                              # construit les cartouches de démonstration des deux composants
make test                         # versions estampillées, pages de manuel et leurs exemples
make sysinstall                   # v32io seul (peut nécessiter sudo)
make sysinstall COMPONENTS=v32dev # v32dev seul
make sysinstall COMPONENTS=both   # les deux
make sysuninstall                 # supprime ce que nomme COMPONENTS (mêmes choix)
make version                      # affiche la version et l'estampille (voir ci-dessous)
make archive                      # ../v32io-project-AAAAMMJJ.zip (voir ci-dessous)
```

`sysinstall-v32io`, `sysinstall-v32dev` et `sysinstall-both` (et de même avec
`sysuninstall`) sont la même chose sous forme de cibles.

`DEST_LANG=all|en|es|fr` (par défaut `all`) choisit la langue de ce qui est
installé, pour `make` comme pour CMake (`-DV32_DEST_LANG=...`) :

| `DEST_LANG` | Vue d'ensemble du manuel (`man v32io`, `man v32dev`) | Documents |
| --- | --- | --- |
| `all` | anglais dans `man3`, espagnol et français dans `<mandir>/es/man3` et `<mandir>/fr/man3` (`man` en choisit un d'après `LANG` ; `man -L es v32io`) | `README.md`, `README.es.md`, `README.fr.md`, `LIBRARY.md`, `LIBRARY.es.md`, `LIBRARY.fr.md` |
| `en` | anglais | les documents anglais |
| `es`, `fr` | cette langue, dans `man3` à la place de la page anglaise | cette langue, sous les noms ordinaires (`README.md`, `LIBRARY.md`) |

Les pages de manuel de chaque fonction et les documents de protocole sont
seulement en anglais, et sont installés dans tous les cas. (Par exemple
`make sysinstall DEST_LANG=es`.)

```
mkdir build && cd build
cmake ..                          # v32io seul (par défaut)
cmake -DV32_COMPONENTS=v32dev ..  # v32dev seul
cmake -DV32_COMPONENTS=both ..    # les deux
cmake --build .
ctest
cmake --install .                 # peut nécessiter sudo
cmake --build . --target uninstall
cpack                             # .tar.gz / .deb / .rpm, ou .zip sous Windows
```

(`-DCMAKE_INSTALL_PREFIX=<dir>` installe ailleurs. Le choix se fait à la
configuration, et la cible uninstall supprime ce que cette installation a
déposé.)

Les deux installent (par défaut, avec `/usr/local` comme préfixe sous Linux et
macOS) :

| Quoi | Où | Installé avec |
| --- | --- | --- |
| `v32io.h`, `keyboard.h`, `mouse.h` | `Vircon32/DevTools/include/` | v32io |
| `v32dev.h`, `storage.h`, `serial.h` | `Vircon32/DevTools/include/` | v32dev |
| pages de manuel de v32io (`3v32`) | `share/man/man3/` | v32io |
| pages de manuel de v32dev (`3v32`) | `share/man/man3/` | v32dev |
| README, documents de protocole, démonstrations | `Vircon32/v32tools/docs/v32io/` | v32io |
| README, document de protocole, démonstration | `Vircon32/v32tools/docs/v32dev/` | v32dev |

Les en-têtes des deux composants vont **directement dans le dossier `include/`
des DevTools, sans sous-dossiers**, car c'est là que le compilateur de Vircon32
(qui n'a pas d'option `-I`) cherche les en-têtes qu'inclut un programme : ensuite
un programme dit `#include "keyboard.h"` ou `#include "storage.h"` et c'est
tout. Sous Windows (MSYS2/MinGW) la disposition est `DevTools/include` sous le
dossier Vircon32, comme les DevTools l'utilisent.

Remarque sur le nom : le dossier qui contient les en-têtes s'appelle `DevTools`
une fois les outils Vircon32 installés (`DevelopmentTools` n'est que le nom de
son dossier source dans le dépôt ComputerSoftware). Si votre installation le
nomme autrement, `DEVTOOLS_DIRNAME=<nom>` (make) ou
`-DV32_DEVTOOLS_DIRNAME=<nom>` (CMake) le change, et `INCDIR=<dir>` /
`-DV32_INSTALL_INCLUDEDIR=<dir>` fixe directement le dossier des en-têtes.
`PREFIX` et `DESTDIR` fonctionnent comme d'habitude. `lib/v32io/Makefile` et
`lib/v32dev/Makefile` font à eux seuls la partie bibliothèque de chaque composant
(`make -C lib/v32dev`, voir les README de ces dossiers).

`make test` et `ctest` vérifient que les versions estampillées concordent et que
les pages de manuel des deux composants sont bien formées. Avec les DevTools de
Vircon32 à portée de main (`DEVTOOLS=<dossier contenant compile>` ou dans le
`PATH`), ils compilent aussi les exemples des pages de manuel et les
démonstrations. Les tests de bout en bout qui exécutent les bibliothèques sur la
console de l'émulateur sont `make realcheck` (voir `tests/README.md`).

## Pages de manuel

Chaque en-tête a une page de manuel dans la section `3v32` (celle qu'utilise la
bibliothèque C de Vircon32), de même que chaque fonction, structure et
constante. Les pages sont en deux ensembles, un par composant, et un ensemble
n'est installé qu'avec son composant :

```
man v32io             # vue d'ensemble de v32io      man v32dev            # vue d'ensemble de v32dev
man keyboard.h        man mouse.h            man storage.h         man serial.h
man v32kbd_read       man V32KEY_PAGE_HIGH   man storage_read      man V32DEV_READY
```

Elles sont dans `man/v32io/man3` et `man/v32dev/man3` ; les pages alias sont
écrites par `tools/gen-manaliases.py` et vérifiées par `tools/lint-man.py` (ni
mandoc ni groff ne sont nécessaires pour cela). Les pages de vue d'ensemble
`man v32io` et `man v32dev` existent aussi en espagnol et en français, dans
`man/<composant>/es/man3` et `man/<composant>/fr/man3` : voir `DEST_LANG`
ci-dessus pour leur installation.

## Version

`VERSION` contient la version, pour les deux composants : la date de publication
sous la forme `AAAAMMJJ`, puis `-dev` ou `-release`
(actuellement `20261207-dev`). C'est la source unique de la version.

```
make version                          # lit VERSION et l'estampille partout
make version VERSION=20261201-release # écrit d'abord VERSION, puis l'estampille
```

Les deux estampillent la version, et la date du jour, dans `lib/v32io/v32io.h`
(`V32IO_VERSION` et `V32IO_VERSION_NUMBER`, que les programmes peuvent lire),
dans la bannière `File version` de chaque en-tête des deux bibliothèques, dans
la ligne `.TH` de chaque page de manuel dans toutes les langues (qui indique
`v32io <version>` ou `v32dev <version>`, avec la date dans cette langue) et dans
la version citée dans les README. `make version` seul ne fait que lire
`VERSION` : relancé, il ne change rien et indique la version et les pages.
(`V=...` est une ancienne graphie de `VERSION=...`.) `make test` vérifie que
tout concorde. CMake, `cpack` et les noms des paquets lisent le même fichier.
(`V32DEV_VERSION` dans `v32dev.h` est la version du *protocole* de la boîte aux
lettres, pas de la publication.)

## Archive et publication

`make archive` crée `../v32io-project-AAAAMMJJ.zip`, où `AAAAMMJJ` est la partie
date de `VERSION` (et non la date du jour) : l'arborescence telle que le dépôt la
contient, y compris `.github/` et `.gitignore`, sans sorties de compilation,
archives ni fichiers `*.patch` de la racine. `make clean` supprime les sorties de
compilation, `*.zip`, `*.tar.gz`, les `*.patch` de la racine et tout ancien
`../v32io-project*.zip`. Les fichiers `.patch` sous `emulator/` sont des sources,
et restent.

Le workflow GitHub `.github/workflows/release-builds.yml` (à lancer à la main
avec `test` ou `release`) n'a rien à compiler : il vérifie les versions
estampillées et empaquette `v32io-<VERSION>.zip`, qui se décompresse dans le
dossier `Vircon32` (les en-têtes dans `DevTools/include`, comme les place
`make sysinstall`, et les documents, pages de manuel, outils hôtes, cartouches de
démonstration et images de micrologiciel de l'adaptateur dans `v32tools`). Son
texte pour la page de publication est `.github/release-notes.md`.

## Traductions

Ce README, le README de chaque bibliothèque (`lib/v32io/README.md`,
`lib/v32dev/README.md`) et les vues d'ensemble du manuel `man v32io` et
`man v32dev` sont disponibles en anglais, espagnol et français. Les pages de
manuel de chaque fonction et constante, les documents de protocole (`docs/`),
l'index `lib/README.md`, les README du micrologiciel et des correctifs de
l'émulateur, et la documentation des tests sont en anglais seulement.
