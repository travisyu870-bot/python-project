"""Restore just the required model and demo inputs from the course download."""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
FILES = json.loads(Path(__file__).with_name('data_sha256.json').read_text(encoding='utf-8'))


def copy_and_hash(reader, writer=None):
    digest = hashlib.sha256()
    for part in iter(lambda: reader.read(1024 * 1024), b''):
        digest.update(part)
        if writer is not None:
            writer.write(part)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, nargs='?',
                        default=Path.home() / 'Downloads' / 'Python_Final_Project.zip')
    args = parser.parse_args()
    if not args.archive.is_file():
        parser.error(f'Course archive not found: {args.archive}. Pass the path to Python_Final_Project.zip.')
    written = 0
    with ZipFile(args.archive) as archive:
        for name, expected in FILES.items():
            path = (ROOT / name).resolve()
            if not path.is_relative_to(ROOT):
                raise ValueError('Invalid data path')
            if path.exists():
                with path.open('rb') as existing:
                    if copy_and_hash(existing) != expected:
                        raise ValueError(f'Existing file differs from course copy: {name}. Back it up first.')
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open('Python_Final_Project/' + name) as source:
                temp = NamedTemporaryFile(dir=path.parent, delete=False)
                try:
                    with temp:
                        actual = copy_and_hash(source, temp)
                    if actual != expected:
                        raise ValueError(f'Data checksum mismatch: {name}')
                    Path(temp.name).replace(path)
                    written += 1
                finally:
                    Path(temp.name).unlink(missing_ok=True)
    print(f'Verified {len(FILES)} files. Restored {written}.')


if __name__ == '__main__':
    main()
