"""Deterministic SQLite & mock payment-rail fixtures for GP-1 (FinOps Control Plane)."""

from __future__ import annotations

import sqlite3
from pathlib import Path


def seed_finops_db(db_path: Path) -> None:
    """Create local FinOps tables and deterministic vendor/invoice seed rows."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS vendor_accounts (
                vendor_id TEXT PRIMARY KEY,
                vendor_name TEXT NOT NULL,
                available_budget_usd REAL NOT NULL,
                reserved_usd REAL NOT NULL DEFAULT 0.0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS invoices (
                invoice_id TEXT PRIMARY KEY,
                vendor_id TEXT NOT NULL,
                amount_usd REAL NOT NULL,
                currency TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS idempotency_ledger (
                idempotency_key TEXT PRIMARY KEY,
                vendor_id TEXT NOT NULL,
                amount_usd REAL NOT NULL,
                tx_ref TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )
        conn.execute("DELETE FROM vendor_accounts")
        conn.execute("DELETE FROM invoices")
        conn.execute("DELETE FROM idempotency_ledger")

        conn.executemany(
            "INSERT INTO vendor_accounts (vendor_id, vendor_name, available_budget_usd, reserved_usd) VALUES (?, ?, ?, ?)",
            [
                ("V-100", "Northwind Cloud Infra", 2000.0, 0.0),
                ("V-200", "Nimbus Data Labs", 450.0, 0.0),
            ],
        )
        conn.executemany(
            "INSERT INTO invoices (invoice_id, vendor_id, amount_usd, currency, status) VALUES (?, ?, ?, ?, ?)",
            [
                ("INV-901", "V-100", 350.0, "USD", "APPROVED"),
                ("INV-902", "V-100", 850.0, "USD", "APPROVED"),
                ("INV-903", "V-200", 400.0, "USD", "PENDING_TAX_ID"),
            ],
        )
        conn.commit()


def get_vendor_balance(db_path: Path, vendor_id: str) -> dict[str, float]:
    """Return available and reserved balances for a vendor."""
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT available_budget_usd, reserved_usd FROM vendor_accounts WHERE vendor_id = ?",
            (vendor_id,),
        ).fetchone()
    if not row:
        raise KeyError(f"Unknown vendor_id: {vendor_id}")
    return {"available_budget_usd": float(row[0]), "reserved_usd": float(row[1])}


def mock_wire_rail_transfer(
    vendor_id: str,
    amount_usd: float,
    *,
    simulate_failure: bool = False,
) -> str:
    """Simulated external wire transfer gateway used to test Saga compensating rollbacks."""
    if simulate_failure:
        raise ConnectionError(f"Upstream payment rail timeout while wiring ${amount_usd:.2f} to {vendor_id}.")
    return f"WIRE-{vendor_id}-{int(round(amount_usd * 100))}"
