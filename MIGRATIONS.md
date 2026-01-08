# Database Migrations

This document tracks all database schema changes and provides migration instructions.

## Migration History

### 2026-01-08 (Part 2): Add symbols_to_trade column to global_configs

**Issue**: Symbols added in the UI were not persisting across page refreshes

**Description**: Added `symbols_to_trade` column to `global_configs` table to store the list of symbols to trade in the database. This replaces localStorage-based persistence with proper database storage.

**Migration Script**: `migrate_add_symbols_to_trade.py`

**Manual Migration**:
```bash
sqlite3 dottrader.db "ALTER TABLE global_configs ADD COLUMN symbols_to_trade VARCHAR DEFAULT '[\"AAPL\",\"MSFT\",\"GOOGL\"]' NOT NULL;"
```

**Automatic Migration**:
```bash
python3 migrate_add_symbols_to_trade.py
```

**Verification**:
```bash
sqlite3 dottrader.db "SELECT symbols_to_trade FROM global_configs LIMIT 1;"
```

### 2026-01-08 (Part 1): Add timeframe column to symbol_configs

**Issue**: `OperationalError: no such column: symbol_configs.timeframe`

**Description**: Added `timeframe` column to `symbol_configs` table to support per-symbol timeframe configuration (1h, 4h, 1d).

**Migration Script**: `migrate_add_timeframe.py`

**Manual Migration**:
```bash
sqlite3 dottrader.db "ALTER TABLE symbol_configs ADD COLUMN timeframe VARCHAR DEFAULT '1h' NOT NULL;"
```

**Automatic Migration**:
```bash
python3 migrate_add_timeframe.py
```

**Verification**:
```bash
sqlite3 dottrader.db ".schema symbol_configs"
```

## Running Migrations

### Option 1: Automatic (Recommended)

Run the migration script for your specific issue:

```bash
python3 migrate_add_timeframe.py
```

### Option 2: Manual

If you prefer to run migrations manually:

```bash
sqlite3 dottrader.db
```

Then execute the SQL commands listed in the manual migration section.

### Option 3: Fresh Start

If you don't have important data and want to start fresh:

```bash
# Backup your database first!
cp dottrader.db dottrader.db.backup

# Delete the database
rm dottrader.db

# Restart the application - it will recreate the database with the latest schema
./start.sh
```

## Troubleshooting

### "no such column" errors

These errors occur when the database schema is out of sync with the code models. Run the appropriate migration script or recreate the database.

### Migration script fails

1. Check that you're in the project root directory
2. Ensure the database file exists (`dottrader.db`)
3. Verify you have write permissions
4. Check that no processes are accessing the database

### Rolling back a migration

SQLite doesn't support rolling back ALTER TABLE operations. To revert:

1. Restore from backup: `cp dottrader.db.backup dottrader.db`
2. Or manually drop the column (requires recreating the table)

## Best Practices

1. **Always backup before migrating**: `cp dottrader.db dottrader.db.backup`
2. **Stop the application before migrating**: `./stop.sh`
3. **Test in development first** before running on production
4. **Keep migration scripts** for future reference and deployment

## Future Migrations

When adding new database fields or tables:

1. Update the SQLAlchemy model in `backend/models/`
2. Create a migration script in the project root
3. Document the migration in this file
4. Test the migration on a copy of the database
5. Run the migration on production

## Schema Changes Requiring Migrations

- Adding new columns
- Removing columns (requires table recreation in SQLite)
- Changing column types (requires table recreation in SQLite)
- Adding constraints
- Changing indexes

## Current Schema Version

**Version**: 1.1
**Last Updated**: 2026-01-08
**Changes**: Added timeframe column to symbol_configs
