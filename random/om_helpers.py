"""Gemeinsame Konstanten/Helfer für die Random-Skripte (nutzt openmetadata/om_common.py für Login + REST)."""
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "openmetadata"))
from om_common import HOST, login, request  # noqa: E402,F401

SERVICE = "mysql_test"
DATABASE = "shop_db"
SCHEMA = "shop"
SCHEMA_FQN = f"{SERVICE}.{DATABASE}.{SCHEMA}"

CUSTOMERS = f"{SCHEMA_FQN}.customers"
ORDERS = f"{SCHEMA_FQN}.orders"
SUMMARY = f"{SCHEMA_FQN}.customer_order_summary"

# Das SQL, das customer_order_summary befüllt (wird in Skript 03 an die Lineage gehängt)
SUMMARY_SQL = """INSERT INTO customer_order_summary (customer_id, customer_name, order_count, total_amount)
SELECT c.id, c.name, COUNT(o.id), COALESCE(SUM(o.amount), 0)
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id
GROUP BY c.id, c.name"""


def get_table(fqn, token):
    return request("GET", f"/tables/name/{urllib.parse.quote(fqn, safe='')}", token=token)


def add_edge(src_fqn, dst_fqn, token, column_map, description, sql=None):
    """Legt eine Lineage-Kante src -> dst an. column_map: [(src_spalte, dst_spalte), ...]."""
    src, dst = get_table(src_fqn, token), get_table(dst_fqn, token)
    details = {
        "description": description,
        "source": "QueryLineage" if sql else "Manual",
        "columnsLineage": [
            {"fromColumns": [f"{src_fqn}.{s}"], "toColumn": f"{dst_fqn}.{d}"} for s, d in column_map
        ],
    }
    if sql:
        details["sqlQuery"] = sql
    request("PUT", "/lineage", {"edge": {
        "fromEntity": {"id": src["id"], "type": "table"},
        "toEntity": {"id": dst["id"], "type": "table"},
        "lineageDetails": details,
    }}, token)
    print(f"Lineage: {src_fqn} -> {dst_fqn}" + (" (mit SQL)" if sql else ""))
