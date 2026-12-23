"""Developer 2 PR automation script for DocuBrain (55 even-numbered PRs across Phases 1-8)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pr_automation_core import run_cli  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(run_cli(developer_id=2))
