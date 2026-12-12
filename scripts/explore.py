"""Zeigt DuckLake-Features nach einem `dbt build`: Snapshots, Time Travel, Parquet-Dateien."""
import duckdb

con = duckdb.connect()
con.execute("INSTALL ducklake; LOAD ducklake;")
con.execute("ATTACH 'ducklake:lake/metadata.ducklake' AS lake (DATA_PATH 'lake/data/', DATA_INLINING_ROW_LIMIT 0)")

def show(title, sql):
    print(f"\n=== {title} ===")
    con.sql(sql).show(max_width=200)

show("Snapshots (jeder dbt-Lauf erzeugt mehrere)", "SELECT snapshot_id, snapshot_time, changes FROM lake.snapshots() ORDER BY snapshot_id DESC LIMIT 5")
show("Tabellen im Lake", "SELECT table_schema, table_name FROM information_schema.tables WHERE table_catalog='lake' ORDER BY 1,2")
show("Aktueller Stand: revenue_by_month", "SELECT * FROM lake.main.revenue_by_month")
before = con.execute("SELECT max(snapshot_id) FROM lake.snapshots()").fetchone()[0]
con.execute("INSERT INTO lake.main_raw.orders VALUES (9999, 1, 10, 100, DATE '2025-04-01')")
show("Time Travel: Bestellungen vorher (Snapshot %d) vs. jetzt" % before,
     f"""SELECT (SELECT count(*) FROM lake.main_raw.orders AT (VERSION => {before})) AS vorher,
               (SELECT count(*) FROM lake.main_raw.orders) AS jetzt""")
print("\n(Die Test-Bestellung 9999 verschwindet beim nächsten `make build`, da Seeds neu geladen werden.)")
show("Parquet-Dateien", "SELECT data_file, data_file_size_bytes FROM ducklake_list_files('lake', 'fct_orders', schema => 'main')")
