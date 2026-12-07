# v32dev

[English](README.md) | **Español** | [Français](README.fr.md) <!-- langlinks -->

Controladores y bibliotecas de C para Vircon32 destinados a programas que
hablan con el exterior a través de la **tarjeta de memoria**: leer y escribir
archivos del ordenador anfitrión (`storage.h`), un terminal (`serial.h`) y,
más adelante, una red (`network.h`, `netplay.h`). Los dispositivos se
modelan sobre los dispositivos de unix: cada uno de los 4 canales del buzón es
un dispositivo de *bloques*, de *caracteres*, una *tubería* o un *socket*,
anunciado por el anfitrión.

Esta es la mitad **v32dev** del proyecto. Su hermano, **v32io** (un teclado y
un ratón a través de puertos de mando), está en `../v32io/`: véase
`../README.md` para las dos bibliotecas lado a lado, y el README de la raíz del
proyecto para saber cómo se instalan. v32io funciona en hardware real; v32dev
es una característica del emulador que necesita el parche de
`emulator/v32dev/`, y ofrece una entrada y salida de datos rápida y
bidireccional con el emulador.

## CONTROLADORES

| Archivo | Qué es |
| --- | --- |
| `v32dev.h` | núcleo: canales, tipos de dispositivo, flujos, mensajes |
| `storage.h` | dispositivo de bloques: sectores de un archivo del anfitrión |
| `serial.h` | dispositivo de caracteres: un flujo como el de un terminal |

Los controladores incluyen `v32dev.h` para manejar los canales, del mismo modo
que `keyboard.h` y `mouse.h` incluyen `v32io.h`. Un programa incluye solo los
controladores que necesita. Cada controlador se usa a través de su propia
instancia (`storage_init (channel)`, `serial_init (channel)`) en un canal de la
tarjeta, y se pueden usar varios a la vez, uno por canal.

## CÓMO FUNCIONA

Los últimos 64 KiB de la tarjeta de memoria son un buzón de 4 **canales**; cada
uno es un par de anillos (del anfitrión al programa, del programa al
anfitrión) más palabras de control. Un emulador parcheado mantiene el buzón
sincronizado con el archivo de la tarjeta en disco, y un programa anfitrión
(`tools/v32dev.py`) atiende un dispositivo en cada canal. El programa solo lee y
escribe memoria de la tarjeta.

| Capa | Dónde | Qué hace |
| --- | --- | --- |
| Transporte | `emulator/v32dev/v32dev.patch` | mantiene el buzón sincronizado con el archivo, en un orden que es seguro de leer |
| Núcleo de dispositivos | `v32dev.h`, `tools/v32dev.py` (o el anfitrión integrado en el emulador por `emulator/v32dev-server/v32dev-server.patch`) | canales, tipos de dispositivo (clase y género), apertura, vitalidad, flujos y mensajes |
| Controladores de dispositivo | `storage.h`, `serial.h` (más adelante `network.h`, `netplay.h`) | lo que significa una clase de dispositivo (sectores, caracteres, conexiones) |

Una petición y su respuesta tardan al menos un fotograma (el anfitrión solo ve
lo que el programa escribió al final de un fotograma, y el programa solo ve lo
que el anfitrión escribió al principio de uno). **Cada controlador tiene que
sondearse una vez en cada fotograma**; las llamadas que esperan
(`storage_wait_ready`, `storage_read`...) terminan fotogramas por sí mismas y
sondean sobre la marcha. La descripción completa de la disposición, las clases
de dispositivo, los anillos y los protocolos de reinicio está en
`docs/v32dev/PROTOCOL.md`.

### Clases de dispositivo

| Clase | Valor | Como | Controlador |
| --- | --- | --- | --- |
| block | 1 | un disco: sectores de tamaño fijo, acceso aleatorio | `storage.h` |
| char | 2 | un terminal o puerto serie: un flujo de palabras | `serial.h` |
| pipe | 3 | un flujo unidireccional con fin de archivo | reservada |
| socket | 4 | conexiones y datagramas | prevista: `network.h`, `netplay.h` |
| custom | 128-255 | cualquier cosa | el suyo propio, sobre `v32dev.h` |

Un programa dice qué clase espera (`v32dev_init (channel, class)`, que
`storage_init` y `serial_init` hacen por él), y el canal se notifica como
`V32DEV_WRONG` si el anfitrión sirve otra. Qué dispositivo hay en cada canal lo
decide quien formatea la tarjeta e inicia el anfitrión.

### Estados de un canal

| Estado | Significado |
| --- | --- |
| `V32DEV_NOCARD` | no hay ninguna tarjeta de memoria conectada |
| `V32DEV_NOEMU` | la tarjeta no tiene un buzón activo: no está formateada, `V32DEV_DISABLE` está activado, o el emulador no tiene el parche |
| `V32DEV_NOHOST` | el buzón está activo pero nadie atiende este canal |
| `V32DEV_WRONG` | un anfitrión sirve un dispositivo de otra clase |
| `V32DEV_READY` | el canal se puede usar |

`v32dev_state()` da el estado, y `v32dev_events()` lo ocurrido en el último
sondeo (`V32DEV_EV_OPEN`, `V32DEV_EV_LOST`, `V32DEV_EV_RESET` cuando el
anfitrión se reinició).

## INICIO RÁPIDO

1. Aplique el parche al código fuente del emulador y compílelo:
   `cd ComputerSoftware && patch -p0 < v32dev.patch` (pruebe antes con
   `--dry-run`). Solo toca `DesktopEmulator/ConsoleLogic/V32Console.{cpp,hpp}` y
   `V32MemoryCardController.{cpp,hpp}`. Véase `emulator/v32dev/README.md`.
   Para que sea el propio emulador quien atienda la tarjeta (los pasos 2 y 3 de
   abajo se hacen entonces desde su menú **Memory card → v32dev server**, con
   cualquier tarjeta), aplique también encima
   `emulator/v32dev-server/v32dev-server.patch`: véase
   `emulator/v32dev-server/README.md`.
2. Formatee una tarjeta y sirva un archivo en ella (un archivo de texto, en
   modo de bytes, un carácter por palabra):

   ```
   tools/v32dev.py format game.memc --ch0 storage --ch1 serial
   tools/v32dev.py serve  game.memc --ch0 storage:notes.txt,bytes --ch1 serial:stdio
   ```
3. Ejecute un programa que lo use con `game.memc` como tarjeta de memoria.
   Formatee antes de que el emulador cargue la tarjeta (nunca formatee una
   tarjeta que el emulador ha cargado). El anfitrión puede iniciarse antes o
   después del programa, y reiniciarse mientras este se ejecuta.

En un programa:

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

`storage_probe()` (o las demás llamadas bloqueantes, que lo hacen) debe
ejecutarse una vez por fotograma, como `v32io_probe()`. Toda llamada que espera
termina fotogramas mientras tanto; la familia no bloqueante
`storage_read_begin()` permite que el programa siga dibujando.

## QUÉ ES CADA COSA EN UN PROGRAMA

| Usted quiere | Use |
| --- | --- |
| saber si el buzón funciona | `v32dev_state()`: `NOCARD`, `NOEMU`, `NOHOST`, `WRONG`, `READY` |
| un archivo o una imagen de disco | `storage.h` |
| un terminal | `serial.h` |
| un nuevo tipo de dispositivo | `v32dev.h` (`v32dev_init`, `v32dev_probe`, `v32dev_send`/`v32dev_recv`, o `v32dev_read`/`v32dev_write`) más una clase de dispositivo en el anfitrión (`Device` en `tools/v32dev.py`) |

La API de cada cabecera está documentada en las páginas de manual:
`man v32dev`, `man v32dev.h`, `man storage.h`, `man serial.h`, y una página para
cada función (`man storage_read`) y constante (`man V32DEV_READY`). Están en
`man/v32dev/man3` y se instalan con la biblioteca. La visión general
(`man v32dev`) también está en español y en francés (`man/v32dev/es`,
`man/v32dev/fr`); las demás páginas están en inglés.

## LA HERRAMIENTA ANFITRIONA

`tools/v32dev.py` (Python 3, sin dependencias; solo lee y escribe el archivo de
la tarjeta, así que también funciona en Windows):

```
v32dev.py format game.memc --ch0 storage --ch1 serial     # declare types (creates the card if needed)
v32dev.py serve  game.memc --ch0 storage:disk.img --ch1 serial:stdio
v32dev.py info   game.memc
```

Dispositivos para `serve`: `storage:FILE[,bytes][,ro][,sector=N][,create=SECTORS]`,
`serial:stdio`, `serial:echo`. También puede usarse como módulo (`Host`,
`Channel`, `StorageDevice`, `SerialDevice`) para escribir otros dispositivos.

## VERSIÓN, COMPILACIÓN E INSTALACIÓN

La versión de la biblioteca es la de todo el proyecto (`../../VERSION`).
`make version` en la raíz del proyecto la estampa en el banner `File version` de
cada cabecera y en las páginas de manual. (`V32DEV_VERSION` en `v32dev.h` es la
versión del **protocolo** del buzón, no de la publicación; la biblioteca la
comprueba.)

`lib/v32dev/Makefile` (esta carpeta) se ocupa de la biblioteca por sí solo (el
Makefile de la raíz del proyecto lo llama, y añade las páginas de manual y los
documentos, y elige si se instalan v32io, v32dev o ambos):

| Orden | Qué hace |
| --- | --- |
| `make` | construye el cartucho de demostración en `demos/bin` (necesita las DevTools) |
| `make check` | solo compila las cabeceras y las demostraciones |
| `make version` | estampa la fecha en las cabeceras |
| `make install` | copia las cabeceras en la carpeta `include/` de las DevTools |
| `make uninstall` | las elimina |

Las herramientas del compilador (`compile`, `assemble`, `packrom`) se toman de
`DEVTOOLS=<carpeta>` si se indica, y si no del `PATH`. Las cabeceras se instalan
en la carpeta donde las DevTools de Vircon32 guardan las suyas
(`/usr/local/Vircon32/DevTools/include` en Linux y macOS,
`<prefix>/DevTools/include` en Windows; `PREFIX`, `INCDIR` y `DESTDIR`
funcionan como de costumbre), junto a las de v32io: sin subcarpeta. El
compilador de Vircon32 no tiene la opción `-I` y encuentra en esa carpeta las
cabeceras que incluye un programa, de modo que una vez instaladas un programa
solo necesita

```
#include "storage.h"
```

La demostración de esta carpeta incluye `"../storage.h"` en su lugar, ya que
está junto a las cabeceras en el árbol de fuentes.

## DEMOSTRACIONES

| Archivo | Qué es |
| --- | --- |
| `storage.c` | explorar (y marcar) un archivo del anfitrión en pantalla |

Espera el dispositivo de almacenamiento en el canal 0 de la tarjeta, y un
anfitrión que sirva allí un archivo (un archivo de texto funciona mejor en modo
de bytes, como dice su código fuente). El cartucho `demos/bin/storage.v32` forma
parte del árbol de fuentes, de modo que puede usarse sin las DevTools.

## PRUEBAS

`tests/v32dev/run.sh <ComputerSoftware con el parche aplicado>` construye el
código parcheado de la consola y ejecuta las pruebas unitarias del parche, una
prueba del orden de escritura, una prueba de transporte de extremo a extremo con
el anfitrión en un proceso aparte, y cartuchos reales compilados con estas
cabeceras (véase `tests/README.md` y el principio de `tests/v32dev/run.sh`).
