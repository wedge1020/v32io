# v32io y v32dev

[English](README.md) | **Español** | [Français](README.fr.md) <!-- langlinks -->

Formas de que un programa de Vircon32 llegue más allá de la consola: accesorios
de hardware y características del emulador, y los controladores de C de Vircon32
para el propio entorno (cabeceras que se incluyen en su CART o BIOS) que los
aprovechan.

El proyecto tiene dos componentes. Son independientes, comparten la misma
versión y la misma disposición de instalación, y pueden instalarse juntos o de
uno en uno.

| | **v32io** | **v32dev** |
| --- | --- | --- |
| Qué da a un programa | un teclado y un ratón | archivos del anfitrión, un terminal, más adelante una red |
| Lo transporta | los 11 controles de un puerto de mando | la tarjeta de memoria (un buzón en sus últimos 64 KiB) |
| Necesita | un adaptador RP2350-USB-A / -USB-C / -USB-CM *o* un emulador con los parches de v32io | un emulador con el parche de v32dev, y la herramienta anfitriona *o* el parche v32dev-server (un anfitrión integrado en el emulador) |
| Funciona en hardware real | sí (con el adaptador) | no (es una característica del emulador) |
| Controladores de C | `v32io.h`, `keyboard.h`, `mouse.h` | `v32dev.h`, `storage.h`, `serial.h` |
| Manual | `man v32io` | `man v32dev` |
| Por dónde empezar | [`lib/v32io/README.es.md`](lib/v32io/README.es.md) | [`lib/v32dev/README.es.md`](lib/v32dev/README.es.md) |

## v32io: teclado y ratón a través de puertos de mando

La consola ve un dispositivo v32io como un mando normal, pero sus 11 controles
llevan datos (un evento de tecla, un movimiento del ratón) en lugar de
pulsaciones de juego, y un controlador del programa los decodifica. Las
bibliotecas son `v32io` (el núcleo, que lee y empaqueta los botones), `v32kbd`
(el teclado completo, incluidos los caracteres escritos fuera de ASCII) y
`v32mouse` (un puntero con tres botones).

El conducto fuera de la consola es uno de estos:

* **El adaptador de hardware**: firmware para una placa Waveshare RP2350 (una
  placa de la clase Pi Pico 2) que presenta al ordenador un teclado o un ratón
  USB como un mando USB. Funciona con cualquier emulador de Vircon32, estándar
  o modificado, que no sabe que es otra cosa que un mando. Se admiten tres
  placas, todas con el mismo mando y el mismo comportamiento:

  | Placa | Extremo del ordenador | Extremo del teclado / ratón | Léase primero |
  | --- | --- | --- | --- |
  | RP2350-USB-A | receptáculo tipo C (nativo) | tipo A (host PIO; R13 retirada) | [`firmware/RP2350-USB-A/README.md`](firmware/RP2350-USB-A/README.md) |
  | RP2350-USB-C | receptáculo tipo C (nativo) | receptáculo tipo C (host PIO; R13 retirada) | [`firmware/RP2350-USB-C/README.md`](firmware/RP2350-USB-C/README.md) |
  | RP2350-USB-CM | **conector macho** tipo C (dispositivo PIO) | receptáculo tipo C (host nativo) | [`firmware/RP2350-USB-CM/README.md`](firmware/RP2350-USB-CM/README.md) |

  En la -CM los puertos tienen los papeles opuestos a los de las otras dos.
* **El parche del emulador** (`v32io.patch`): un DesktopEmulator modificado que
  tiene `v32kbd` y `v32mouse` en su menú Gamepads y usa el teclado y el ratón
  del ordenador, sin hardware. Véase
  [`emulator/v32io/README.md`](emulator/v32io/README.md).

Cómo funcionan los dispositivos, los códigos de tecla, la codificación del
movimiento y la API están en [`lib/v32io/README.es.md`](lib/v32io/README.es.md);
los protocolos en [`docs/v32io/PROTOCOLS.md`](docs/v32io/PROTOCOLS.md); cómo
escribir caracteres especiales en el adaptador en
[`docs/v32io/COMPOSE.md`](docs/v32io/COMPOSE.md); cómo compilar el adaptador para
una distribución de teclado distinta de la de EE. UU. (español, alemán, francés,
Dvorak... 350 en total) en [`docs/v32io/LAYOUTS.md`](docs/v32io/LAYOUTS.md).

## v32dev: archivos, un terminal y más a través de la tarjeta de memoria

v32dev permite a un programa intercambiar datos con el ordenador que ejecuta el
emulador, a través de su **tarjeta de memoria**. Un DesktopEmulator parcheado
mantiene sincronizados los últimos 64 KiB del archivo de la tarjeta mientras se
ejecuta el programa, y un programa *anfitrión* (`tools/v32dev.py`) lee y escribe
ese archivo. El programa solo lee y escribe memoria de la tarjeta: ni puertos de
E/S nuevos, ni hardware nuevo.

El buzón tiene 4 canales, y cada uno es un dispositivo al modo de los
dispositivos de unix, anunciado por el anfitrión: un dispositivo de *bloques*
(`storage.h`: sectores de un archivo), un dispositivo de *caracteres*
(`serial.h`: un terminal), y más adelante dispositivos de *tubería* y de
*socket* (`network.h`, `netplay.h`). Del lado de C hay un núcleo, `v32dev.h`,
que incluyen los controladores, igual que `keyboard.h` y `mouse.h` incluyen
`v32io.h`.

El inicio rápido, la API de un vistazo y la herramienta anfitriona están en
[`lib/v32dev/README.es.md`](lib/v32dev/README.es.md); el parche del emulador en
[`emulator/v32dev/README.md`](emulator/v32dev/README.md); la descripción
completa de la disposición y del protocolo en
[`docs/v32dev/PROTOCOL.md`](docs/v32dev/PROTOCOL.md).

El anfitrión no tiene por qué ser un programa aparte: un segundo parche,
[`emulator/v32dev-server/`](emulator/v32dev-server/README.md), lo integra en el
DesktopEmulator. Su menú **Memory card → v32dev server** pone un archivo del
ordenador, o un terminal (entrada y salida estándar, o un puerto TCP local), en
cada canal, con cualquier tarjeta, sin nada que formatear y sin `v32dev.py` que
ejecutar.

## Organización

Todo lo que pertenece a un componente está bajo una carpeta con su nombre, de
modo que cada parte pueda encontrarse, instalarse o dejarse fuera por separado.

| Carpeta | Qué contiene |
| --- | --- |
| `lib/v32io/`, `lib/v32dev/` | las bibliotecas de C de Vircon32 (cabeceras, demostraciones, un `Makefile` y un README cada una); `lib/README.md` es el índice |
| `man/v32io/man3/`, `man/v32dev/man3/` | las páginas de manual de cada componente, sección `3v32`; `man/<componente>/es/man3/` y `fr/man3/` contienen las traducciones al español y al francés de la página de visión general (`man v32io`, `man v32dev`) |
| `docs/v32io/`, `docs/v32dev/` | referencias de los protocolos (v32io: protocolos, escribir caracteres especiales; v32dev: el protocolo) |
| `emulator/v32io/`, `emulator/v32dev/`, `emulator/v32dev-server/` | los parches del DesktopEmulator (`v32dev-server` es un añadido a `v32dev`: el anfitrión integrado en el emulador) |
| `tests/v32io/`, `tests/v32dev/` | las pruebas de extremo a extremo de cada componente; véase `tests/README.md` |
| `firmware/` | firmware del adaptador RP2350-USB-A, -USB-C y -USB-CM (solo v32io) |
| `tools/` | `v32dev.py`, la herramienta anfitriona de v32dev; el generador de la tabla de caracteres (v32io); `v32io-encode.py`, el codificador de referencia del protocolo (v32io; vectores en `tests/vectors/`); `check-firmware-sync.sh` (v32io); las herramientas de páginas de manual, de versión y de instalación de documentos, que sirven a ambos |
| `cmake/` | el script de desinstalación de CMake |
| `.github/` | el flujo de trabajo de publicación (`workflows/release-builds.yml`) y el texto de la página de la publicación (`release-notes.md`) |

## Compilación e instalación

No hay nada que compilar en las bibliotecas mismas: son cabeceras de C de
Vircon32. El proyecto tiene un `Makefile` y, como alternativa que da el mismo
resultado, un `CMakeLists.txt`. Ambos pueden instalar **solo v32io (lo
predeterminado), solo v32dev, o ambos**; las páginas de manual, los documentos y
las demostraciones de un componente se instalan solo cuando se instalan sus
cabeceras.

```
make                              # construye los cartuchos de demostración de ambos componentes
make test                         # versiones estampadas, páginas de manual y sus ejemplos
make sysinstall                   # solo v32io (puede necesitar sudo)
make sysinstall COMPONENTS=v32dev # solo v32dev
make sysinstall COMPONENTS=both   # ambos
make sysuninstall                 # elimina lo que nombra COMPONENTS (las mismas opciones)
make version                      # muestra la versión y la estampa (véase abajo)
make archive                      # ../v32io-project-AAAAMMDD.zip (véase abajo)
```

`sysinstall-v32io`, `sysinstall-v32dev` y `sysinstall-both` (y lo mismo con
`sysuninstall`) son lo mismo en forma de objetivos.

`DEST_LANG=all|en|es|fr` (por omisión `all`) elige el idioma de lo que se
instala, tanto para `make` como para CMake (`-DV32_DEST_LANG=...`):

| `DEST_LANG` | Visión general del manual (`man v32io`, `man v32dev`) | Documentos |
| --- | --- | --- |
| `all` | inglés en `man3`, español y francés en `<mandir>/es/man3` y `<mandir>/fr/man3` (`man` elige uno según `LANG`; `man -L es v32io`) | `README.md`, `README.es.md`, `README.fr.md`, `LIBRARY.md`, `LIBRARY.es.md`, `LIBRARY.fr.md` |
| `en` | inglés | los ingleses |
| `es`, `fr` | ese idioma, en `man3` en lugar de la página en inglés | ese idioma, con los nombres normales (`README.md`, `LIBRARY.md`) |

Las páginas de manual de cada función y los documentos de protocolo están solo
en inglés, y se instalan en todos los casos. (Por ejemplo,
`make sysinstall DEST_LANG=es`.)

```
mkdir build && cd build
cmake ..                          # solo v32io (lo predeterminado)
cmake -DV32_COMPONENTS=v32dev ..  # solo v32dev
cmake -DV32_COMPONENTS=both ..    # ambos
cmake --build .
ctest
cmake --install .                 # puede necesitar sudo
cmake --build . --target uninstall
cpack                             # .tar.gz / .deb / .rpm, o .zip en Windows
```

(`-DCMAKE_INSTALL_PREFIX=<dir>` instala en otro sitio. La elección se hace al
configurar, y el objetivo uninstall elimina lo que dejó esa instalación.)

Ambos instalan (por omisión, con `/usr/local` como prefijo en Linux y macOS):

| Qué | Dónde | Se instala con |
| --- | --- | --- |
| `v32io.h`, `keyboard.h`, `mouse.h` | `Vircon32/DevTools/include/` | v32io |
| `v32dev.h`, `storage.h`, `serial.h` | `Vircon32/DevTools/include/` | v32dev |
| páginas de manual de v32io (`3v32`) | `share/man/man3/` | v32io |
| páginas de manual de v32dev (`3v32`) | `share/man/man3/` | v32dev |
| README, documentos de protocolo, demostraciones | `Vircon32/v32tools/docs/v32io/` | v32io |
| README, documento de protocolo, demostración | `Vircon32/v32tools/docs/v32dev/` | v32dev |

Las cabeceras de ambos componentes van **directamente en la carpeta `include/`
de las DevTools, sin subcarpetas**, porque es donde el compilador de Vircon32
(que no tiene la opción `-I`) busca las cabeceras que incluye un programa: a
partir de ahí un programa dice `#include "keyboard.h"` o `#include "storage.h"`
y nada más. En Windows (MSYS2/MinGW) la disposición es `DevTools/include` bajo
la carpeta de Vircon32, como usan las DevTools.

Nota sobre el nombre: la carpeta que contiene las cabeceras se llama `DevTools`
una vez instaladas las herramientas de Vircon32 (`DevelopmentTools` es solo el
nombre de su carpeta de fuentes en el repositorio ComputerSoftware). Si su
instalación la llama de otro modo, `DEVTOOLS_DIRNAME=<nombre>` (make) o
`-DV32_DEVTOOLS_DIRNAME=<nombre>` (CMake) lo cambia, e `INCDIR=<dir>` /
`-DV32_INSTALL_INCLUDEDIR=<dir>` fija directamente la carpeta de las cabeceras.
`PREFIX` y `DESTDIR` funcionan como de costumbre. `lib/v32io/Makefile` y
`lib/v32dev/Makefile` hacen la parte de biblioteca de cada componente por sí
solos (`make -C lib/v32dev`, véanse los README de allí).

`make test` y `ctest` comprueban que las versiones estampadas coinciden y que
las páginas de manual de ambos componentes están bien formadas. Con las DevTools
de Vircon32 a mano (`DEVTOOLS=<carpeta con compile>` o en el `PATH`), también
compilan los ejemplos de las páginas de manual y las demostraciones. Las pruebas
de extremo a extremo que ejecutan las bibliotecas en la consola del emulador son
`make realcheck` (véase `tests/README.md`).

## Páginas de manual

Cada cabecera tiene una página de manual en la sección `3v32` (la que usa la
biblioteca de C de Vircon32), y también cada función, estructura y constante.
Las páginas están en dos conjuntos, uno por componente, y un conjunto se instala
solo con su componente:

```
man v32io             # visión general de v32io      man v32dev            # visión general de v32dev
man keyboard.h        man mouse.h            man storage.h         man serial.h
man v32kbd_read       man V32KEY_PAGE_HIGH   man storage_read      man V32DEV_READY
```

Están en `man/v32io/man3` y `man/v32dev/man3`; las páginas alias las escribe
`tools/gen-manaliases.py` y las comprueba `tools/lint-man.py` (para eso no hacen
falta ni mandoc ni groff). Las páginas de visión general `man v32io` y
`man v32dev` también están en español y en francés, en `man/<componente>/es/man3`
y `man/<componente>/fr/man3`: véase `DEST_LANG` más arriba para saber cómo se
instalan.

## Versión

`VERSION` contiene la versión, para ambos componentes: la fecha de publicación
como `AAAAMMDD`, y después `-dev` o `-release` (ahora `20261207-dev`). Es la
única fuente de la versión.

```
make version                          # lee VERSION y la estampa en todas partes
make version VERSION=20261201-release # escribe primero VERSION y después la estampa
```

Ambas estampan la versión, y la fecha de hoy, en `lib/v32io/v32io.h`
(`V32IO_VERSION` y `V32IO_VERSION_NUMBER`, que los programas pueden leer), en el
banner `File version` de cada cabecera de ambas bibliotecas, en la línea `.TH`
de cada página de manual en todos los idiomas (que dice `v32io <versión>` o
`v32dev <versión>`, con la fecha en ese idioma) y en la versión citada en los
README. `make version` a secas solo lee `VERSION`: ejecutado de nuevo, no cambia
nada e informa de la versión y de las páginas. (`V=...` es una grafía antigua de
`VERSION=...`.) `make test` comprueba que todo coincide. CMake, `cpack` y los
nombres de los paquetes leen el mismo archivo. (`V32DEV_VERSION` en `v32dev.h`
es la versión del *protocolo* del buzón, no de la publicación.)

## Archivo y publicación

`make archive` crea `../v32io-project-AAAAMMDD.zip`, donde `AAAAMMDD` es la parte
de fecha de `VERSION` (no la fecha de hoy): el árbol tal como lo tiene el
repositorio, incluidos `.github/` y `.gitignore`, sin salidas de compilación,
archivos comprimidos ni los archivos `*.patch` de la raíz. `make clean` elimina
las salidas de compilación, `*.zip`, `*.tar.gz`, los `*.patch` de la raíz y
cualquier `../v32io-project*.zip` anterior. Los archivos `.patch` de `emulator/`
son fuentes, y se quedan.

El flujo de trabajo de GitHub `.github/workflows/release-builds.yml` (se ejecuta
a mano con `test` o `release`) no tiene nada que compilar: comprueba las
versiones estampadas y empaqueta `v32io-<VERSION>.zip`, que se descomprime en la
carpeta `Vircon32` (las cabeceras en `DevTools/include`, como las deja
`make sysinstall`, y los documentos, páginas de manual, herramientas anfitrionas,
cartuchos de demostración e imágenes de firmware del adaptador en `v32tools`). Su
texto para la página de la publicación es `.github/release-notes.md`.

## Traducciones

Este README, el README de cada biblioteca (`lib/v32io/README.md`,
`lib/v32dev/README.md`) y las visiones generales del manual `man v32io` y
`man v32dev` están disponibles en inglés, español y francés. Las páginas de
manual de cada función y constante, los documentos de protocolo (`docs/`), el
índice `lib/README.md`, los README del firmware y de los parches del emulador, y
la documentación de las pruebas están solo en inglés.
