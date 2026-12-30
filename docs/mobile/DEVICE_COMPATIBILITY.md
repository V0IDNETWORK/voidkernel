# Future mobile compatibility

No phone image, mobile build or physical-device test has been performed.

| Target | Priority | Identity gate | Android | Linux Mobile |
|---|---|---|---|---|
| Xiaomi Redmi Note 9 | primary | verify exact non-Pro/non-9S regional variant | not built | unverified |
| Xiaomi POCO M3 | secondary | exclude M3 Pro 5G; verify region/board | not built | unverified |

Record separate model/SoC/codename, stock firmware, bootloader status, kernel and
device-tree provenance, anti-rollback rules, image hashes and recovery prerequisites.
All tests remain NOT TESTED for both: boot, display, touch, Wi-Fi, Bluetooth, audio,
camera, sensors, battery, charging, modem, calls, SMS, mobile data, GPS, biometrics,
NFC if physically present, USB OTG, thermal control, encryption, OTA and rollback.

Missing hardware is absent, not supported. QEMU/emulator success is not a phone
test. Keep IMEI, serials, accounts and personal partitions out of public reports.
