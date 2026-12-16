"""Komplexes Lineage-Beispiel ohne Fallback: 5 Quelltabellen werden gejoint, ein Key aus mehreren Spalten
konkateniert und anschließend aggregiert. Das Ergebnis des OpenMetadata-SQL-Parsers wird mit der
erwarteten Spalten-Lineage verglichen (nur Anzeige, es wird nichts manuell ergänzt).

Schema mysql_test.shop_db.pipeline: customers, regions, orders, order_items, products -> sales_by_key
"""
import sys

from metadata.generated.schema.entity.services.connections.metadata.openMetadataConnection import (
    AuthProvider, OpenMetadataConnection)
from metadata.generated.schema.entity.services.databaseService import DatabaseService
from metadata.generated.schema.security.client.openMetadataJWTClientConfig import OpenMetadataJWTClientConfig
from metadata.ingestion.ometa.ometa_api import OpenMetadata

from om_helpers import DATABASE, HOST, SERVICE, get_table, login, request

SCHEMA = "pipeline"
FQN = f"{SERVICE}.{DATABASE}.{SCHEMA}"
TARGET = f"{FQN}.sales_by_key"


def c(name, dtype="INT", **kw):
    return {"name": name, "dataType": dtype, "dataTypeDisplay": dtype.lower(), **kw}


def v(name, n=100):
    return c(name, "VARCHAR", dataLength=n)


TABLES = {
    "regions": [c("id"), v("region_code", 5), v("region_name")],
    "customers": [c("id"), v("name"), c("region_id")],
    "products": [c("id"), v("category", 50), c("price", "DECIMAL", precision=10, scale=2)],
    "orders": [c("id"), c("customer_id"), c("ordered_at", "DATETIME")],
    "order_items": [c("id"), c("order_id"), c("product_id"), c("quantity")],
    "sales_by_key": [v("sales_key", 200), c("order_count"), c("total_quantity"), c("total_revenue", "DECIMAL", precision=14, scale=2)],
}

# Stufe 1 (CTE): 5 Tabellen joinen + Key aus 3 Spalten bauen. Stufe 2: aggregieren.
SQL = """INSERT INTO sales_by_key (sales_key, order_count, total_quantity, total_revenue)
WITH staged AS (
    SELECT CONCAT(r.region_code, '-', c.id, '-', p.category) AS sales_key,
           o.id AS order_id,
           oi.quantity AS quantity,
           oi.quantity * p.price AS revenue
    FROM orders o
    JOIN customers c    ON c.id = o.customer_id
    JOIN regions r      ON r.id = c.region_id
    JOIN order_items oi ON oi.order_id = o.id
    JOIN products p     ON p.id = oi.product_id
)
SELECT sales_key, COUNT(DISTINCT order_id), SUM(quantity), SUM(revenue)
FROM staged
GROUP BY sales_key"""

# Gleiche Logik ohne CTE (alles in einem SELECT) - zum Vergleich: `python 04_complex_lineage_sql.py flat`
KEY = "CONCAT(r.region_code, '-', c.id, '-', p.category)"
SQL_FLAT = f"""INSERT INTO sales_by_key (sales_key, order_count, total_quantity, total_revenue)
SELECT {KEY}, COUNT(DISTINCT o.id), SUM(oi.quantity), SUM(oi.quantity * p.price)
FROM orders o
JOIN customers c    ON c.id = o.customer_id
JOIN regions r      ON r.id = c.region_id
JOIN order_items oi ON oi.order_id = o.id
JOIN products p     ON p.id = oi.product_id
GROUP BY {KEY}"""

# erwartete Spalten-Lineage: Zielspalte -> Quellspalten
EXPECTED = {
    "sales_key": ["regions.region_code", "customers.id", "products.category"],
    "order_count": ["orders.id"],
    "total_quantity": ["order_items.quantity"],
    "total_revenue": ["order_items.quantity", "products.price"],
}


def setup(token):
    request("PUT", "/databaseSchemas", {"name": SCHEMA, "database": f"{SERVICE}.{DATABASE}"}, token)
    for name, cols in TABLES.items():
        request("PUT", "/tables", {"name": name, "tableType": "Regular", "databaseSchema": FQN, "columns": cols}, token)


def main():
    flat = "flat" in sys.argv[1:]
    sql = SQL_FLAT if flat else SQL
    print("Variante:", "flach (ohne CTE)" if flat else "mit CTE")
    token = login()
    setup(token)
    # alte Kanten entfernen, damit nur das Ergebnis dieses Laufs bewertet wird
    tid = get_table(TARGET, token)["id"]
    for e in request("GET", f"/lineage/table/{tid}?upstreamDepth=1", token=token)["upstreamEdges"]:
        request("DELETE", f"/lineage/table/{e['fromEntity']}/table/{tid}", token=token)
    om = OpenMetadata(OpenMetadataConnection(
        hostPort=f"{HOST}/api", authProvider=AuthProvider.openmetadata,
        securityConfig=OpenMetadataJWTClientConfig(jwtToken=token)))
    om.add_lineage_by_query(om.get_by_name(entity=DatabaseService, fqn=SERVICE), sql,
                            database_name=DATABASE, schema_name=SCHEMA)

    target = get_table(TARGET, token)
    edges = request("GET", f"/lineage/table/{target['id']}?upstreamDepth=1", token=token)["upstreamEdges"]
    names = {n["id"]: n["name"] for n in request("GET", f"/lineage/table/{target['id']}?upstreamDepth=1",
                                               token=token)["nodes"]}
    print(f"\nTabellen-Kanten gefunden: {sorted(names[e['fromEntity']] for e in edges)} (erwartet: 5 Quellen)")
    found = {}
    for e in edges:
        for cl in (e.get("lineageDetails") or {}).get("columnsLineage", []):
            tcol = cl["toColumn"].split(".")[-1]
            for f in cl["fromColumns"]:
                found.setdefault(tcol, set()).add(".".join(f.split(".")[-2:]))
    print("\nSpalten-Lineage (Parser vs. erwartet):")
    for tcol, exp in EXPECTED.items():
        got = found.get(tcol, set())
        status = "OK " if got == set(exp) else "ABW"
        print(f"  [{status}] {tcol}\n        erwartet: {sorted(exp)}\n        Parser:   {sorted(got)}")


if __name__ == "__main__":
    main()
