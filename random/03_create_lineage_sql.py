"""Legt dieselbe Lineage wie 02 an, hängt aber das erzeugende SQL an die Kanten (lineageDetails.sqlQuery).

Bestehende Kanten werden dabei aktualisiert (PUT), nicht dupliziert.
In OpenMetadata sichtbar: Lineage-Ansicht -> Kante anklicken -> SQL-Query.
"""
from om_helpers import CUSTOMERS, ORDERS, SUMMARY, SUMMARY_SQL, add_edge, login


def main():
    token = login()
    add_edge(CUSTOMERS, SUMMARY, token, [("id", "customer_id"), ("name", "customer_name")],
             "Befüllt per INSERT ... SELECT", sql=SUMMARY_SQL)
    add_edge(ORDERS, SUMMARY, token, [("id", "order_count"), ("amount", "total_amount")],
             "Befüllt per INSERT ... SELECT", sql=SUMMARY_SQL)


if __name__ == "__main__":
    main()
