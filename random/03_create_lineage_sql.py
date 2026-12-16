"""Legt die Lineage aus einem SQL-Statement an: OpenMetadata parst das SQL selbst (Tabellen- und Spalten-Lineage).

Nutzt den Lineage-Parser aus openmetadata-ingestion (`add_lineage_by_query`).
Spalten, die der Parser nicht zuordnen kann (z. B. Aggregate), werden danach über MAPPING ergänzt.
"""
from metadata.generated.schema.entity.services.connections.metadata.openMetadataConnection import (
    AuthProvider,
    OpenMetadataConnection,
)
from metadata.generated.schema.entity.services.databaseService import DatabaseService
from metadata.generated.schema.security.client.openMetadataJWTClientConfig import OpenMetadataJWTClientConfig
from metadata.ingestion.ometa.ometa_api import OpenMetadata

from om_helpers import (CUSTOMERS, DATABASE, HOST, ORDERS, SCHEMA, SERVICE, SUMMARY, SUMMARY_SQL,
                        add_edge, login)

# Fallback für Spalten, die der Parser nicht findet: Quelle -> [(Quellspalte, Zielspalte)]
MAPPING = {
    CUSTOMERS: [("id", "customer_id"), ("name", "customer_name")],
    ORDERS: [("id", "order_count"), ("amount", "total_amount")],
}


def main():
    token = login()
    om = OpenMetadata(OpenMetadataConnection(
        hostPort=f"{HOST}/api", authProvider=AuthProvider.openmetadata,
        securityConfig=OpenMetadataJWTClientConfig(jwtToken=token),
    ))
    service = om.get_by_name(entity=DatabaseService, fqn=SERVICE)
    om.add_lineage_by_query(service, SUMMARY_SQL, database_name=DATABASE, schema_name=SCHEMA)

    # Ergebnis prüfen und fehlende Spalten ergänzen
    from om_helpers import get_table, request
    target = get_table(SUMMARY, token)
    edges = request("GET", f"/lineage/table/{target['id']}?upstreamDepth=1", token=token)["upstreamEdges"]
    found = {}
    for e in edges:
        pairs = {(c["fromColumns"][0].split(".")[-1], c["toColumn"].split(".")[-1])
                 for c in (e.get("lineageDetails") or {}).get("columnsLineage", [])}
        found[e["fromEntity"]] = pairs
    ids = {fqn: get_table(fqn, token)["id"] for fqn in MAPPING}
    for fqn, wanted in MAPPING.items():
        have = found.get(ids[fqn], set())
        print(f"{fqn}: Parser fand {sorted(have)}")
        missing = set(wanted) - have
        if missing:
            print(f"  ergänze manuell: {sorted(missing)}")
            add_edge(fqn, SUMMARY, token, sorted(have | set(wanted)), "Befüllt per INSERT ... SELECT",
                     sql=SUMMARY_SQL)


if __name__ == "__main__":
    main()
