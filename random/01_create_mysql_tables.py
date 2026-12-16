"""Legt in OpenMetadata einen MySQL-Service mit 3 Testtabellen an (nur Metadaten, keine echte MySQL nötig).

Service mysql_test -> Datenbank shop_db -> Schema shop -> customers, orders, customer_order_summary
"""
from om_helpers import DATABASE, SCHEMA_FQN, SERVICE, login, request


def col(name, dtype, **kw):
    c = {"name": name, "dataType": dtype, "dataTypeDisplay": kw.pop("display", dtype.lower()), **kw}
    return c


TABLES = {
    "customers": ("Kundenstamm", [
        col("id", "INT", constraint="PRIMARY_KEY"),
        col("name", "VARCHAR", dataLength=100, display="varchar(100)"),
        col("email", "VARCHAR", dataLength=255, display="varchar(255)"),
        col("country", "VARCHAR", dataLength=2, display="varchar(2)"),
    ]),
    "orders": ("Bestellungen je Kunde", [
        col("id", "INT", constraint="PRIMARY_KEY"),
        col("customer_id", "INT"),
        col("amount", "DECIMAL", precision=10, scale=2, display="decimal(10,2)"),
        col("ordered_at", "DATETIME"),
    ]),
    "customer_order_summary": ("Aggregation: Bestellungen und Umsatz je Kunde", [
        col("customer_id", "INT", constraint="PRIMARY_KEY"),
        col("customer_name", "VARCHAR", dataLength=100, display="varchar(100)"),
        col("order_count", "INT"),
        col("total_amount", "DECIMAL", precision=12, scale=2, display="decimal(12,2)"),
    ]),
}


def main():
    token = login()
    request("PUT", "/services/databaseServices", {
        "name": SERVICE,
        "serviceType": "Mysql",
        "description": "MySQL-Testservice (per Skript angelegt)",
        "connection": {"config": {
            "type": "Mysql", "username": "test", "authType": {"password": "test"}, "hostPort": "localhost:3306",
        }},
    }, token)
    request("PUT", "/databases", {"name": DATABASE, "service": SERVICE}, token)
    request("PUT", "/databaseSchemas", {"name": SCHEMA_FQN.split(".")[-1], "database": f"{SERVICE}.{DATABASE}"}, token)
    for name, (desc, cols) in TABLES.items():
        request("PUT", "/tables", {
            "name": name, "description": desc, "tableType": "Regular",
            "databaseSchema": SCHEMA_FQN, "columns": cols,
        }, token)
        print(f"Tabelle angelegt: {SCHEMA_FQN}.{name}")


if __name__ == "__main__":
    main()
