---
title: ESP32 components for displays, touch and sensors
description: "ESP-IDF components for the ESP32: the DGX display library, touch input, widgets, LVGL, a game engine, board support, NFC readers and sensors."
hide:
  - navigation
  - toc
---

<div class="start" markdown>
<div markdown>

# ESP32 components for displays, touch and sensors

C libraries for ESP-IDF. They are all in the ESP Component Registry, so you
can add one to your project with a single command:

```sh
idf.py add-dependency "jef-sure/dgx"
```

My name is [Anton Petrusevich](about/index.md). I write these libraries mostly
as a hobby, for the clocks and other devices I build.

[Start with DGX](dgx/index.md){ .md-button .md-button--primary }
[All components](components/index.md){ .md-button }

</div>
<div markdown>

<video src="home/clock.mp4" poster="home/clock.png" width="1280" height="960" autoplay loop muted playsinline aria-label="The clock writes the time, the weather and the name of a town stroke by stroke; then the minute and the weather change"></video>

[![12:05, rain and sun, 12°C and "Neustadt an der Weinstraße", all in a handwritten font](home/clock.png){ .still }](handwritten-clock/index.md)

The [handwritten clock](handwritten-clock/index.md) as it looks
on a CYD, an ESP32 board with a 2.8-inch 320×240 display. The video was
rendered with DGX by the clock's own code, running on a PC.

</div>
</div>

## Scripts in Tcl

<div class="topic" markdown>
<div markdown>

DGX includes an interpreter for a dialect of Tcl 8.6. Scripts are compiled to
bytecode when the firmware is built, so a misspelled command stops the build,
and the bytecode runs from flash.

In a benchmark of fourteen small programs on an ESP32, Tcl is 1.6 times as fast
as Lua 5.5.1 and uses about a third of the RAM. Lua uses less flash: 141 KB compared
with about 300 KB. On a chip with 4 MB of flash and some 300 KB of free RAM, a
kilobyte of flash usually matters less than a kilobyte of RAM.

Tcl gains the most where a single command evaluates an expression over a whole
array of numbers. Lua is faster at heapsort and at finding a way through a
maze.

The article [I Dug It Up, and Now It's on Fire](articles/tcl-esp32-en/index.md)
explains why I wrote the interpreter and how a flip clock in Tcl compares with
the same clock in C.

[Get started with Tcl](dgx/tcl-start-en.md){ .md-button .md-button--primary }
[How it was measured](dgx/benchmarks-en.md#tcl-beside-lua){ .md-button }

</div>
<div class="bars">
<p>Average run time of the fourteen programs on an ESP32, Tcl = 1</p>
<div class="bar own"><span>Tcl</span><span style="--n: 1"></span><span>1</span></div>
<div class="bar"><span>Lua 5.5.1</span><span style="--n: 1.56"></span><span>1.6</span></div>
<div class="bar"><span>MicroPython 1.29.0</span><span style="--n: 4.3"></span><span>4.3</span></div>
<p>Less is better. Geometric mean of the fourteen ratios.</p>
</div>
</div>

## Displays

<div class="parts" markdown>

-   **[DGX](dgx/index.md)**

    The display library: SPI, QSPI, I2C, parallel, RGB and MIPI-DSI panels,
    fonts, images, charts, handwriting. Program it in C or Tcl.

-   **[DGX-UI](dgx-ui/index.md)**

    Lightweight widgets laid out in rows and columns. Only what has changed
    is sent to the display.

-   **[DGX-DI](dgx-di/index.md)**

    Touch input: gestures, buttons, an on-screen game pad and keyboard.

-   **[DGX-LVGL](dgx-lvgl/index.md)**

    LVGL on any display and touch panel supported by DGX and DGX-DI.

-   **[DGX-GE](dgx-ge/index.md)**

    A small engine for 2D and 2.5D games.

-   **[DGX Tcl Extra](dgx-tcl-extra/index.md)**

    Peripherals and networking for Tcl scripts: I2C, UART, sound, Wi-Fi,
    HTTP, MQTT, BLE.

</div>

## Boards

<div class="parts" markdown>

-   **[boards](boards/index.md)**

    Write a program once and choose the board when you build it.

-   **[board-setup](board-setup/index.md)**

    Wi-Fi setup from a phone, network time and a settings page.

</div>

## Sensors, readers and character displays

<div class="parts" markdown>

-   **[PN5180](pn5180/index.md)**

    NFC reader for ISO14443A and ISO15693 cards. Finds all the cards in the
    field in one poll.

-   **[PN532](pn532/index.md)**

    NFC reader over SPI, I2C or UART.

-   **[SCD4x](scd4x/index.md)**

    CO2, temperature and humidity: SCD40, SCD41 and SCD43.

-   **[LD2410C](ld2410c/index.md)**

    Human presence radar.

-   **[HD44780](hd44780/index.md)**

    Character LCDs over I2C or GPIO.

</div>

## Built with them

<div class="grid cards" markdown>

-   ![Two dark flip cards show 14:11 on a 2.8-inch display, the date below](home/flip-clock.jpg)

    **[Flip clock](dgx/examples/flip_clock_demo/index.md)**

    Two cards that flip when the time changes. One of the DGX examples.

-   ![The CO2 station with its round display](home/co2-station.jpg)

    **[CO2 station](articles/co2-station-en/index.md)**

    An ESP32-C3, an SCD41 sensor and a round display, reporting to Home
    Assistant over MQTT.

-   <video src="home/life-morph.mp4" autoplay loop muted playsinline></video>

    **[Morphing in the Game of Life](articles/life-morphing-en/index.md)**

    Cells appear and fade away smoothly instead of switching on and off.

</div>

## Articles

- [DGX: an ESP32 graphics toolkit](articles/dgx-toolkit-en/index.md): a
  project log about the flash cache, stray pixels, tearing and JPEG decoding,
  with measurements from real boards.
- [Hard pen, soft pen](articles/soft-pen-en/index.md): how to
  draw a smooth line with square pixels. [По-русски](articles/soft-pen-ru/index.md)
- [Bringing Text to Life on an ESP32](articles/living-water-en/index.md): how
  the handwritten font was made.
  [По-русски](articles/living-water-ru/index.md)

[All articles](articles/index.md)
