# JURA WiFi (read-only) for Home Assistant

[![hacs](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![Validate](https://github.com/bledrunner/ha-jura-wifi/actions/workflows/validate.yaml/badge.svg)](https://github.com/bledrunner/ha-jura-wifi/actions/workflows/validate.yaml)

Custom integration that reads maintenance status, counters and brew statistics from a JURA coffee machine with the **JURA Smart Connect WiFi dongle**, locally over TCP port 51515. No cloud, no account.

It is **read-only on purpose**: it never brews, never starts a maintenance program and never changes a setting.

The protocol work is done by [makefu/jura-connect](https://github.com/makefu/jura-connect) (MIT). This integration wraps that library for Home Assistant.

![Example dashboard](docs/screenshots/dashboard.png)

*Example dashboard from a German installation (see [`examples/dashboard.yaml`](examples/dashboard.yaml)).*

## What you get

| Entity | Description |
|---|---|
| `sensor.<name>_cleaning`, `_filter`, `_descaling` | Maintenance level in %, the same number the J.O.E. app shows. If the machine does not show a value (e.g. descaling while a water filter is active), the sensor is `unknown` and the attribute `raw_value` is 255. |
| `sensor.<name>_messages` | `ok`, `maintenance_due` or `error`, with the raw flags as attributes |
| `sensor.<name>_total_brews` | Total number of products (`total_increasing`, works with statistics) |
| `sensor.<name>_brews_<product>` | One counter per product the machine reports (diagnostic) |
| `sensor.<name>_*_count` | Maintenance counters: cleanings, filter changes, descalings, milk system cleanings and rinses, coffee rinses (diagnostic) |
| `binary_sensor.<name>_coffee_ready`, `_energy_saving`, `_filter_active`, `_error`, `_maintenance_due` | Status flags from the machine's status frame |
| `sensor.<name>_last_successful_poll` | Time of the last successful read, attribute `last_error` (diagnostic) |

Entity names are translated (English and German).

### How it polls

- One short session every 20 minutes (about 0.4 s), then the connection is closed the same way the app does.
- If the machine is busy (app open, session rejected, reset), the poll is skipped silently and retried at the next interval. Last values stay for up to 6 hours. Status flags and messages become unavailable at the first poll that is more than 45 minutes after the last successful read (so after about an hour), so you never see a stale "coffee ready".
- The first poll runs 120 s after Home Assistant starts.

## Tested with

| Machine | Main board | WiFi dongle firmware |
|---|---|---|
| JURA Z10 | EF545 (`EF545M V02.01`) | `TT237W V06.11` |

Other machines with the same dongle should work if jura-connect supports them. Run `jura-connect machine-types` to see the known EF codes. Reports for other models are welcome as issues.

## Installation

### HACS (custom repository)

1. HACS → three dots → **Custom repositories**
2. Repository `https://github.com/bledrunner/ha-jura-wifi`, type **Integration**
3. Install **JURA WiFi (read-only)** and restart Home Assistant

### Manual

Copy `custom_components/jura_wifi` into `<config>/custom_components/` and restart Home Assistant. The library `jura-connect` is installed automatically from PyPI.

## Setup and pairing

Give the machine a fixed IP address in your router first. Then **close the J.O.E. app** on all phones and tablets and add the integration under *Settings → Devices & services → Add integration → JURA WiFi*.

- **Name**, **IP address**, **machine type** (EF code, e.g. `EF545` for a Z10).
- **New pairing:** leave connection ID and auth hash empty and press Submit. In the next step press Submit again. If the machine shows a *Connect* prompt, confirm it with OK within 60 seconds. On the tested Z10 no prompt appeared and the pairing was accepted anyway.
- **Existing pairing:** if you already paired with the `jura-connect` command line tool, you can reuse its connection ID and auth hash (`jura-connect creds --json`, the plain output shortens the hash). Do not use the CLI and Home Assistant at the same time afterwards, they share one session.

If the machine later forgets the pairing, Home Assistant asks you to re-authenticate. The same connection ID is reused.

Machines that require a setup PIN for pairing are not supported yet.

## Known limitations

- **One session at a time.** The WiFi dongle accepts only one client. While the J.O.E. app is connected, polls fail (and are skipped). Directly after another session the machine rejects new connections for a few minutes.
- **The J.O.E. app may no longer find the machine.** After setting up this integration on the tested Z10, the J.O.E. app on an iPhone did not find the machine anymore. The integration and the app compete for the same dongle, and the regular polls can get in the way. If you depend on the app, this integration may not be for you. Removing the integration (and, if needed, power cycling the machine) should give the dongle back to the app.
- **Read-only.** Brewing, maintenance programs and settings are deliberately not exposed. jura-connect can do more, but some of those commands are only verified against a simulator and could harm the machine.
- **Meaning of the percentages.** The values are passed through exactly as the machine reports them. They match the J.O.E. app, but the integration does not interpret them.
- No discovery yet, the IP address has to be entered by hand. If it changes, remove and add the integration again.
- Machines that need a setup PIN are not supported yet.
- Product names are translated for the products of the tested Z10. Other products show an English fallback name.

## Firmware updates

This integration does **not** update any firmware and never will.

- **WiFi dongle (TT237W):** the J.O.E. app downloads the image from JURA (`digitalassets.jura.com`) and flashes it over the same TCP connection. jura-connect contains this OTA sequence, but it is derived from the app and has never been run against real hardware. An interrupted or wrong image leaves the dongle in bootloader mode with no remote recovery. Use the J.O.E. app.
- **Machine (main board, e.g. EF545M):** no update path over WiFi is known in jura-connect. Ask JURA service or your dealer.

To update with the app: in Home Assistant disable the integration entry (*Settings → Devices & services → JURA WiFi → three dots → Disable*), wait a few minutes, connect with the J.O.E. app and run the update. Close the app afterwards and enable the integration again. If the update replaced the dongle firmware, the pairing may be lost and Home Assistant will ask you to pair again.

## Example dashboard

[`examples/dashboard.yaml`](examples/dashboard.yaml) uses only built-in cards:

- gauges for cleaning and filter, tiles for status and messages
- a *top drinks* table with bars, share and counts (Markdown card, finds the product sensors by itself)
- maintenance counters
- brews per day and top drinks per week from long-term statistics, maintenance % over 30 days

Create a new dashboard, open the raw configuration editor and paste the file. Adjust the entity ids if your device is not named `JURA`. The history charts fill up over the following days.

## Diagnostics

*Settings → Devices & services → JURA WiFi → Download diagnostics* gives the last snapshot. Auth hash, connection ID and IP address are redacted.

## Credits

- [makefu/jura-connect](https://github.com/makefu/jura-connect) (MIT) for reverse engineering the WiFi protocol and the Python library this integration is built on.
- JURA and J.O.E. are trademarks of JURA Elektroapparate AG. This project is not affiliated with or endorsed by JURA.

## License

MIT, see [LICENSE](LICENSE).

---

## Kurzfassung auf Deutsch

Diese Integration liest Wartungsstand (Reinigen, Filter, Entkalken in %), Wartungszähler, Meldungen und die Getränkezähler einer JURA-Kaffeemaschine mit WLAN-Dongle (Smart Connect) lokal über TCP-Port 51515 aus. Sie ist **nur lesend**: kein Bezug, keine Pflegeprogramme, keine Einstellungen. Getestet an einer JURA Z10 (EF545) mit WLAN-Firmware TT237W V06.11. Die Protokollarbeit stammt aus [makefu/jura-connect](https://github.com/makefu/jura-connect).

- **Installation:** in HACS als benutzerdefiniertes Repository (Typ Integration) hinzufügen, installieren, Home Assistant neu starten.
- **Einrichtung:** Maschine im Router mit fester IP versehen, J.O.E.-App schließen, Integration hinzufügen. Für eine neue Kopplung die Felder Verbindungs-ID und Auth-Hash leer lassen. Erscheint am Display „Verbinden“, mit OK bestätigen. Bei der getesteten Z10 kam keine Abfrage und die Kopplung ging trotzdem durch.
- **Abfrage:** alle 20 Minuten eine kurze Sitzung. Ist die Maschine belegt, wird still bis zum nächsten Intervall gewartet.
- **Bekannte Einschränkungen:** Der Dongle erlaubt nur eine Sitzung gleichzeitig. Nach dem Einrichten hat die J.O.E.-App am iPhone die Maschine nicht mehr gefunden, App und Integration konkurrieren um denselben Zugang. Wer die App braucht, sollte das vorher wissen.
- **Firmware-Updates:** macht die Integration nicht. Dongle-Firmware lädt die J.O.E.-App von JURA und spielt sie ein, ein Fehler kann den Dongle unbrauchbar machen. Für ein Update die Integration in Home Assistant deaktivieren, ein paar Minuten warten, mit der App verbinden und updaten, App schließen, Integration wieder aktivieren. Die Firmware der Maschine selbst lässt sich nach heutigem Wissen nicht über WLAN aktualisieren (JURA-Service oder Händler).
- **Beispiel-Dashboard:** [`examples/dashboard.yaml`](examples/dashboard.yaml), nur eingebaute Karten.
