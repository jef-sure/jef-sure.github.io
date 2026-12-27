# ESP32 Components

Components for ESP-IDF programs. Each section is the documentation of a
component as of its latest release; the source is in its repository on GitHub.

| Component | What it does |
| --- | --- |
| [DGX](../dgx/index.md) | Displays and graphics: SPI, QSPI, I2C, parallel, RGB and MIPI-DSI panels, virtual screens, drawing, charts and gauges, fonts with soft edges, pictures, handwritten text, morphing, and scripts in Tcl compiled when the firmware is built |
| [DGX-DI](../dgx-di/index.md) | Touch input for DGX displays: fingers in the pixels of the screen, calibration, gestures, buttons, a game pad and a keyboard on the display |
| [DGX-LVGL](../dgx-lvgl/index.md) | LVGL on DGX displays, with DGX-DI touch panels as LVGL input devices |
| [DGX-UI](../dgx-ui/index.md) | Light widgets on DGX displays: rows and columns, values that come as messages from other tasks, the display written only where something changed, no memory for pixels |
| [DGX-GE](../dgx-ge/index.md) | A small engine for 2D and 2.5D games on top of DGX |
| [DGX Tcl Extra](../dgx-tcl-extra/index.md) | Peripherals and the network for the Tcl scripts of DGX: ADC, PWM, I2C, SPI, UART, Modbus, addressable LEDs, sound, Wi-Fi, HTTP, MQTT, sockets, the time from SNTP and BLE |
| [boards](../boards/index.md) | Boards described once as data: the program asks for a display or a sensor by kind, not by the board's name |
| [board-setup](../board-setup/index.md) | Wi-Fi from a phone, over BLE or on an access point of the device, the time from the network and a page of settings |
| [PN5180](../pn5180/index.md) | The NXP PN5180 NFC reader: all the cards in the field in one poll, ISO14443A and ISO15693, MIFARE, ISO14443-4 APDUs, NDEF reading and writing |
| [PN532](../pn532/index.md) | The NXP PN532 NFC reader over SPI, I2C or UART: card UIDs, two cards in one poll, NDEF reading and writing, APDUs |
| [HD44780](../hd44780/index.md) | Character LCDs with an HD44780 controller, through a PCF8574 I2C backpack or on GPIO in 4-bit or 8-bit mode |
| [SCD4x](../scd4x/index.md) | Sensirion SCD40, SCD41 and SCD43 CO2, temperature and humidity sensors over I2C |
| [LD2410C](../ld2410c/index.md) | The HLK-LD2410C human presence radar over UART: every command of its protocol, targets and the readings of each distance gate |

## Reported to Espressif

Bugs in ESP-IDF that I ran into while working on the components and on my
projects, with a workaround for each. The linked issue shows whether it has
been fixed since.

| What goes wrong | Seen on | Workaround |
| --- | --- | --- |
| Deep sleep with an EXT1 source ends at once when the wakeup level differs from that of the previous sleep: [issue 19795](https://github.com/espressif/esp-idf/issues/19795) | ESP32-S31, ESP-IDF 6.1 | Write the level first: `rtc_hal_ext1_set_wakeup_pins(0, high ? UINT32_MAX : 0)` right before `esp_deep_sleep_start()` |
| A 2D DMA transfer that swaps the bytes of RGB565 pixels never completes: [issue 19226](https://github.com/espressif/esp-idf/issues/19226) | ESP32-P4, ESP-IDF 6.1; broken since 6.0.3 | Set `out_color_input_sel_chn` of the TX channel to 2 before the start, as the program in the issue shows. DGX does this itself in its MIPI-DSI bus |
| `esp_http_client_perform()` with `is_async` keeps returning `ESP_ERR_HTTP_EAGAIN` forever after a network failure: [issue 7045](https://github.com/espressif/esp-idf/issues/7045) | ESP32, ESP-IDF 4.2; reproduced by others up to 5.1.6 | Put a timeout on the loop that calls it, as [this clock](https://github.com/jef-sure/dgx_clock/blob/main/main/http_client_request.c) does |
