#!/usr/bin/env python3
"""
Database migration script to add timeframe column to symbol_configs table.

This migration adds support for per-symbol timeframe configuration.
Run this script if you get an error: "no such column: symbol_configs.timeframe"

Usage:
    python3 migrate_add_timeframe.py
"""

import sqlite3
import sys
from pathlib import Path

# Database path
DB_PATH = Path(__file__).parent / "dottrader.db"


def check_column_exists(cursor, table_name, column_name):
    """Check if a column exists in a table."""
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [row[1] for row in cursor.fetchall()]
    return column_name in columns


def migrate():
    """Add timeframe column to symbol_configs table."""
    if not DB_PATH.exists():
        print(f"❌ Error: Database not found at {DB_PATH}")
        print("   Please run the application first to create the database.")
        sys.exit(1)

    print(f"📊 Database: {DB_PATH}")
    print("🔧 Starting migration...")

    try:
        # Connect to database
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Check if column already exists
        if check_column_exists(cursor, "symbol_configs", "timeframe"):
            print("✅ Column 'timeframe' already exists in symbol_configs table")
            print("   No migration needed!")
            conn.close()
            return

        print("➕ Adding 'timeframe' column to symbol_configs table...")

        # Add the column
        cursor.execute("""
            ALTER TABLE symbol_configs
            ADD COLUMN timeframe VARCHAR DEFAULT '1h' NOT NULL
        """)

        conn.commit()

        # Verify the column was added
        if check_column_exists(cursor, "symbol_configs", "timeframe"):
            print("✅ Migration successful!")
            print("   Column 'timeframe' has been added to symbol_configs table")
        else:
            print("❌ Migration failed: Column was not added")
            sys.exit(1)

        conn.close()

    except sqlite3.Error as e:
        print(f"❌ Database error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    print("\n" + "="*60)
    print("  DotTrader Database Migration")
    print("  Add timeframe column to symbol_configs")
    print("="*60 + "\n")

    migrate()

    print("\n" + "="*60)
    print("  Migration completed successfully!")
    print("="*60 + "\n")
