# Generated owner entry. Paths and identity rules are in references/cli-access.json.
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "security/authentik-saas-cli/scripts"))
from owner_request import main
if __name__ == "__main__":
    raise SystemExit(main(Path(__file__).resolve().parents[1]))
