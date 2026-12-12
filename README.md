# DuckLake + dbt Playground

Kleines Spielprojekt: Daten im [DuckLake](https://ducklake.select)-Lakehouse mit dbt (`dbt-duckdb`) transformieren.

- **Katalog** (Metadaten): DuckDB-Datei `lake/metadata.ducklake`
- **Daten**: Parquet-Dateien in `lake/data/`
- **dbt**: Seeds (`raw`) → Staging → Marts, alles als Tabellen im DuckLake-Katalog `lake`

## Schnellstart

```bash
make setup     # venv (Python 3.11) + dbt-duckdb installieren
make build     # seeds + models + tests
make explore   # Snapshots, Time Travel, Parquet-Dateien ansehen
make reset     # Lake löschen und von vorn beginnen
```

## dbt-Commands

Alle Befehle im Projektordner ausführen, venv aktiv (`source .venv/bin/activate`) oder mit `.venv/bin/dbt`.
`--profiles-dir .` ist nötig, weil `profiles.yml` im Projekt liegt (die `make`-Targets setzen es automatisch).

```bash
dbt debug --profiles-dir .                       # Verbindung/DuckLake-Attach prüfen
dbt seed --profiles-dir .                        # CSVs aus seeds/ laden
dbt run --profiles-dir .                         # alle Modelle bauen
dbt test --profiles-dir .                        # Tests ausführen
dbt build --profiles-dir .                       # seed + run + test in DAG-Reihenfolge
dbt build --profiles-dir . --full-refresh        # Tabellen komplett neu aufbauen
dbt run --profiles-dir . -s fct_orders           # einzelnes Modell
dbt run --profiles-dir . -s +fct_orders          # Modell inkl. Vorgänger
dbt run --profiles-dir . -s fct_orders+          # Modell inkl. Nachfolger
dbt run --profiles-dir . -s staging              # Ordner/Schicht
dbt test --profiles-dir . -s fct_orders          # Tests eines Modells
dbt ls --profiles-dir .                          # Ressourcen auflisten
dbt compile --profiles-dir . -s fct_orders       # SQL kompilieren (target/compiled)
dbt show --profiles-dir . -s revenue_by_month    # Ergebnis-Vorschau im Terminal
dbt clean --profiles-dir .                       # target/ und logs/ löschen
dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .   # Doku + Lineage
```

## DuckDB-CLI: Lake öffnen und abfragen

Im Projektordner starten (Pfade sind relativ zu diesem Ordner):

```bash
duckdb
```

Dann in der DuckDB-Shell:

```sql
INSTALL ducklake;   -- nur beim ersten Mal
LOAD ducklake;
ATTACH 'ducklake:lake/metadata.ducklake' AS lake (DATA_PATH 'lake/data/');
USE lake;

SHOW ALL TABLES;
SELECT * FROM main.revenue_by_month;
SELECT * FROM lake.snapshots();
SELECT * FROM main.fct_orders AT (VERSION => 5);   -- Time Travel
```

Oder in einem Schritt, ohne interaktive Shell:

```bash
duckdb -c "INSTALL ducklake; LOAD ducklake; ATTACH 'ducklake:lake/metadata.ducklake' AS lake (DATA_PATH 'lake/data/'); SELECT * FROM lake.main.revenue_by_month;"
```

Nur lesend öffnen (verhindert versehentliche Änderungen): `ATTACH ... AS lake (DATA_PATH 'lake/data/', READ_ONLY);`

Hinweis: dbt und die DuckDB-Shell nicht gleichzeitig schreibend auf den Lake loslassen; zwischen `dbt build` und Abfragen die Shell ggf. neu starten.

## Zum Ausprobieren

- Jede dbt-Operation erzeugt einen DuckLake-Snapshot (`SELECT * FROM lake.snapshots()`).
- Time Travel: `SELECT * FROM lake.main.fct_orders AT (VERSION => 5)`.
- Seeds in `seeds/` ändern, `make build` erneut ausführen und Snapshots vergleichen.
- Katalog auf Postgres umstellen: `attach.path` in `profiles.yml` auf `ducklake:postgres:...` setzen.

Hinweis: Die Schemas der Seeds heißen `main_raw` (dbt hängt das Custom-Schema an `main` an).
`data_inlining_row_limit: 0` erzwingt Parquet-Dateien auch für winzige Tabellen.
