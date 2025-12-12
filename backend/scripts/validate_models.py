#!/usr/bin/env python3
"""
Script to validate that SQLModel models match the database schema.
Prevents schema/model mismatches that cause runtime errors.
"""
import asyncio
import sys
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import create_async_engine
from app.config import settings
from app.models.player import Player
from app.models.team import Team
from app.models.sessions_wellness import Athlete, Session, WellnessReading


async def validate_models():
    """Compare SQLModel definitions with actual database schema."""
    engine = create_async_engine(settings.DATABASE_URL)
    errors = []

    async with engine.connect() as conn:
        # Get database inspector
        def sync_inspect(connection):
            return inspect(connection)

        inspector = await conn.run_sync(sync_inspect)

        # Models to validate (core tables only)
        models_to_check = [
            Player,
            Team,
            Athlete,
            Session,
            WellnessReading,
        ]

        for model in models_to_check:
            table_name = model.__tablename__
            print(f"\n🔍 Validating {model.__name__} -> {table_name}")

            # Check if table exists
            if table_name not in inspector.get_table_names():
                errors.append(f"❌ Table '{table_name}' does not exist in database")
                continue

            # Get columns from database
            db_columns = {col['name']: col for col in inspector.get_columns(table_name)}

            # Get columns from model
            model_columns = {}
            for field_name, field_info in model.model_fields.items():
                # Skip relationships and computed fields
                if hasattr(field_info, 'sa_column') and field_info.sa_column is None:
                    continue
                model_columns[field_name] = field_info

            # Check for missing columns in database
            for col_name in model_columns:
                if col_name not in db_columns:
                    errors.append(
                        f"❌ {model.__name__}.{col_name}: "
                        f"Column exists in model but NOT in database table '{table_name}'"
                    )

            # Check for extra columns in database not in model
            for col_name in db_columns:
                if col_name not in model_columns:
                    # Warn but don't error - DB can have extra columns
                    print(f"⚠️  {table_name}.{col_name}: Column exists in DB but not in {model.__name__} model")

            if not errors:
                print(f"✅ {model.__name__} validated successfully")

    await engine.dispose()

    # Report results
    if errors:
        print("\n" + "="*70)
        print("❌ VALIDATION FAILED - Schema/Model Mismatches Detected:")
        print("="*70)
        for error in errors:
            print(error)
        print("\n💡 Fix these issues by:")
        print("   1. Update the model to match the database schema, OR")
        print("   2. Create an Alembic migration to update the database")
        print("   3. Run: alembic revision --autogenerate -m 'description'")
        print("="*70)
        return False
    else:
        print("\n" + "="*70)
        print("✅ ALL MODELS VALIDATED SUCCESSFULLY")
        print("="*70)
        return True


if __name__ == "__main__":
    success = asyncio.run(validate_models())
    sys.exit(0 if success else 1)
