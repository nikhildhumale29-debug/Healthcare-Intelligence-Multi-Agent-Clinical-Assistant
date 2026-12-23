"""Ask the assistant a question: python scripts/ask.py 1 "your question"."""
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.agents.graph import run_assistant  # noqa: E402
from src.database.connection import SessionLocal  # noqa: E402


def main() -> int:
    if len(sys.argv) != 3 or not sys.argv[1].isdigit():
        print(__doc__)
        return 1

    with SessionLocal() as db:
        result = run_assistant(db, int(sys.argv[1]), sys.argv[2])
    print(f"Agent: {result['agent']}")
    print(f"Sources: {len(result['sources'])}")
    print(result["answer"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
