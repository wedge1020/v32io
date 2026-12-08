v32io adapter firmware, Spanish keyboard layout (V32_LAYOUT=es), built from the
20261207-dev source tree with Pico SDK 2.3.1 and arm-none-eabi-gcc 13.3.1.

  v32io_pico-es.uf2      Waveshare RP2350-USB-A
  v32io_usb_c-es.uf2     RP2350-USB-C
  v32io_usb_cm-es.uf2    RP2350-USB-CM

Flash like the stock images: hold BOOT while plugging in the type C port, and copy
the file to the drive that appears.

NOT TESTED ON HARDWARE. These were built and checked on a PC only. They include
the compose layer (AltGr, Alt codes), which the .uf2 files committed in the
repository (built before it was added) do not.
