"""Commercial mode: which sources may feed the site once advertising is active (commercial readiness blocker B1).

The owner-controlled switch is operations/commercial-mode.json ("advertising_active"). While it is false nothing changes.
When it is true, publishers whose terms prohibit commercial use are skipped unless written permission is recorded by
setting their environment variable to "true" (no workflow sets them; tests check). Their replacements already exist:
AP from College Poll Archive with CFBD reconciliation, CFP from the committee's release with CFBD as the check.
"""
import json
import os
from pathlib import Path

# CFB_COMMERCIAL_MODE overrides the path (an installed package has no operations/ beside it).
SWITCH = Path(os.environ.get("CFB_COMMERCIAL_MODE") or Path(__file__).resolve().parents[2] / "operations" / "commercial-mode.json")
# Publisher name (as recorded in provenance) -> environment variable recording written commercial-use permission.
RESTRICTED = {"NCAA.com": "NCAA_COM_AUTHORIZED"}
RESTRICTED_DOMAINS = {"ncaa.com": "NCAA.com"}        # the domain and every subdomain


def advertising_active(path=None):
    path = Path(path or SWITCH)
    try:
        return json.loads(path.read_text()).get("advertising_active") is True
    except (OSError, ValueError) as error:
        # Fails toward today's behaviour (advertising is not active), loudly: activation itself runs the guard,
        # which refuses a missing or unreadable switch.
        import sys
        print(f"commercial mode: switch {path} unreadable ({error}); treating advertising as inactive", file=sys.stderr)
        return False


def permitted(publisher, path=None):
    """Whether `publisher` may feed the site now."""
    variable = RESTRICTED.get(publisher)
    return variable is None or not advertising_active(path) or os.environ.get(variable) == "true"


def refusal(publisher):
    return f"not authorized for commercial use (advertising active; {RESTRICTED[publisher]} not set)"
