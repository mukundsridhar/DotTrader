#!/usr/bin/env python3
"""
Database migration script to add symbols_to_trade column to global_configs table.

This migration adds persistent storage for the trading symbols list.
Run this script if you get an error: "no such column: global_configs.symbols_to_trade"

Usage:
    python3 migrate_add_symbols_to_trade.py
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
    """Add symbols_to_trade column to global_configs table."""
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
        if check_column_exists(cursor, "global_configs", "symbols_to_trade"):
            print("✅ Column 'symbols_to_trade' already exists in global_configs table")
            print("   No migration needed!")
            conn.close()
            return

        print("➕ Adding 'symbols_to_trade' column to global_configs table...")

        # Add the column
        cursor.execute("""
            ALTER TABLE global_configs
            ADD COLUMN symbols_to_trade VARCHAR DEFAULT '["AAPL","MSFT","GOOGL"]' NOT NULL
        """)

        conn.commit()

        # Verify the column was added
        if check_column_exists(cursor, "global_configs", "symbols_to_trade"):
            print("✅ Migration successful!")
            print("   Column 'symbols_to_trade' has been added to global_configs table")
            print("   Default symbols: AAPL, MSFT, GOOGL")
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
    print("  Add symbols_to_trade column to global_configs")
    print("="*60 + "\n")

    migrate()

    print("\n" + "="*60)
    print("  Migration completed successfully!")
    print("  Symbols are now persisted in the database")
    print("="*60 + "\n")
