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
