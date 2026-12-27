# ESP32 Components

These are components for ESP-IDF. Each section contains the documentation for
the latest release of a component; the source code is on GitHub.

| Component | What it does |
| --- | --- |
| [DGX](../dgx/index.md) | Displays and graphics: SPI, QSPI, I2C, parallel, RGB and MIPI-DSI panels, virtual screens, drawing, charts and gauges, anti-aliased fonts, images, handwritten text, morphing, and Tcl scripts compiled with the firmware |
| [DGX-DI](../dgx-di/index.md) | Touch input for DGX displays: touches in screen coordinates, calibration, gestures, buttons, an on-screen game pad and keyboard |
| [DGX-LVGL](../dgx-lvgl/index.md) | LVGL on DGX displays, with DGX-DI touch panels as input devices |
| [DGX-UI](../dgx-ui/index.md) | Lightweight widgets for DGX displays: row and column layout, values sent as messages from other tasks, partial redraw, no frame buffer |
| [DGX-GE](../dgx-ge/index.md) | A small engine for 2D and 2.5D games on top of DGX |
| [DGX Tcl Extra](../dgx-tcl-extra/index.md) | Peripherals and networking for DGX Tcl scripts: ADC, PWM, I2C, SPI, UART, Modbus, addressable LEDs, sound, Wi-Fi, HTTP, MQTT, sockets, SNTP time and BLE |
| [boards](../boards/index.md) | Support for many boards from one program: each board is described once, as data, and the program asks for a display or a sensor by kind, not by board name |
| [board-setup](../board-setup/index.md) | Wi-Fi setup from a phone, over BLE or through the device's own access point, network time and a settings page |
| [PN5180](../pn5180/index.md) | Driver for the NXP PN5180 NFC reader: finds all the cards in the field in one poll; ISO14443A and ISO15693, MIFARE, ISO14443-4 APDUs, reading and writing NDEF |
| [PN532](../pn532/index.md) | Driver for the NXP PN532 NFC reader over SPI, I2C or UART: card UIDs, two cards in one poll, reading and writing NDEF, APDUs |
| [HD44780](../hd44780/index.md) | Driver for character LCDs with an HD44780 controller, through a PCF8574 I2C backpack or directly over GPIO in 4-bit or 8-bit mode |
| [SCD4x](../scd4x/index.md) | Driver for the Sensirion SCD40, SCD41 and SCD43 CO2, temperature and humidity sensors over I2C |
| [LD2410C](../ld2410c/index.md) | Driver for the HLK-LD2410C human presence radar over UART: the full command set, targets and readings for each distance gate |

## Reported to Espressif

These are ESP-IDF bugs that I ran into while working on the components and on
my projects, each with a workaround. See the linked issue to find out whether
it has been fixed since.

| Problem | Seen on | Workaround |
| --- | --- | --- |
| Deep sleep with an EXT1 wakeup source ends immediately if the wakeup level differs from the one used for the previous sleep: [issue 19795](https://github.com/espressif/esp-idf/issues/19795) | ESP32-S31, ESP-IDF 6.1 | Set the level first: `rtc_hal_ext1_set_wakeup_pins(0, high ? UINT32_MAX : 0)` just before `esp_deep_sleep_start()` |
| A 2D DMA transfer that swaps the bytes of RGB565 pixels never finishes: [issue 19226](https://github.com/espressif/esp-idf/issues/19226) | ESP32-P4, ESP-IDF 6.1; broken since 6.0.3 | Set `out_color_input_sel_chn` of the TX channel to 2 before starting the transfer, as shown in the issue. DGX already does this in its MIPI-DSI bus |
| `esp_http_client_perform()` with `is_async` keeps returning `ESP_ERR_HTTP_EAGAIN` after a network failure and never recovers: [issue 7045](https://github.com/espressif/esp-idf/issues/7045) | ESP32, ESP-IDF 4.2; reproduced by others up to 5.1.6 | Add a timeout to the loop that calls it, as [this clock](https://github.com/jef-sure/dgx_clock/blob/main/main/http_client_request.c) does |
