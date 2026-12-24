# v32io

[English](README.md) | [Español](README.es.md) | **Français** <!-- langlinks -->

Pilotes et bibliothèques C pour Vircon32 destinés à des périphériques d'entrée
bricolés qui atteignent la console par un port de manette : `v32kbd` (clavier)
et `v32mouse` (souris), tous deux construits sur le noyau `v32io`.

Voici la moitié **v32io** du projet. Son frère, **v32dev** (fichiers, un
terminal et plus encore par la carte mémoire), se trouve dans `../v32dev/` :
voir `../README.md` pour les deux bibliothèques côte à côte, et le README à la
racine du projet pour leur installation. Les deux bibliothèques sont
indépendantes et peuvent servir dans le même programme.

## PILOTES

| Fichier      | Ce que c'est                                                     |
| ------------ | ---------------------------------------------------------------- |
| `v32io.h`    | noyau : lit les 11 contrôles d'une manette et les empaquette     |
| `keyboard.h` | pilote `v32kbd` : événements de touches                          |
| `mouse.h`    | pilote `v32mouse` : mouvement et boutons                         |

Les pilotes v32kbd et v32mouse incluent tous deux l'en-tête `v32io.h` pour gérer
les entrées des boutons de la manette. Chacun prend ensuite ces données et les
traite selon son propre schéma.

## VERSION, COMPILATION ET INSTALLATION

La bibliothèque a une version, `V32IO_VERSION` (une chaîne comme
`"20261223-dev"` : la date de publication, puis `-dev` ou `-release`) et
`V32IO_VERSION_NUMBER` (la date sous forme de nombre, `20261223`, à comparer à
l'exécution : le compilateur C de Vircon32 n'a pas de `#if`). Toutes deux sont
définies dans `v32io.h`, et y sont estampillées par `make version` à partir du
fichier `VERSION` à la racine du projet, qui est la source unique de la version.

`lib/v32io/Makefile` (ce dossier) s'occupe de la bibliothèque seul (le Makefile
à la racine du projet l'appelle, ajoute les pages de manuel et les documents, et
choisit si v32io, v32dev ou les deux sont installés) :

| Commande         | Ce qu'elle fait                                                          |
| ---------------- | ------------------------------------------------------------------------ |
| `make`           | construit les cartouches de démonstration dans `demos/bin` (nécessite les DevTools) |
| `make check`     | compile seulement les en-têtes et les démonstrations                     |
| `make version`   | estampille `VERSION` et la date du jour dans les en-têtes                |
| `make install`   | copie les en-têtes dans le dossier `include/` des DevTools               |
| `make uninstall` | les supprime                                                             |

Les outils du compilateur (`compile`, `assemble`, `packrom`) sont pris dans
`DEVTOOLS=<dossier>` s'il est donné, puis dans le `PATH`. Les en-têtes sont
installés dans le dossier où les DevTools de Vircon32 gardent les leurs
(`/usr/local/Vircon32/DevTools/include` sous Linux et macOS,
`<prefix>/DevTools/include` sous Windows ; `PREFIX`, `INCDIR` et `DESTDIR`
fonctionnent comme d'habitude). Le compilateur de Vircon32 n'a pas d'option `-I`
et trouve dans ce dossier les en-têtes qu'inclut un programme ; une fois
installés, un programme n'a donc besoin que de

```
#include "keyboard.h"
```

Les démonstrations de ce dossier incluent `"../keyboard.h"` à la place, puisqu'elles
se trouvent à côté des en-têtes dans l'arborescence des sources. Tout le
reste (les pages de manuel de chaque en-tête et fonction, `man v32kbd_read`)
s'installe depuis la racine du projet (voir son README) ; les pages de manuel de
cette bibliothèque se trouvent dans `man/v32io/man3`. La vue d'ensemble
(`man v32io`) existe aussi en espagnol et en français (`man/v32io/es`,
`man/v32io/fr`) ; les autres pages sont en anglais.

## DÉMONSTRATIONS

| Fichier      | Ce que c'est                                                     |
| ------------ | ---------------------------------------------------------------- |
| `v32kbd.c`   | programme de test du clavier : saisir du texte à l'écran         |
| `v32mouse.c` | programme de test de la souris : dessiner à l'écran              |

Le clavier est attendu sur la **manette 3** (id de port 2) et la souris sur la
**manette 4** (id de port 3), les places habituelles dans tous les outils v32.

Un programme n'inclut que le ou les pilotes dont il a besoin ; chacun inclut le
noyau. Le clavier et la souris peuvent servir en même temps, chacun sur son
propre port de manette.

## FONCTIONNEMENT DES PÉRIPHÉRIQUES

Un périphérique v32io est vu par la console comme une manette ordinaire, mais
ses 11 contrôles portent des données au lieu d'appuis de jeu. Le noyau les
empaquette en une seule valeur, les **contrôles empaquetés**, avec un bit par
contrôle dans l'ordre des ports INP de la console :

| Bit | IOPort  | Contrôle                 | Masque de `v32io.h` | v32kbd                  | v32mouse                       |
| --- | ------- | ------------------------ | ------------------- | ----------------------- | ------------------------------ |
| 0   | `0x402` | `INP_GamepadLeft`        | `V32IO_LEFT`        | strobe                  | compteur X : trit −            |
| 1   | `0x403` | `INP_GamepadRight`       | `V32IO_RIGHT`       | strobe                  | compteur X : trit +            |
| 2   | `0x404` | `INP_GamepadUp`          | `V32IO_UP`          | touche appuyée          | compteur Y : trit −            |
| 3   | `0x405` | `INP_GamepadDown`        | `V32IO_DOWN`        | touche relâchée         | compteur Y : trit +            |
| 4   | `0x406` | `INP_GamepadButtonStart` | `V32IO_START`       | code de touche, bit 0   | bouton du milieu               |
| 5   | `0x407` | `INP_GamepadButtonA`     | `V32IO_A`           | code de touche, bit 1   | bouton gauche                  |
| 6   | `0x408` | `INP_GamepadButtonB`     | `V32IO_B`           | code de touche, bit 2   | bouton droit                   |
| 7   | `0x409` | `INP_GamepadButtonX`     | `V32IO_X`           | code de touche, bit 3   | compteur X : Gray haut         |
| 8   | `0x40A` | `INP_GamepadButtonY`     | `V32IO_Y`           | code de touche, bit 4   | compteur X : Gray bas          |
| 9   | `0x40B` | `INP_GamepadButtonL`     | `V32IO_L`           | code de touche, bit 5   | compteur Y : Gray haut         |
| 10  | `0x40C` | `INP_GamepadButtonR`     | `V32IO_R`           | code de touche, bit 6   | compteur Y : Gray bas          |

Le numéro de bit de chaque contrôle est donc son numéro de port moins `0x402`.

Une règle s'applique à tous les périphériques : la console ne montre jamais des
directions opposées (Gauche + Droite, ou Haut + Bas) appuyées en même temps,
puisqu'appuyer sur l'une relâche l'autre. Les deux protocoles sont conçus pour
que cela n'arrive jamais.

Comme la console lit les manettes une fois par image, chaque pilote doit être
**sondé une fois à chaque image**. Si des images sont sautées, des événements
peuvent être perdus.

## V32IO (NOYAU)

`v32io.h` ignore tout de la signification des données. Il lit les 11 contrôles
d'une manette avec une petite routine en code machine placée en RAM et conserve
les contrôles empaquetés du dernier sondage et ceux du précédent.

```
v32io *io = v32io_init (THIRD_GAMEPAD_PORT);

while (true)
{
    v32io_probe (&io);                  // once per frame
    data = v32io_read (&io);            // packed controls
    ...
}
```

### instance : structure `v32io`

L'id de la manette, les contrôles empaquetés du dernier sondage (`data`) et du
précédent (`previous`), l'état de la connexion, et la routine en RAM.

### initialiser : `v32io_init()`

```
v32io  *v32io_init (int gamepad);
```

Alloue l'instance, génère sa routine en RAM et lit les contrôles une fois, de
sorte que `data` et `previous` commencent avec ce que le périphérique montre à
l'instant.

### libérer : `v32io_free()`

```
void    v32io_free (v32io **io);
```

Libère l'instance et met le pointeur à `NULL`.

### lire les contrôles maintenant : `v32io_scan()`

```
int     v32io_scan (v32io *io);
```

Sélectionne la manette de l'instance, fait un `CALL` de la routine en RAM,
rétablit la manette précédemment sélectionnée et renvoie les contrôles
empaquetés. Il ne met pas à jour `data`/`previous` : les pilotes utilisent
`v32io_probe()` à la place.

La routine n'est générée qu'une fois, par `v32io_init()`, et rangée dans
l'instance (il n'y a donc rien à libérer séparément). Elle lit chaque port de
contrôle INP, le convertit en 0 ou en 1, et les empaquette tous ensemble :

```
routine[0]            = 0x54000000;        // PUSH R0
routine[1]            = 0x54200000;        // PUSH R1
routine[2]            = 0x54400000;        // PUSH R2
routine[3]            = 0x4E200000;        // MOV R1, 0
routine[4]            = 0x00000000;        // immediate
routine[5]            = 0x4C424000;        // MOV R2, R1
for (index            = 0;
     index           <  11;
     index            = index + 1)
{
    offset            = ((index * 5) + 6);
    port              = index + 2;         // 0x402 to 0x40C

    routine[offset]   = 0x5C000400 | port; // IN  R0, port
    routine[offset+1] = 0x24040000;        // IGT R0, R2
    routine[offset+2] = 0x96000000;        // SHL R0, index
    routine[offset+3] = index;             // immediate value
    routine[offset+4] = 0x88200000;        // OR  R1, R0
}

offset                = (index * 5) + 6;
routine[offset]       = 0x4E034000;        // MOV [raw], R1
routine[offset+1]     = (int) &(io -> raw);
routine[offset+2]     = 0x58400000;        // POP R2
routine[offset+3]     = 0x58200000;        // POP R1
routine[offset+4]     = 0x58000000;        // POP R0
routine[offset+5]     = 0x10000000;        // RET
routine[offset+6]     = 0x00000000;        // HLT (for safety)
```

`routine` est un tableau de 68 éléments (67 d'opération, 1 de sécurité `HLT`),
rempli un mot à la fois dans l'ordre croissant : les éléments d'un tableau sont
toujours à des adresses croissantes, ce qui est aussi l'ordre dans lequel le CPU
exécute.

### sonder : `v32io_probe()`

```
bool    v32io_probe (v32io **io);
```

Appelez-la une fois à chaque image. Elle déplace `data` vers `previous` et lit
de nouveaux contrôles empaquetés. Les appels suivants dans la même image ne font
rien (la console ne met à jour les manettes qu'entre les images), de sorte
qu'un pilote ne peut jamais consommer deux fois la même image. Renvoie true
quand les contrôles empaquetés ont changé.

### accesseurs

```
int     v32io_read      (v32io **io);            // packed controls (latest probe)
int     v32io_changed   (v32io **io);            // bits that changed in it
bool    v32io_isdown    (v32io **io, int mask);  // any control in mask held?
bool    v32io_connected (v32io **io);            // gamepad connected?
bool    v32io_plugged   (v32io **io);            // became connected in it?
```

Une manette qui vient d'être connectée montre tous les contrôles relâchés, quoi
que le périphérique ait montré ; `v32io_plugged()` permet aux protocoles qui
dépendent de l'historique (comme les compteurs de la souris) de repartir de zéro.

## V32KBD (CLAVIER)

Le périphérique signale au plus 1 événement de touche par image, et conserve cet
état jusqu'à l'événement suivant. Le **strobe** est ce qui distingue les
événements : le premier événement appuie sur Gauche, le suivant sur Droite, puis
de nouveau sur Gauche... de sorte qu'un nouvel événement est arrivé chaque fois
que le côté appuyé diffère du dernier vu. C'est ce qui permet de recevoir deux
fois de suite la même touche. Avant le premier événement, tous les contrôles
sont relâchés.

### CODES DE TOUCHES

Les codes de touches sont sur 7 bits (de 1 à 127) et identifient des
**touches**, pas des caractères saisis. Les touches qui ont un caractère ASCII
signalent celui qu'elles donnent sans majuscule sur une disposition US : de `a`
à `z`, de `0` à `9`, l'espace et `` ` - = [ ] \ ; ' ,  . /  ``. Majuscule est
signalée comme une touche à part entière, et cette bibliothèque l'applique
(avec le verrouillage des majuscules) pour obtenir le caractère saisi.

Les autres touches utilisent ces codes :

| Code    | Touche (nom `V32KEY_`)          | Code    | Touche (nom `V32KEY_`)   |
| ------- | ------------------------------- | ------- | ------------------------ |
| 1       | `UP`                            | 11      | `RCTRL`                  |
| 2       | `DOWN`                          | 12      | `LALT` (option gauche)   |
| 3       | `LEFT`                          | 13      | `ENTER`                  |
| 4       | `RIGHT`                         | 14 - 25 | `F1` à `F12`             |
| 5       | `CAPSLOCK`                      | 26      | `RALT` (option droite)   |
| 6       | `LSHIFT`                        | 27      | `ESCAPE`                 |
| 7       | `RSHIFT`                        | 28      | `LGUI` (command gauche)  |
| 8       | `BACKSPACE`                     | 29      | `RGUI` (command droite)  |
| 9       | `TAB`                           | 30, 31  | préfixes de page de codes, voir [caractères saisis](#caractères-saisis) |
| 10      | `LCTRL`                         | 127     | `DELETE`                 |

Le code 0 n'est jamais signalé. Les touches du pavé numérique signalent les
mêmes codes que leurs équivalents du clavier principal.

### CARACTÈRES SAISIS

Les codes de touches disent quelle touche a été appuyée, pas ce qu'elle a
saisi. Cela suffit pour l'ASCII, mais la disposition de clavier d'un ordinateur
(ou une touche AltGr ou morte) peut saisir des lettres accentuées, un signe
euro et d'autres caractères que possède la police du BIOS. Pour ceux-là, le
périphérique envoie le **caractère** lui-même, dans le jeu de caractères de la
police du BIOS (Windows-1252, avec des caractères de tracé de cadres à la place
des codes 14 à 31), sous forme de 2 événements consécutifs :

| Événement | Code de touche | Signification                                              |
| --------- | -------------- | ---------------------------------------------------------- |
| 1         | 30 ou 31       | **préfixe** de page de codes : 30 (`V32KEY_PAGE_HIGH`) correspond aux caractères 128 à 255, 31 (`V32KEY_PAGE_LOW`) aux caractères 0 à 127 |
| 2         | 0 à 127        | **charge utile** : les 7 bits de poids faible du caractère |

de sorte que caractère = charge utile + 128 après `PAGE_HIGH`, et = charge
utile après `PAGE_LOW` (une charge utile de 0 est valide : c'est le signe euro
sur la page haute). Les deux événements sont envoyés comme des **relâchements**
de touche : un programme construit avec la bibliothèque antérieure à cette
extension ne voit que 2 relâchements de touche (son `v32kbd_read()` saute les
relâchements ; `v32kbd_readevent()` les renvoie comme tels), jamais un appui.
Cette bibliothèque accepte l'une ou l'autre action. Si aucune charge utile ne
suit un préfixe dans les `V32KBD_PAGE_TIMEOUT` images (30), le préfixe est
oublié, et le branchement d'une manette l'oublie aussi. La touche qui a saisi un
caractère n'est pas signalée comme touche.

La bibliothèque met le caractère en file comme un `v32key` dont l'indicateur
`text` est positionné. Voir `docs/v32io/PROTOCOLS.md` pour les choix qui ont été
envisagés, et `docs/v32io/COMPOSE.md` pour savoir comment l'adaptateur matériel
(qui voit des touches, pas des dispositions) permet de les saisir.

### API

Utilisation typique :

```
v32kbd *keyboard  = v32kbd_init (THIRD_GAMEPAD_PORT);  // port id 2

while (true)
{
    v32kbd_probe (&keyboard);           // once per frame

    key           = v32kbd_read (&keyboard);
    while (key   >  0)                  // process all key presses
    {
        ...
        key       = v32kbd_read (&keyboard);
    }

    end_frame ();
}
```

L'API est la même qu'avant la séparation en `v32io` ; les programmes écrits pour
l'ancien `keyboard.h` continuent de fonctionner sans changement.

- **structure `v32key`** : un seul événement de touche dans la liste d'entrée :
  `value` (code de touche ou, pour un caractère saisi, son code dans la police
  du BIOS), `symbol` (caractère saisi, avec majuscule et verrouillage des
  majuscules appliqués tels qu'ils étaient quand la touche a été appuyée),
  `pressed` (true pour un appui, false pour un relâchement ; toujours true pour
  un caractère saisi) et `text` (true pour un caractère saisi).
- **structure `v32kbd`** : une instance de clavier. Elle contient son instance
  `v32io` (`io`), la liste d'entrée, le dernier côté du strobe vu, l'état du
  verrouillage des majuscules et les touches maintenues.
- **`v32kbd_init (int gamepad)`** : alloue l'instance et son instance `v32io`.
  Elle prend le côté actuel du strobe comme point de départ, de sorte qu'un état
  resté dans le périphérique d'avant (le périphérique n'est pas affecté par les
  réinitialisations de la console) n'est pas pris pour une nouvelle touche.
- **`v32kbd_free (v32kbd **)`** : libère l'instance, son instance `v32io` et les
  événements de touches non lus, et met le pointeur à `NULL`.
- **`v32kbd_probe (v32kbd **)`** : appelez-la une fois à chaque image. Elle sonde
  l'instance `v32io` et, si le strobe a changé de côté, ajoute le nouvel
  événement de touche à la liste d'entrée et met à jour les touches maintenues
  et le verrouillage des majuscules. Renvoie true quand un événement de touche a
  été reçu. Jusqu'à 64 événements peuvent attendre dans la liste ; au-delà, les
  nouveaux sont abandonnés.
- **`v32kbd_read (v32kbd **)`** : renvoie le prochain **appui** de touche (les
  relâchements sont sautés) sous la forme de son caractère saisi (compatible
  avec la police du BIOS). Les touches sans caractère renvoient leur code de
  touche, toujours inférieur à 32 ou égal à 127. Un caractère saisi arrive sous
  la forme de son code dans la police du BIOS (de 128 à 255, ou de 32 à 126), et
  un caractère inférieur à 32 sous la forme de ce code plus `V32KBD_GLYPH`
  (256), pour qu'il ne puisse pas être pris pour un code de touche. Renvoie 0
  quand il n'y a plus rien à lire.
- **`v32kbd_glyph (int value)`** : à partir d'une valeur renvoyée par
  `v32kbd_read()`, le caractère de la police du BIOS à dessiner, ou 0 quand ce
  n'est pas un caractère (flèches, touches de fonction, Échap, Entrée,
  Retour arrière...). Typiquement
  `glyph = v32kbd_glyph (key); if (glyph > 0) { text[length] = glyph; ... }`.
- **`v32kbd_readevent (v32kbd **, bool *pressed)`** : comme `v32kbd_read()` mais
  elle renvoie tous les événements de touches (appuis et relâchements) sous la
  forme d'un code de touche, sans majuscule appliquée. Les caractères saisis ne
  sont pas des touches et sont sautés. Utilisez l'une ou l'autre sur un clavier
  donné : toutes deux prennent les événements dans la même liste.
- **`v32kbd_isdown (v32kbd **, int keyval)`** : la touche est-elle maintenue ?
  Pour les modificateurs et les contrôles de type jeu, p. ex.
  `v32kbd_isdown (&keyboard, V32KEY_LCTRL)`.
- **`v32kbd_symbol (v32kbd *, int keyval)`** : applique l'état actuel de
  majuscule et de verrouillage des majuscules à un code de touche (disposition
  US).
- **`v32kbd_scan (v32kbd *)`** : conservée pour la compatibilité ; identique à
  `v32io_scan()` sur l'instance `v32io` du clavier.
- `v32key_newkey()`, `v32kbd_addkey()`, `v32kbd_getkey()` : gestion de la liste
  d'entrée. L'appelant de `v32kbd_getkey()` devient responsable d'appeler
  `free()` sur la touche renvoyée.

## V32MOUSE (SOURIS)

### BOUTONS

Gauche, droit et milieu (clic de la molette) sont signalés tels quels, aussi
longtemps qu'ils sont maintenus. L'adaptateur conserve chaque changement de
bouton pendant au moins 25 ms, de sorte que même un clic très rapide dure plus
d'une image.

### MOUVEMENT

Le mouvement n'est pas envoyé sous forme de deltas (un delta maintenu pendant
une image ne peut pas être distingué du même delta envoyé deux fois). À la
place, le périphérique tient **2 compteurs**, un par axe, qui parcourent un
cycle de 12 positions. Chaque pas fait avancer un compteur d'une position
(droite / bas) ou reculer (gauche / haut), et chaque pas change **exactement un
contrôle**, de sorte que la console ne peut jamais voir un état à mi-chemin
entre 2 positions. À chaque image, la bibliothèque compare les positions des
compteurs aux précédentes.

Chaque compteur est formé d'un code de Gray sur 2 bits (4 groupes) et d'un
**trit** : une paire de directions opposées, que la console ne montre jamais
appuyées en même temps, et qui a donc 3 états (négatif, aucun, positif). Dans
chaque groupe le trit va de négatif à aucun puis positif, et en sens inverse
dans les groupes impairs :

| Position | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
| -------- | - | - | - | - | - | - | - | - | - | - | -- | -- |
| Gray     | 00| 00| 00| 01| 01| 01| 11| 11| 11| 10| 10 | 10 |
| Trit     | − | 0 | + | + | 0 | − | − | 0 | + | + | 0  | −  |

Pour X le trit est Gauche (−) / Droite (+) et le code de Gray est X (haut) et Y
(bas). Pour Y le trit est Haut (−) / Bas (+) et le code de Gray est L (haut) et
R (bas). Au repos après la mise sous tension, les deux compteurs sont à la
position 1, qui n'a aucun contrôle appuyé.

Avec 12 positions, un compteur peut avancer jusqu'à 5 positions par image et
être encore lu correctement (6 ne se distingue pas de −6, et est pris pour une
absence de mouvement). L'adaptateur envoie au plus 1 pas par axe toutes les 5 ms
(la limite est donc de 200 pas par seconde) pour rester dans cette limite, même
pour des images qui arrivent quelques millisecondes en retard.

Cette disposition utilise tous les états que peuvent montrer les 11 contrôles :
7 boutons (128 combinaisons) fois 2 paires de directions (3 états chacune)
donnent 1152 états, soit exactement 8 combinaisons de boutons de souris × 12 ×
12 positions de compteurs. Il ne reste pas de place pour la molette, le
défilement n'est donc pas signalé.

### API

Utilisation typique :

```
v32mouse *mouse  = v32mouse_init (FOURTH_GAMEPAD_PORT);  // port id 3

while (true)
{
    v32mouse_probe (&mouse);            // once per frame
    v32mouse_position (&mouse, &x, &y);

    if (v32mouse_pressed (&mouse, V32MOUSE_LEFT))
    {
        ...                             // clicked at x, y
    }

    end_frame ();
}
```

- **structure `v32mouse`** : une instance de souris. Elle contient son instance
  `v32io` (`io`), les dernières positions des compteurs, le mouvement du dernier
  sondage en pas (`stepx`, `stepy`) et en pixels (`dx`, `dy`), le pointeur (`x`,
  `y`), ses bornes et son échelle, et l'état des boutons (`buttons`, plus
  `down`/`up` pour les changements du dernier sondage).
- **`v32mouse_init (int gamepad)`** : alloue l'instance et son instance `v32io`,
  et prend les positions actuelles des compteurs comme point de départ. Le
  pointeur démarre au centre de l'écran, borné à l'écran (0 à 639, 0 à 359),
  avec une échelle de 2 pixels par pas.
- **`v32mouse_free (v32mouse **)`** : libère l'instance et son instance `v32io`,
  et met le pointeur à `NULL`.
- **`v32mouse_probe (v32mouse **)`** : appelez-la une fois à chaque image. Elle
  sonde l'instance `v32io`, calcule le mouvement, déplace le pointeur et met à
  jour les boutons. Renvoie true si la souris a bougé ou si un bouton a changé.
  Quand la manette vient d'être connectée, les compteurs repartent de zéro
  (aucun mouvement n'est pris sur cette image).
- **`v32mouse_delta (v32mouse **, int *dx, int *dy)`** : mouvement du dernier
  sondage, en pixels. L'un ou l'autre des pointeurs peut être `NULL`.
- **`v32mouse_position (v32mouse **, int *x, int *y)`** : le pointeur.
- **`v32mouse_setposition (v32mouse **, int x, int y)`** : place le pointeur
  (maintenu dans les bornes).
- **`v32mouse_setbounds (v32mouse **, int minx, int miny, int maxx, int maxy)`** :
  zone dans laquelle le pointeur peut se déplacer (bornes incluses).
- **`v32mouse_setscale (v32mouse **, int scale)`** : pixels par pas.
- **`v32mouse_isdown (v32mouse **, int button)`** : le bouton est-il maintenu ?
  Les boutons sont `V32MOUSE_LEFT`, `V32MOUSE_RIGHT`, `V32MOUSE_MIDDLE` (et
  `V32MOUSE_ANY`).
- **`v32mouse_pressed (v32mouse **, int button)`** /
  **`v32mouse_released (v32mouse **, int button)`** : le bouton a-t-il été
  appuyé / relâché lors du dernier sondage ?
- `v32mouse_counter()`, `v32mouse_steps()` : aides au décodage (la position d'un
  compteur à partir des contrôles empaquetés, et le mouvement entre 2
  positions).

## UTILISATION DANS L'ÉMULATEUR

### ÉMULATEUR DE BUREAU MODIFIÉ

Ouvrez le menu Gamepads, choisissez une manette et sélectionnez `v32kbd` ou
`v32mouse` (le correctif et le fork tout prêt sont décrits dans
`emulator/v32io/README.md`).

NOTE : le périphérique émulé `v32kbd` ne peut pas être sélectionné tant qu'une
manette utilise le périphérique `Keyboard` (et inversement), puisque tous deux
ont besoin d'accéder au clavier de l'hôte.

Les raccourcis de l'émulateur (Échap, F2, F4, F5 et les raccourcis Ctrl)
continuent de fonctionner et sont aussi envoyés au programme.

### ADAPTATEUR MATÉRIEL (v32io-pico)

L'adaptateur apparaît comme un joystick nommé `v32io:kbd` ou `v32io:mouse`,
selon ce qui y est branché. Chacun a besoin de son propre profil de joystick
dans l'émulateur : voir le README de l'adaptateur
(`firmware/RP2350-USB-A/README.md`) pour les créer (les deux ont un mode de
configuration pour EditControls).

Les deux profils font la même correspondance, bouton *n* vers contrôle *n*, de
sorte que dans `Config-Controls.xml` ils ne diffèrent que par le surnom, le nom
et le GUID :

```
<joystick nickname="v32io-mouse">
    <guid>...</guid>
    <name>v32io: mouse</name>
    <left button="0" />
    <right button="1" />
    <up button="2" />
    <down button="3" />
    <button-start button="4" />
    <button-a button="5" />
    <button-b button="6" />
    <button-x button="7" />
    <button-y button="8" />
    <button-l button="9" />
    <button-r button="10" />
</joystick>
```

Le GUID (et le nom exact) dépendent du système de l'ordinateur ; le mieux est de
les prendre dans EditControls, qui les affiche pour le périphérique branché.

Les programmes de test attendent le clavier (`v32kbd.c`) sur la **manette 3** (id 2)
et la souris (`v32mouse.c`) sur la **manette 4** (id 3), ce qui laisse les premières manettes libres pour des
manettes ordinaires.
