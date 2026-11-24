"""The docs do not point at things that are not there."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = [p for p in ROOT.rglob("*.md") if ".venv" not in p.parts and ".git" not in p.parts]


def test_every_named_test_exists():
    named = set()
    for doc in DOCS:
        named |= set(re.findall(r"`(tests/[\w/]+\.py)(?:::(\w+))?`", doc.read_text()))
    assert len(named) > 15
    for file, fn in named:
        path = ROOT / file
        assert path.is_file(), f"{file} is named in the docs but does not exist"
        if fn:
            assert f"def {fn}(" in path.read_text(), f"{file}::{fn} is named in the docs but does not exist"


def test_every_relative_link_resolves():
    for doc in DOCS:
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", doc.read_text()):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            assert (doc.parent / target).exists(), f"{doc.relative_to(ROOT)} links to {target}, which does not exist"


def test_no_em_dashes_in_user_facing_text():
    for doc in [*DOCS, *ROOT.joinpath("src").rglob("*.py")]:
        assert "—" not in doc.read_text(encoding="utf-8"), doc
