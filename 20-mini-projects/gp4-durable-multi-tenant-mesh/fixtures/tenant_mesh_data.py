"""Fixtures for GP-4 (Durable Multi-Tenant Supply-Chain & Compliance Mesh)."""

from __future__ import annotations

from typing import Any

TENANT_REGISTRY: dict[str, dict[str, Any]] = {
    "acme-corp": {
        "tier": "starter",
        "warehouses": ["us-east-1"],
        "credit_limit_usd": 5000.0,
    },
    "globex-io": {
        "tier": "enterprise",
        "warehouses": ["eu-central-1", "us-west-2"],
        "credit_limit_usd": 50000.0,
    },
}


def get_compliance_files() -> list[dict[str, str]]:
    """Variable-count file batch for dynamic Send(...) map-reduce audit (16-01)."""
    return [
        {"path": "auth.py", "content": "JWT_EXPIRY_S = 900  # clean"},
        {"path": "customs_export.py", "content": "CARGO_ITEM = 'dual_use_encrypted_lidar_module'"},
        {"path": "billing_webhook.py", "content": "SECRET_EMAIL = 'alice@acme.test' SSN = '123-45-6789'"},
        {"path": "docs.md", "content": "Standard commercial shipping guidelines."},
    ]
