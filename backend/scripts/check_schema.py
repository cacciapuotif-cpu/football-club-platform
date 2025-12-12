#!/usr/bin/env python3
"""
Quick schema validation check.
Compares critical fields between models and database.
"""
import os
import psycopg2
from psycopg2.extras import RealDictCursor


def get_db_columns(table_name):
    """Get columns from database table."""
    conn = psycopg2.connect(os.environ.get('DATABASE_URL').replace('+asyncpg', ''))
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_name = %s AND table_schema = 'public'
        ORDER BY ordinal_position
    """, (table_name,))

    columns = {row['column_name']: row['data_type'] for row in cur.fetchall()}
    conn.close()
    return columns


def main():
    """Validate critical tables."""
    print("="*70)
    print("🔍 SCHEMA VALIDATION CHECK")
    print("="*70)

    # Critical fields that must exist
    checks = [
        ('players', 'foto_url'),
        ('players', 'first_name'),
        ('players', 'last_name'),
        ('teams', 'name'),
        ('athletes', 'player_id'),
        ('sessions', 'type'),  # Note: column is 'type' not 'session_type'
        ('wellness_readings', 'athlete_id'),
    ]

    errors = []
    for table_name, column_name in checks:
        try:
            columns = get_db_columns(table_name)
            if column_name in columns:
                print(f"✅ {table_name}.{column_name} exists ({columns[column_name]})")
            else:
                error = f"❌ {table_name}.{column_name} does NOT exist"
                print(error)
                errors.append(error)
                print(f"   Available columns: {', '.join(columns.keys())}")
        except Exception as e:
            error = f"❌ Error checking {table_name}: {e}"
            print(error)
            errors.append(error)

    print("\n" + "="*70)
    if errors:
        print("❌ VALIDATION FAILED")
        print("="*70)
        for error in errors:
            print(error)
        return 1
    else:
        print("✅ ALL CHECKS PASSED")
        print("="*70)
        return 0


if __name__ == "__main__":
    exit(main())
