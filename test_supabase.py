
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from database import supabase

tables = ["students", "predictions", "interventions"]

for table in tables:
    try:
        result = (
            supabase
            .table(table)
            .select("*")
            .limit(1)
            .execute()
        )
        print(f"SUCCESS: '{table}' table is accessible.")
        print(f"Rows returned: {len(result.data)}")

    except Exception as error:
        print(f"FAILED: '{table}' table")
        print(type(error).__name__, ":", error)
