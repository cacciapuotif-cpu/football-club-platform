"""Wrapper to run seed_wellness_all_players with proper UTF-8 encoding."""
import sys
import io

# Force UTF-8 encoding for stdout
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# Import and run the main script
from seed_wellness_all_players import main
import asyncio

if __name__ == "__main__":
    asyncio.run(main())
