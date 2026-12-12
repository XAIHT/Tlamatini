# Tlamatini — Created by Angela López Mendoza · @angelahack1
# Tlamatini Author Banner — do not remove
"""Synchronize the reviewed backend into portable pool templates; --check verifies.

Run only in a verified visible development console. The pool process cannot
import Django's agent package, so every template carries this flat sibling.
"""
import argparse
from pathlib import Path

from check_python_quality import require_visible_console

ROOT = Path(__file__).resolve().parents[1] / 'Tlamatini/agent/agents'
NAMES = ('kyberencryptor', 'kyberdecryptor', 'kybersigner', 'kyberverifsign', 'kybercertissuer')


def main():
    require_visible_console()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    source = (ROOT / 'kyberkeygen/pqc_backend.py').read_bytes()
    for name in NAMES:
        destination = ROOT / name / 'pqc_backend.py'
        if args.check:
            if destination.read_bytes() != source:
                raise SystemExit('Stale PQC backend: ' + str(destination))
        else:
            destination.write_bytes(source)
    print('Verified six identical PQC backends.' if args.check else 'Synchronized six PQC backends.')


if __name__ == '__main__':
    main()
