"""Score the demo and image rules against labelled READMEs.

    python eval/score_rules.py            print precision and recall per split
    python eval/score_rules.py --errors   also list the tune READMEs a rule got wrong

READMEs come from the exact npm and PyPI versions in labels.json, so the numbers can
be reproduced. Needs network on the first run; files are cached outside the repo.
"""

import argparse
import json
import sys
import tarfile
import tempfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from repolens.checks import run_checks  # noqa: E402

CACHE = Path(tempfile.gettempdir()) / "repolens-eval"
RULES = {"demo": "Demo link", "image": "Screenshot or image"}


def read_npm(name: str, version: str) -> str:
    url = f"https://registry.npmjs.org/{name}/-/{name.split('/')[-1]}-{version}.tgz"
    with requests.get(url, stream=True, timeout=60) as response:
        response.raise_for_status()
        with tarfile.open(fileobj=response.raw, mode="r|gz") as archive:
            for member in archive:  # stop at the README instead of downloading the whole package
                if member.isfile() and member.name.count("/") == 1 and member.name.lower().endswith(("/readme.md", "/readme.markdown")):
                    return archive.extractfile(member).read().decode("utf-8", "replace")
    raise RuntimeError(f"{name} {version} has no README")


def read_pypi(name: str, version: str) -> str:
    response = requests.get(f"https://pypi.org/pypi/{name}/{version}/json", timeout=60)
    response.raise_for_status()
    return response.json()["info"]["description"]


def load(package: str, version: str) -> str:
    source, name = package.split(":", 1)
    file = CACHE / f"{source}-{name.replace('/', '__')}-{version}.md"
    if not file.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        file.write_text((read_npm if source == "npm" else read_pypi)(name, version), encoding="utf-8")
    return file.read_text(encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--errors", action="store_true")
    args = parser.parse_args()
    rows = json.loads((ROOT / "eval" / "labels.json").read_text(encoding="utf-8"))["readmes"]
    found = {row["package"]: {c.label: c for c in run_checks(load(row["package"], row["version"]))} for row in rows}

    for key, label in RULES.items():
        for split in ("tune", "score"):
            labelled = [row for row in rows if row["split"] == split and row[key] is not None]
            hit = [row for row in labelled if found[row["package"]][label].passed]
            right = sum(row[key] for row in hit)
            present = sum(row[key] for row in labelled)
            print(f"{label:20} {split:6} precision {right}/{len(hit)} = {right / max(len(hit), 1):.2f}   "
                  f"recall {right}/{present} = {right / present:.2f}   README {len(labelled)}")
        if args.errors:
            for row in rows:
                check = found[row["package"]][label]
                if row["split"] == "tune" and row[key] is not None and check.passed != row[key]:
                    print("   ", "false alarm" if check.passed else "missed     ", row["package"], "|", check.detail if check.passed else "")


if __name__ == "__main__":
    main()
