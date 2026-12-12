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

## Zum Ausprobieren

- Jede dbt-Operation erzeugt einen DuckLake-Snapshot (`SELECT * FROM lake.snapshots()`).
- Time Travel: `SELECT * FROM lake.main.fct_orders AT (VERSION => 5)`.
- Seeds in `seeds/` ändern, `make build` erneut ausführen und Snapshots vergleichen.
- Katalog auf Postgres umstellen: `attach.path` in `profiles.yml` auf `ducklake:postgres:...` setzen.

Hinweis: Die Schemas der Seeds heißen `main_raw` (dbt hängt das Custom-Schema an `main` an).
`data_inlining_row_limit: 0` erzwingt Parquet-Dateien auch für winzige Tabellen.
