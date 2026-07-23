"""Advance PostgreSQL identity sequences after importing explicit primary keys."""
from sqlalchemy import text

def sync_sequences(db,tables):
    if db.bind.dialect.name!='postgresql':return
    allowed={'customers','suppliers','parts','orders','purchase_orders'}
    for table in tables:
        if table not in allowed:raise ValueError('Unsupported sequence table')
        # Table identifiers are selected from the fixed allowlist above.
        db.execute(text(f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), COALESCE(MAX(id), 1), MAX(id) IS NOT NULL) FROM {table}"))
