# v32io

[English](README.md) | **Español** | [Français](README.fr.md) <!-- langlinks -->

Controladores y bibliotecas de C para Vircon32 para dispositivos de entrada
improvisados que llegan a la consola a través de un puerto de mando: `v32kbd`
(teclado) y `v32mouse` (ratón), ambos construidos sobre el núcleo `v32io`.

Esta es la mitad **v32io** del proyecto. Su hermano, **v32dev** (archivos, un
terminal y más a través de la tarjeta de memoria), está en `../v32dev/`: véase
`../README.md` para las dos bibliotecas lado a lado, y el README de la raíz del
proyecto para saber cómo se instalan. Las dos bibliotecas son independientes y
pueden usarse en el mismo programa.

## CONTROLADORES

| Archivo      | Qué es                                                          |
| ------------ | --------------------------------------------------------------- |
| `v32io.h`    | núcleo: lee los 11 controles de un mando y los empaqueta        |
| `keyboard.h` | controlador `v32kbd`: eventos de teclas                         |
| `mouse.h`    | controlador `v32mouse`: movimiento y botones                    |

Tanto el controlador v32kbd como el v32mouse incluyen la cabecera `v32io.h`
para manejar las entradas de los botones del mando. Cada uno toma después esos
datos y los procesa según su esquema particular.

## VERSIÓN, COMPILACIÓN E INSTALACIÓN

La biblioteca tiene una versión, `V32IO_VERSION` (una cadena como
`"20261223-dev"`: la fecha de publicación, y después `-dev` o `-release`) y
`V32IO_VERSION_NUMBER` (la fecha como número, `20261223`, para comparar en
tiempo de ejecución: el compilador de C de Vircon32 no tiene `#if`). Ambas
están definidas en `v32io.h`, y las estampa allí `make version` a partir del
archivo `VERSION` de la raíz del proyecto, que es la única fuente de la versión.

`lib/v32io/Makefile` (esta carpeta) se ocupa de la biblioteca por sí solo (el
Makefile de la raíz del proyecto lo llama, y añade las páginas de manual y los
documentos, y elige si se instalan v32io, v32dev o ambos):

| Orden            | Qué hace                                                                |
| ---------------- | ----------------------------------------------------------------------- |
| `make`           | construye los cartuchos de demostración en `demos/bin` (necesita las DevTools) |
| `make check`     | solo compila las cabeceras y las demostraciones                         |
| `make version`   | estampa `VERSION` y la fecha de hoy en las cabeceras                    |
| `make install`   | copia las cabeceras en la carpeta `include/` de las DevTools            |
| `make uninstall` | las elimina                                                             |

Las herramientas del compilador (`compile`, `assemble`, `packrom`) se toman de
`DEVTOOLS=<carpeta>` si se indica, y si no del `PATH`. Las cabeceras se instalan
en la carpeta donde las DevTools de Vircon32 guardan las suyas
(`/usr/local/Vircon32/DevTools/include` en Linux y macOS,
`<prefix>/DevTools/include` en Windows; `PREFIX`, `INCDIR` y `DESTDIR`
funcionan como de costumbre). El compilador de Vircon32 no tiene la opción `-I`
y encuentra en esa carpeta las cabeceras que incluye un programa, de modo que
una vez instaladas un programa solo necesita

```
#include "keyboard.h"
```

Las demostraciones de esta carpeta incluyen `"../keyboard.h"` en su lugar, ya
que están junto a las cabeceras en el árbol de fuentes. Todo lo demás (las
páginas de manual de cada cabecera y función, `man v32kbd_read`) se instala
desde la raíz del proyecto (véase su README); las páginas de manual de esta
biblioteca están en `man/v32io/man3`. La visión general (`man v32io`) también
está en español y en francés (`man/v32io/es`, `man/v32io/fr`); las demás páginas
están en inglés.

## DEMOSTRACIONES

| Archivo      | Qué es                                                          |
| ------------ | --------------------------------------------------------------- |
| `v32kbd.c`   | programa de prueba del teclado: escribir texto en pantalla      |
| `v32mouse.c` | programa de prueba del ratón: dibujar en pantalla               |

El teclado se espera en el **Gamepad 3** (id de puerto 2) y el ratón en el
**Gamepad 4** (id de puerto 3), los sitios habituales en todas las herramientas v32.

Un programa incluye solo los controladores que necesita; cada uno incluye el
núcleo. El teclado y el ratón pueden usarse a la vez, cada uno en su propio
puerto de mando.

## CÓMO FUNCIONAN LOS DISPOSITIVOS

La consola ve un dispositivo v32io como un mando normal, pero sus 11 controles
llevan datos en lugar de pulsaciones de juego. El núcleo los empaqueta en un
único valor, los **controles empaquetados**, con un bit por control en el orden
de los puertos INP de la consola:

| Bit | IOPort  | Control                  | Máscara de `v32io.h` | v32kbd                   | v32mouse                       |
| --- | ------- | ------------------------ | -------------------- | ------------------------ | ------------------------------ |
| 0   | `0x402` | `INP_GamepadLeft`        | `V32IO_LEFT`         | strobe                   | contador X: trit −             |
| 1   | `0x403` | `INP_GamepadRight`       | `V32IO_RIGHT`        | strobe                   | contador X: trit +             |
| 2   | `0x404` | `INP_GamepadUp`          | `V32IO_UP`           | tecla pulsada            | contador Y: trit −             |
| 3   | `0x405` | `INP_GamepadDown`        | `V32IO_DOWN`         | tecla liberada           | contador Y: trit +             |
| 4   | `0x406` | `INP_GamepadButtonStart` | `V32IO_START`        | código de tecla, bit 0   | botón central                  |
| 5   | `0x407` | `INP_GamepadButtonA`     | `V32IO_A`            | código de tecla, bit 1   | botón izquierdo                |
| 6   | `0x408` | `INP_GamepadButtonB`     | `V32IO_B`            | código de tecla, bit 2   | botón derecho                  |
| 7   | `0x409` | `INP_GamepadButtonX`     | `V32IO_X`            | código de tecla, bit 3   | contador X: Gray alto          |
| 8   | `0x40A` | `INP_GamepadButtonY`     | `V32IO_Y`            | código de tecla, bit 4   | contador X: Gray bajo          |
| 9   | `0x40B` | `INP_GamepadButtonL`     | `V32IO_L`            | código de tecla, bit 5   | contador Y: Gray alto          |
| 10  | `0x40C` | `INP_GamepadButtonR`     | `V32IO_R`            | código de tecla, bit 6   | contador Y: Gray bajo          |

Así, el número de bit de cada control es su número de puerto menos `0x402`.

Una regla se aplica a todos los dispositivos: la consola nunca muestra
direcciones opuestas (Izquierda + Derecha, o Arriba + Abajo) pulsadas a la vez,
ya que pulsar una libera la otra. Ambos protocolos están diseñados para que
nunca ocurra.

Como la consola lee los mandos una vez por fotograma, cada controlador tiene que
**sondearse una vez en cada fotograma**. Si se saltan fotogramas, se pueden
perder eventos.

## V32IO (NÚCLEO)

`v32io.h` no sabe nada de lo que significan los datos. Lee los 11 controles de
un mando con una pequeña rutina de código máquina en RAM y guarda los controles
empaquetados del último sondeo y los del anterior.

```
v32io *io = v32io_init (THIRD_GAMEPAD_PORT);

while (true)
{
    v32io_probe (&io);                  // once per frame
    data = v32io_read (&io);            // packed controls
    ...
}
```

### instancia: estructura `v32io`

El id del mando, los controles empaquetados del último sondeo (`data`) y del
anterior (`previous`), el estado de la conexión y la rutina en RAM.

### inicializar: `v32io_init()`

```
v32io  *v32io_init (int gamepad);
```

Reserva la instancia, genera su rutina en RAM y lee los controles una vez, de
modo que `data` y `previous` empiezan con lo que el dispositivo está mostrando
ahora mismo.

### liberar: `v32io_free()`

```
void    v32io_free (v32io **io);
```

Libera la instancia y pone el puntero a `NULL`.

### leer los controles ahora: `v32io_scan()`

```
int     v32io_scan (v32io *io);
```

Selecciona el mando de la instancia, hace `CALL` a la rutina en RAM, restaura el
mando seleccionado anteriormente y devuelve los controles empaquetados. No
actualiza `data`/`previous`: los controladores usan `v32io_probe()` en su lugar.

La rutina se genera una sola vez, en `v32io_init()`, y se guarda en la instancia
(así que no hay nada que liberar por separado). Lee cada puerto de control INP,
lo convierte en un 0 o un 1 y los empaqueta todos juntos:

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

`routine` es una matriz de 68 elementos (67 de operación, 1 de seguridad
`HLT`), empaquetada una palabra a la vez en orden ascendente: los elementos de
una matriz están siempre en direcciones crecientes, que es también el orden en
que la CPU ejecuta.

### sondear: `v32io_probe()`

```
bool    v32io_probe (v32io **io);
```

Llámela una vez en cada fotograma. Mueve `data` a `previous` y lee nuevos
controles empaquetados. Las llamadas posteriores dentro del mismo fotograma no
hacen nada (la consola solo actualiza los mandos entre fotogramas), de modo que
un controlador nunca puede consumir dos veces el mismo fotograma. Devuelve true
cuando los controles empaquetados cambiaron.

### accesores

```
int     v32io_read      (v32io **io);            // packed controls (latest probe)
int     v32io_changed   (v32io **io);            // bits that changed in it
bool    v32io_isdown    (v32io **io, int mask);  // any control in mask held?
bool    v32io_connected (v32io **io);            // gamepad connected?
bool    v32io_plugged   (v32io **io);            // became connected in it?
```

Un mando que acaba de conectarse muestra todos los controles liberados, sea lo
que sea lo que el dispositivo estuviera mostrando; `v32io_plugged()` permite que
los protocolos que dependen del historial (como los contadores del ratón)
empiecen de nuevo.

## V32KBD (TECLADO)

El dispositivo informa de como máximo 1 evento de tecla por fotograma, y
mantiene ese estado hasta el siguiente evento. El **strobe** es lo que
distingue los eventos: el primer evento pulsa Izquierda, el siguiente pulsa
Derecha, luego otra vez Izquierda... de modo que ha llegado un nuevo evento
siempre que el lado pulsado es distinto del último visto. Esto es lo que permite
recibir dos veces seguidas la misma tecla. Antes del primer evento, todos los
controles están sin pulsar.

### CÓDIGOS DE TECLA

Los códigos de tecla son de 7 bits (de 1 a 127) e identifican **teclas**, no
caracteres escritos. Las teclas que tienen un carácter ASCII informan de él tal
como se escribe sin mayúsculas en una disposición de EE. UU.: de `a` a `z`, de
`0` a `9`, el espacio y `` ` - = [ ] \ ; ' ,  . /  ``. La tecla de mayúsculas se
notifica como una tecla propia, y esta biblioteca la aplica (junto con el
bloqueo de mayúsculas) para obtener el carácter escrito.

Las demás teclas usan estos códigos:

| Código  | Tecla (nombre `V32KEY_`)        | Código  | Tecla (nombre `V32KEY_`) |
| ------- | ------------------------------- | ------- | ------------------------ |
| 1       | `UP`                            | 11      | `RCTRL`                  |
| 2       | `DOWN`                          | 12      | `LALT` (option izquierda) |
| 3       | `LEFT`                          | 13      | `ENTER`                  |
| 4       | `RIGHT`                         | 14 - 25 | `F1` a `F12`             |
| 5       | `CAPSLOCK`                      | 26      | `RALT` (option derecha)  |
| 6       | `LSHIFT`                        | 27      | `ESCAPE`                 |
| 7       | `RSHIFT`                        | 28      | `LGUI` (command izquierda) |
| 8       | `BACKSPACE`                     | 29      | `RGUI` (command derecha) |
| 9       | `TAB`                           | 30, 31  | prefijos de página de códigos, véase [caracteres escritos](#caracteres-escritos) |
| 10      | `LCTRL`                         | 127     | `DELETE`                 |

El código 0 nunca se notifica. Las teclas del teclado numérico notifican los
mismos códigos que sus equivalentes del teclado principal.

### CARACTERES ESCRITOS

Los códigos de tecla dicen qué tecla se pulsó, no qué escribió. Eso basta para
ASCII, pero la disposición de teclado de un ordenador (o una tecla AltGr o
muerta) puede escribir letras acentuadas, un signo de euro y otros caracteres
que tiene la fuente de la BIOS. Para ellos el dispositivo envía el propio
**carácter**, en el juego de caracteres de la fuente de la BIOS (Windows-1252,
con caracteres de dibujo de cajas en lugar de los códigos 14 a 31), como 2
eventos consecutivos:

| Evento | Código de tecla | Significado                                                  |
| ------ | --------------- | ------------------------------------------------------------ |
| 1      | 30 o 31         | **prefijo** de página de códigos: 30 (`V32KEY_PAGE_HIGH`) son los caracteres de 128 a 255, 31 (`V32KEY_PAGE_LOW`) los de 0 a 127 |
| 2      | 0 a 127         | **carga**: los 7 bits bajos del carácter                     |

de modo que carácter = carga + 128 tras `PAGE_HIGH`, y = carga tras `PAGE_LOW`
(una carga de 0 es válida: es el signo de euro en la página alta). Ambos eventos
se envían como **liberaciones** de tecla: un programa construido con la
biblioteca anterior a esta ampliación solo ve 2 liberaciones de tecla (su
`v32kbd_read()` se salta las liberaciones; `v32kbd_readevent()` las devuelve
como tales), nunca una pulsación. Esta biblioteca acepta cualquiera de las dos
acciones. Si no sigue ninguna carga a un prefijo en `V32KBD_PAGE_TIMEOUT`
fotogramas (30), el prefijo se olvida, y conectar un mando también lo olvida. La
tecla que escribió un carácter no se notifica como tecla.

La biblioteca pone el carácter en cola como un `v32key` con el indicador `text`
activado. Véase `docs/v32io/PROTOCOLS.md` para las opciones que se
consideraron, y `docs/v32io/COMPOSE.md` para saber cómo el adaptador de hardware
(que ve teclas, no disposiciones) permite escribirlos.

### API

Uso típico:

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

La API es la misma que antes de la separación en `v32io`; los programas
escritos para el `keyboard.h` anterior siguen funcionando sin cambios.

- **estructura `v32key`**: un único evento de tecla en la lista de entrada:
  `value` (código de tecla o, para un carácter escrito, su código de la fuente
  de la BIOS), `symbol` (carácter escrito, con mayúsculas y bloqueo de
  mayúsculas aplicados tal como estaban cuando se pulsó la tecla), `pressed`
  (true para pulsación, false para liberación; siempre true para un carácter
  escrito) y `text` (true para un carácter escrito).
- **estructura `v32kbd`**: una instancia de teclado. Contiene su instancia
  `v32io` (`io`), la lista de entrada, el último lado del strobe visto, el
  estado del bloqueo de mayúsculas y qué teclas están pulsadas.
- **`v32kbd_init (int gamepad)`**: reserva la instancia y su instancia `v32io`.
  Toma el lado actual del strobe como punto de partida, de modo que un estado
  que quedó en el dispositivo de antes (el dispositivo no se ve afectado por los
  reinicios de la consola) no se toma como una tecla nueva.
- **`v32kbd_free (v32kbd **)`**: libera la instancia, su instancia `v32io` y los
  eventos de tecla sin leer, y pone el puntero a `NULL`.
- **`v32kbd_probe (v32kbd **)`**: llámela una vez en cada fotograma. Sondea la
  instancia `v32io` y, si el strobe cambió de lado, añade el nuevo evento de
  tecla a la lista de entrada y actualiza las teclas pulsadas y el bloqueo de
  mayúsculas. Devuelve true cuando se recibió un evento de tecla. En la lista
  pueden esperar hasta 64 eventos; más allá, los nuevos se descartan.
- **`v32kbd_read (v32kbd **)`**: devuelve la siguiente **pulsación** de tecla
  (las liberaciones se saltan) como su carácter escrito (compatible con la
  fuente de la BIOS). Las teclas sin carácter devuelven su código de tecla, que
  es siempre menor que 32 o 127. Un carácter escrito llega como su código de la
  fuente de la BIOS (de 128 a 255, o de 32 a 126), y uno menor que 32 como ese
  código más `V32KBD_GLYPH` (256), de modo que no pueda confundirse con un
  código de tecla. Devuelve 0 cuando no queda nada por leer.
- **`v32kbd_glyph (int value)`**: a partir de un valor devuelto por
  `v32kbd_read()`, el carácter de la fuente de la BIOS que hay que dibujar, o 0
  cuando no es un carácter (flechas, teclas de función, Escape, Enter,
  Retroceso...). Típicamente
  `glyph = v32kbd_glyph (key); if (glyph > 0) { text[length] = glyph; ... }`.
- **`v32kbd_readevent (v32kbd **, bool *pressed)`**: como `v32kbd_read()` pero
  devuelve todos los eventos de tecla (pulsaciones y liberaciones) como un
  código de tecla, sin mayúsculas aplicadas. Los caracteres escritos no son
  teclas y se saltan. Use una u otra en un teclado dado: ambas toman los eventos
  de la misma lista.
- **`v32kbd_isdown (v32kbd **, int keyval)`**: ¿está pulsada la tecla? Para
  modificadores y controles de tipo juego, p. ej.
  `v32kbd_isdown (&keyboard, V32KEY_LCTRL)`.
- **`v32kbd_symbol (v32kbd *, int keyval)`**: aplica el estado actual de
  mayúsculas y bloqueo de mayúsculas a un código de tecla (disposición de
  EE. UU.).
- **`v32kbd_scan (v32kbd *)`**: se conserva por compatibilidad; igual que
  `v32io_scan()` sobre la instancia `v32io` del teclado.
- `v32key_newkey()`, `v32kbd_addkey()`, `v32kbd_getkey()`: manejo de la lista de
  entrada. Quien llama a `v32kbd_getkey()` pasa a ser responsable de llamar a
  `free()` sobre la tecla devuelta.

## V32MOUSE (RATÓN)

### BOTONES

Izquierdo, derecho y central (clic de la rueda) se notifican tal cual, mientras
se mantengan pulsados. El adaptador mantiene cada cambio de botón durante al
menos 25 ms, de modo que incluso un clic muy rápido dura más de un fotograma.

### MOVIMIENTO

El movimiento no se envía como deltas (un delta que se mantiene durante un
fotograma no se puede distinguir del mismo delta enviado dos veces). En su
lugar, el dispositivo mantiene **2 contadores**, uno por eje, que recorren un
ciclo de 12 posiciones. Cada paso mueve un contador una posición hacia delante
(derecha / abajo) o hacia atrás (izquierda / arriba), y cada paso cambia
**exactamente un control**, de modo que la consola nunca puede ver un estado a
medio camino entre 2 posiciones. En cada fotograma, la biblioteca compara las
posiciones de los contadores con las anteriores.

Cada contador se compone de un código Gray de 2 bits (4 grupos) y un **trit**:
un par de direcciones opuestas, que la consola nunca muestra pulsadas a la vez,
de modo que tiene 3 estados (negativo, ninguno, positivo). Dentro de cada grupo
el trit va de negativo a ninguno y a positivo, y en los grupos impares al
revés:

| Posición | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
| -------- | - | - | - | - | - | - | - | - | - | - | -- | -- |
| Gray     | 00| 00| 00| 01| 01| 01| 11| 11| 11| 10| 10 | 10 |
| Trit     | − | 0 | + | + | 0 | − | − | 0 | + | + | 0  | −  |

Para X el trit es Izquierda (−) / Derecha (+) y el código Gray es X (alto) e Y
(bajo). Para Y el trit es Arriba (−) / Abajo (+) y el código Gray es L (alto) y
R (bajo). En reposo tras el encendido, ambos contadores están en la posición 1,
que no tiene ningún control pulsado.

Con 12 posiciones, un contador puede moverse hasta 5 posiciones por fotograma y
seguir leyéndose correctamente (6 no se distingue de −6, y se toma como ausencia
de movimiento). El adaptador envía como máximo 1 paso por eje cada 5 ms (de modo
que el límite es de 200 pasos por segundo) para mantenerse dentro de eso,
incluso con fotogramas que llegan unos milisegundos tarde.

Esta disposición usa todos los estados que pueden mostrar los 11 controles: 7
botones (128 combinaciones) por 2 pares de direcciones (3 estados cada uno)
hacen 1152 estados, que es exactamente 8 combinaciones de botones del ratón × 12
× 12 posiciones de los contadores. No queda sitio para la rueda, de modo que el
desplazamiento no se notifica.

### API

Uso típico:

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

- **estructura `v32mouse`**: una instancia de ratón. Contiene su instancia
  `v32io` (`io`), las últimas posiciones de los contadores, el movimiento del
  último sondeo en pasos (`stepx`, `stepy`) y en píxeles (`dx`, `dy`), el
  puntero (`x`, `y`), sus límites y su escala, y los estados de los botones
  (`buttons`, más `down`/`up` para los cambios del último sondeo).
- **`v32mouse_init (int gamepad)`**: reserva la instancia y su instancia `v32io`,
  y toma las posiciones actuales de los contadores como punto de partida. El
  puntero empieza en el centro de la pantalla, limitado a la pantalla (0 a 639,
  0 a 359), con una escala de 2 píxeles por paso.
- **`v32mouse_free (v32mouse **)`**: libera la instancia y su instancia `v32io`,
  y pone el puntero a `NULL`.
- **`v32mouse_probe (v32mouse **)`**: llámela una vez en cada fotograma. Sondea
  la instancia `v32io`, calcula el movimiento, mueve el puntero y actualiza los
  botones. Devuelve true si el ratón se movió o algún botón cambió. Cuando el
  mando acaba de conectarse, los contadores empiezan de nuevo (no se toma ningún
  movimiento de ese fotograma).
- **`v32mouse_delta (v32mouse **, int *dx, int *dy)`**: movimiento en el último
  sondeo, en píxeles. Cualquiera de los dos punteros puede ser `NULL`.
- **`v32mouse_position (v32mouse **, int *x, int *y)`**: el puntero.
- **`v32mouse_setposition (v32mouse **, int x, int y)`**: coloca el puntero
  (manteniéndolo dentro de los límites).
- **`v32mouse_setbounds (v32mouse **, int minx, int miny, int maxx, int maxy)`**:
  área en la que puede moverse el puntero (inclusive).
- **`v32mouse_setscale (v32mouse **, int scale)`**: píxeles por paso.
- **`v32mouse_isdown (v32mouse **, int button)`**: ¿está pulsado el botón? Los
  botones son `V32MOUSE_LEFT`, `V32MOUSE_RIGHT`, `V32MOUSE_MIDDLE` (y
  `V32MOUSE_ANY`).
- **`v32mouse_pressed (v32mouse **, int button)`** /
  **`v32mouse_released (v32mouse **, int button)`**: ¿se pulsó / soltó el botón
  en el último sondeo?
- `v32mouse_counter()`, `v32mouse_steps()`: ayudas de decodificación (la
  posición de un contador a partir de los controles empaquetados, y el
  movimiento entre 2 posiciones).

## USO EN EL EMULADOR

### EMULADOR DE ESCRITORIO MODIFICADO

Abra el menú Gamepads, elija un mando y seleccione `v32kbd` o `v32mouse` (el
parche y la bifurcación ya preparada se describen en
`emulator/v32io/README.md`).

NOTA: El dispositivo emulado `v32kbd` no puede seleccionarse mientras algún
mando use el dispositivo `Keyboard` (y viceversa), ya que ambos necesitan
acceso al teclado del anfitrión.

Las teclas rápidas del emulador (Esc, F2, F4, F5 y los atajos con Ctrl) siguen
funcionando y también se envían al programa.

### ADAPTADOR DE HARDWARE (v32io-pico)

El adaptador aparece como un joystick llamado `v32io:kbd` o `v32io:mouse`,
según lo que se conecte a él. Cada uno necesita su propio perfil de joystick en
el emulador: véase el README del adaptador
(`firmware/RP2350-USB-A/README.md`) para crearlos (ambos tienen un modo de
configuración para EditControls).

Ambos perfiles asignan igual, el botón *n* al control *n*, de modo que en
`Config-Controls.xml` solo se diferencian en el apodo, el nombre y el GUID:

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

El GUID (y el nombre exacto) dependen del sistema del ordenador, de modo que lo
mejor es tomarlos de EditControls, que los muestra para el dispositivo
conectado.

Los programas de prueba esperan el teclado (`v32kbd.c`) en el **Gamepad 3** (id 2)
y el ratón (`v32mouse.c`) en el **Gamepad 4** (id 3), dejando libres los primeros mandos para los normales.
