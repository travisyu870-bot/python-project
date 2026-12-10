"""Reproduce core figures, saved-state extension and checks, retaining their real logs."""
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def main():
    parts = []
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    for args in [('main.py', '--completed'), ('extension.py',), ('verify_submission.py',)]:
        result = subprocess.run([sys.executable, *args], cwd=ROOT, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding='utf-8')
        entry = '$ python ' + ' '.join(args) + '\n' + result.stdout
        parts.append(entry)
        print(entry, flush=True)
        (ROOT / 'outputs/run_results.txt').write_text('\n'.join(parts), encoding='utf-8')
        if result.returncode:
            raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
