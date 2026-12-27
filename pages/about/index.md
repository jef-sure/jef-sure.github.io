# About

My name is Anton Petrusevich. I've been programming since 1987, when I was in
seventh grade, and professionally since 1996. Mostly as a hobby, and sometimes
at work, I write software for ESP32 devices with displays, in C with ESP-IDF.

It started in May 2021 with a project to learn the ESP32 and ESP-IDF: an
analog clock with the weather on a small ST7735 display. DGX began as the
graphics library of that clock. Several other components here are now built on
it: touch input, lightweight widgets, LVGL support, a game engine, and
peripherals for Tcl scripts. Later that year I made a clock with digits drawn
as Bézier curves, and the handwritten clock grew out of it.

Two more components deal with the hardware as a whole: boards describes
development boards as data, and board-setup lets you set up a device's Wi-Fi
from a phone. The rest are drivers for parts I used in my projects: the SCD4x CO2 sensor, the PN532 and PN5180
NFC readers, the LD2410C presence radar, the HD44780 character display, and
mjson for JSON. They are all in the ESP Component Registry.

Outside of microcontrollers, I wrote FIT Visualizer, a VS Code extension for
viewing workouts from my bike computer.

| Where | What you will find |
| --- | --- |
| [GitHub](https://github.com/jef-sure) | The source code. Please post questions and bug reports as issues in the relevant repository. |
| [ESP Component Registry](https://components.espressif.com/components?q=namespace:jef-sure) | The components, ready for `idf.py add-dependency` |
