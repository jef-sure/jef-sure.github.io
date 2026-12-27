---
title: ESP32 components for displays, touch and sensors
description: Components for ESP-IDF programs on ESP32 microcontrollers - the DGX display library, touch input, widgets, LVGL, a game engine, board descriptions, NFC readers and sensors.
hide:
  - navigation
  - toc
---

<div class="start" markdown>
<div markdown>

# ESP32 components for displays, touch and sensors

Libraries in C for ESP-IDF programs. All of them are in the ESP Component
Registry, and a project takes one with a single command:

```sh
idf.py add-dependency "jef-sure/dgx"
```

I'm [Anton Petrusevich](about/index.md). I write them mostly as a hobby, for
the clocks and other devices I build.

[Start with DGX](dgx/index.md){ .md-button .md-button--primary }
[All components](components/index.md){ .md-button }

</div>
<div markdown>

<video src="home/clock.mp4" poster="home/clock.png" width="1280" height="960" autoplay loop muted playsinline aria-label="The clock writes the time, the weather and the name of a town with a pen; then the minute and the weather change"></video>

[![12:05, rain and sun, 12°C and "Neustadt an der Weinstraße", all in a handwritten font](home/clock.png){ .still }](handwritten-clock/index.md)

The [handwritten clock](handwritten-clock/index.md) as the CYD shows it, an
ESP32 board with a 2.8-inch 320×240 display. Drawn with DGX; the video comes
from the clock's own code, run on a PC.

</div>
</div>

## Scripts in Tcl

<div class="topic" markdown>
<div markdown>

DGX has an interpreter for a dialect of Tcl 8.6. Scripts are compiled to
bytecode when the firmware is built, so a misspelt command stops the build,
and the bytecode runs from flash.

Thirteen small programs in Tcl take 72% of the time of Lua 5.5.1 on an ESP32
and 34% of its RAM. Lua takes less flash: 141 KB against about 285 KB. On a
chip with 4 MB of flash and some 300 KB of free RAM, a kilobyte of flash
usually matters less than a kilobyte of RAM.

Tcl is ahead most where one command computes an expression over all the
numbers of an array. Lua is ahead in a heap sort and in a search through a
maze.

[Get started with Tcl](dgx/tcl-start-en.md){ .md-button .md-button--primary }
[How it was measured](dgx/benchmarks-en.md#tcl-beside-lua){ .md-button }

</div>
<div class="bars">
<p>Average time of the thirteen programs on an ESP32, Tcl = 1</p>
<div class="bar own"><span>Tcl</span><span style="--n: 1"></span><span>1</span></div>
<div class="bar"><span>Lua 5.5.1</span><span style="--n: 1.39"></span><span>1.4</span></div>
<div class="bar"><span>MicroPython 1.29.0</span><span style="--n: 3.73"></span><span>3.7</span></div>
<p>Less is better. The geometric mean of thirteen ratios.</p>
</div>
</div>

## Displays

<div class="parts" markdown>

-   **[DGX](dgx/index.md)**

    The display library: SPI, QSPI, I2C, parallel, RGB and MIPI-DSI panels,
    fonts, pictures, charts, handwriting. Programs in C, scripts in Tcl.

-   **[DGX-UI](dgx-ui/index.md)**

    Light widgets in rows and columns. Only what changed is written to the
    display.

-   **[DGX-DI](dgx-di/index.md)**

    Touch input: gestures, buttons, a game pad and a keyboard on the display.

-   **[DGX-LVGL](dgx-lvgl/index.md)**

    LVGL on the displays and touch panels that DGX and DGX-DI drive.

-   **[DGX-GE](dgx-ge/index.md)**

    A small engine for 2D and 2.5D games.

-   **[DGX Tcl Extra](dgx-tcl-extra/index.md)**

    Peripherals and the network for Tcl scripts: I2C, UART, sound, Wi-Fi,
    HTTP, MQTT, BLE.

</div>

## Boards

<div class="parts" markdown>

-   **[boards](boards/index.md)**

    Write the program once and choose the board when you build it.

-   **[board-setup](board-setup/index.md)**

    Wi-Fi from a phone, the time from the network and a page of settings.

</div>

## Sensors, readers and character displays

<div class="parts" markdown>

-   **[PN5180](pn5180/index.md)**

    NFC reader for ISO14443A and ISO15693 cards, all the cards in the field
    in one poll.

-   **[PN532](pn532/index.md)**

    NFC reader over SPI, I2C or UART.

-   **[SCD4x](scd4x/index.md)**

    CO2, temperature and humidity: SCD40, SCD41 and SCD43.

-   **[LD2410C](ld2410c/index.md)**

    Human presence radar.

-   **[HD44780](hd44780/index.md)**

    Character LCDs, over I2C or on GPIO.

</div>

## Built with them

<div class="grid cards" markdown>

-   ![Two dark flip cards show 14:11 on a 2.8-inch display, the date below](home/flip-clock.jpg)

    **[Flip clock](dgx/examples/flip_clock_demo/index.md)**

    Two cards that flip over when the time changes. An example of DGX.

-   ![The CO2 station with its round display](home/co2-station.jpg)

    **[CO2 station](articles/co2-station-en/index.md)**

    An ESP32-C3, an SCD41 sensor and a round display, reporting to Home
    Assistant over MQTT.

-   <video src="home/life-morph.mp4" autoplay loop muted playsinline></video>

    **[Morphing in the Game of Life](articles/life-morphing-en/index.md)**

    Cells that are born and die smoothly instead of switching on and off.

</div>

## Articles

- [DGX: an ESP32 graphics toolkit](articles/dgx-toolkit-en/index.md): a
  project log about the flash cache, stray pixels, tearing and JPEG, with the
  numbers measured on the boards.
- [Hard pen, soft pen](articles/soft-pen-en/index.md): how a smooth line is
  drawn on square pixels. [По-русски](articles/soft-pen-ru/index.md)
- [Bringing Text to Life on an ESP32](articles/living-water-en/index.md): how
  the handwritten font was made.
  [По-русски](articles/living-water-ru/index.md)

[All articles](articles/index.md)
