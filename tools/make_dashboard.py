"""Generate the example dashboard (English, generic entity ids) and a localized copy.

Usage: python3 tools/make_dashboard.py en > examples/dashboard.yaml
       python3 tools/make_dashboard.py de > /path/to/local.yaml
"""
import sys

LANG = sys.argv[1] if len(sys.argv) > 1 else "en"

# "en": entity ids as Home Assistant creates them for a device named "JURA".
# "de": the author's own installation (device "Kaffeemaschine", ids from an older German setup).
IDS = {
    "en": dict(
        cleaning="sensor.jura_cleaning", filter="sensor.jura_filter", descale="sensor.jura_descaling",
        messages="sensor.jura_messages", total="sensor.jura_total_brews",
        ready="binary_sensor.jura_coffee_ready", energy="binary_sensor.jura_energy_saving",
        filter_active="binary_sensor.jura_filter_active", error="binary_sensor.jura_error",
        due="binary_sensor.jura_maintenance_due", last="sensor.jura_last_successful_poll",
        c_clean="sensor.jura_cleaning_count", c_filter="sensor.jura_filter_change_count",
        c_descale="sensor.jura_descaling_count", c_milk="sensor.jura_milk_system_cleaning_count",
        c_milkrinse="sensor.jura_milk_system_rinse_count", c_rinse="sensor.jura_coffee_rinse_count",
        b1="sensor.jura_brews_cappuccino", b2="sensor.jura_brews_espresso", b3="sensor.jura_brews_coffee",
    ),
    "de": dict(
        cleaning="sensor.kaffeemaschine_reinigen", filter="sensor.kaffeemaschine_filter",
        descale="sensor.kaffeemaschine_entkalken", messages="sensor.kaffeemaschine_meldungen",
        total="sensor.kaffeemaschine_bezuge_gesamt", ready="binary_sensor.kaffeemaschine_kaffeebereit",
        energy="binary_sensor.kaffeemaschine_energiesparen", filter_active="binary_sensor.kaffeemaschine_filter_aktiv",
        error="binary_sensor.kaffeemaschine_fehler", due="binary_sensor.kaffeemaschine_wartung_fallig",
        last="sensor.kaffeemaschine_letzte_erfolgreiche_abfrage",
        c_clean="sensor.kaffeemaschine_anzahl_reinigungen", c_filter="sensor.kaffeemaschine_anzahl_filterwechsel",
        c_descale="sensor.kaffeemaschine_anzahl_entkalkungen",
        c_milk="sensor.kaffeemaschine_anzahl_milchsystem_reinigungen",
        c_milkrinse="sensor.kaffeemaschine_anzahl_milchsystem_spulungen",
        c_rinse="sensor.kaffeemaschine_anzahl_kaffee_spulungen",
        b1="sensor.kaffeemaschine_bezuge_cappuccino", b2="sensor.kaffeemaschine_bezuge_espresso",
        b3="sensor.kaffeemaschine_bezuge_kaffee",
    ),
}[LANG]

T = {
    "en": dict(title="Coffee machine", maint="Maintenance", status="Status", counters="Maintenance counters",
               drinks="Drinks", history="History", top="Top drinks", drink="Drink", count="Brews", share="Share",
               perday="Brews per day (30 days)", perweek="Top drinks per week", pct="Maintenance % (30 days)",
               cleaning="Cleaning", filter="Filter", none="No product counters yet."),
    "de": dict(title="Kaffeemaschine", maint="Wartung", status="Status", counters="Wartungszähler",
               drinks="Getränke", history="Verlauf", top="Top-Getränke", drink="Getränk", count="Bezüge", share="Anteil",
               perday="Bezüge pro Tag (30 Tage)", perweek="Top-Getränke pro Woche", pct="Wartung % (30 Tage)",
               cleaning="Reinigen", filter="Filter", none="Noch keine Getränkezähler."),
}[LANG]
NAMES = {'en': {'descale': 'Descaling', 'messages': 'Messages', 'ready': 'Coffee ready', 'due': 'Maintenance due', 'error': 'Error', 'filter_active': 'Filter active', 'energy': 'Energy saving', 'last': 'Last successful poll', 'total': 'Total brews', 'c_clean': 'Cleanings', 'c_filter': 'Filter changes', 'c_descale': 'Descalings', 'c_milk': 'Milk system cleanings', 'c_milkrinse': 'Milk system rinses', 'c_rinse': 'Coffee rinses'}, 'de': {'descale': 'Entkalken', 'messages': 'Meldungen', 'ready': 'Kaffeebereit', 'due': 'Wartung fällig', 'error': 'Fehler', 'filter_active': 'Filter aktiv', 'energy': 'Energiesparen', 'last': 'Letzte erfolgreiche Abfrage', 'total': 'Bezüge gesamt', 'c_clean': 'Reinigungen', 'c_filter': 'Filterwechsel', 'c_descale': 'Entkalkungen', 'c_milk': 'Milchsystem-Reinigungen', 'c_milkrinse': 'Milchsystem-Spülungen', 'c_rinse': 'Kaffee-Spülungen'}}[LANG]
i, t, n = IDS, T, NAMES

# Product sensors carry the icon mdi:coffee-outline, which works in every UI language.
TOP = f"""{{%- set ns = namespace(rows=[]) %}}
{{%- for e in integration_entities('jura_wifi') | select('match', 'sensor\\\\.') %}}
{{%- if state_attr(e, 'icon') == 'mdi:coffee-outline' and states(e) | is_number and states(e) | int > 0 %}}
{{%- set ns.rows = ns.rows + [{{'n': state_attr(e, 'friendly_name') | regex_replace('^.*?(Bezüge|Brews) ', ''), 'v': states(e) | int}}] %}}
{{%- endif %}}
{{%- endfor %}}
{{%- set rows = ns.rows | sort(attribute='v', reverse=true) %}}
{{%- if rows %}}
{{%- set total = rows | sum(attribute='v') %}}
{{%- set top = rows[0].v %}}
| {t['drink']} | | {t['count']} |
|:--|:--|--:|
{{%- for r in rows[:8] %}}
| {{{{ r.n }}}} | {{{{ '▇' * ([1, (r.v * 12 / top) | round(0, 'ceil') | int] | max) }}}} | {{{{ r.v }}}} ({{{{ (100 * r.v / total) | round(0) | int }}}} %) |
{{%- endfor %}}
{{%- else %}}
{t['none']}
{{%- endif %}}"""


def ind(text, n):
    pad = " " * n
    return "\n".join(pad + line if line else line for line in text.splitlines())


print(f"""# Example dashboard for the jura_wifi integration (only built-in cards).
# Entity ids assume a device named "{'JURA' if LANG == 'en' else 'Kaffeemaschine'}"; adjust them to yours.
# Add it via Settings > Dashboards > Add dashboard > New dashboard from scratch,
# then open the raw configuration editor and paste this file.
title: {t['title']}
views:
  - title: {t['title']}
    path: {'coffee' if LANG == 'en' else 'kaffee'}
    icon: mdi:coffee-maker
    type: sections
    max_columns: 3
    sections:
      - type: grid
        cards:
          - type: heading
            heading: {t['maint']}
            icon: mdi:wrench-clock
          - type: gauge
            entity: {i['cleaning']}
            name: {t['cleaning']}
            min: 0
            max: 100
          - type: gauge
            entity: {i['filter']}
            name: {t['filter']}
            min: 0
            max: 100
          - type: tile
            entity: {i['descale']}
            name: {n['descale']}
            grid_options:
              columns: 12
          - type: heading
            heading: {t['status']}
            heading_style: subtitle
          - type: tile
            entity: {i['messages']}
            name: {n['messages']}
          - type: tile
            entity: {i['ready']}
            name: {n['ready']}
          - type: tile
            entity: {i['due']}
            name: {n['due']}
          - type: tile
            entity: {i['error']}
            name: {n['error']}
          - type: tile
            entity: {i['filter_active']}
            name: {n['filter_active']}
          - type: tile
            entity: {i['energy']}
            name: {n['energy']}
          - type: tile
            entity: {i['last']}
            name: {n['last']}
            grid_options:
              columns: 12
      - type: grid
        cards:
          - type: heading
            heading: {t['drinks']}
            icon: mdi:coffee
          - type: tile
            entity: {i['total']}
            name: {n['total']}
            grid_options:
              columns: 12
          - type: markdown
            title: {t['top']}
            content: |-
{ind(TOP, 14)}
          - type: heading
            heading: {t['counters']}
            heading_style: subtitle
          - type: entities
            entities:
              - entity: {i['c_clean']}
                name: {n['c_clean']}
              - entity: {i['c_filter']}
                name: {n['c_filter']}
              - entity: {i['c_descale']}
                name: {n['c_descale']}
              - entity: {i['c_milk']}
                name: {n['c_milk']}
              - entity: {i['c_milkrinse']}
                name: {n['c_milkrinse']}
              - entity: {i['c_rinse']}
                name: {n['c_rinse']}
      - type: grid
        cards:
          - type: heading
            heading: {t['history']}
            icon: mdi:chart-bar
          - type: statistics-graph
            title: {t['perday']}
            entities:
              - {i['total']}
            stat_types:
              - change
            chart_type: bar
            period: day
            days_to_show: 30
            hide_legend: true
          - type: statistics-graph
            title: {t['perweek']}
            entities:
              - entity: {i['b1']}
                name: {'Cappuccino' if LANG == 'en' else 'Cappuccino'}
              - entity: {i['b2']}
                name: {'Espresso' if LANG == 'en' else 'Espresso'}
              - entity: {i['b3']}
                name: {'Coffee' if LANG == 'en' else 'Kaffee'}
            stat_types:
              - change
            chart_type: bar
            period: week
            days_to_show: 84
          - type: history-graph
            title: {t['pct']}
            hours_to_show: 720
            entities:
              - entity: {i['cleaning']}
                name: {t['cleaning']}
              - entity: {i['filter']}
                name: {t['filter']}""")
