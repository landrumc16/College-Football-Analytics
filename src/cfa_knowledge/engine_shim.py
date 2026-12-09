"""Run one unchanged analytical engine with a pinned wall clock and an input audit.

Usage: python -m cfa_knowledge.engine_shim <iso-time> <audit-file> <module> [args...]

Only datetime.now()/utcnow()/today() and time.time() are pinned, so two runs on the same inputs are byte-identical; no
engine code, parameter or methodology is touched. Every file the engine opens is appended to <audit-file>."""
import datetime as _dt
import os.path
import runpy
import sys
import time as _time

pinned_iso, audit_path, module, *args = sys.argv[1:]
PINNED = _dt.datetime.fromisoformat(pinned_iso)
_real = _dt.datetime


class FrozenDateTime(_real):
    @classmethod
    def now(cls, tz=None):
        value = PINNED.astimezone(tz) if tz else PINNED.astimezone(_dt.timezone.utc).replace(tzinfo=None)
        return cls.fromisoformat(value.isoformat())

    @classmethod
    def utcnow(cls):
        return cls.now(_dt.timezone.utc).replace(tzinfo=None)

    @classmethod
    def today(cls):
        return cls.now()


_dt.datetime = FrozenDateTime
_time.time = lambda: PINNED.timestamp()
opened = set()
_abspath = os.path.abspath


def _audit(event, payload):
    if event == "open" and isinstance(payload[0], (str, bytes)) and not str(payload[1]).startswith("w"):
        opened.add(_abspath(payload[0] if isinstance(payload[0], str) else payload[0].decode()))


sys.addaudithook(_audit)
sys.argv = [module, *args]
try:
    runpy.run_module(module, run_name="__main__", alter_sys=True)
finally:
    with open(audit_path, "a") as out:
        for p in sorted(opened):
            out.write(p + "\n")
