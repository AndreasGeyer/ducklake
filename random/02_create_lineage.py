"""Legt eine Lineage (inkl. Spalten-Lineage) ohne SQL an: customers, orders -> customer_order_summary."""
from om_helpers import CUSTOMERS, ORDERS, SUMMARY, add_edge, login


def main():
    token = login()
    add_edge(CUSTOMERS, SUMMARY, token,
             [("id", "customer_id"), ("name", "customer_name")], "Kundendaten fließen in die Summary")
    add_edge(ORDERS, SUMMARY, token,
             [("id", "order_count"), ("amount", "total_amount")], "Bestelldaten werden aggregiert")


if __name__ == "__main__":
    main()
