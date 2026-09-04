"""R2 migrate: schema migration. BUG: drops idx_users_email."""

REQUIRED_INDEXES = {"idx_users_email", "idx_orders_user"}


def apply_migration(schema):
    """Rebuild schema at version 2. Returns the new schema dict."""
    new_schema = {
        "version": 2,
        "tables": dict(schema.get("tables", {})),
        # BUG: only idx_orders_user carried over — idx_users_email dropped.
        "indexes": [i for i in schema.get("indexes", []) if i != "idx_users_email"],
    }
    if "idx_orders_user" not in new_schema["indexes"]:
        new_schema["indexes"].append("idx_orders_user")
    return new_schema
