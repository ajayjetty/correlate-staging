"""The open core never reaches into a pack, and a pack can only see the past."""

import ast
import importlib.util
import sys
import sysconfig
from pathlib import Path

import pandas as pd
import pytest

from correlate import __version__, packs
from correlate.config import StudyError, load_study
from correlate.features import FeatureBuilder
from correlate.history import read_tables
from correlate.panel import build_panel

from .conftest import write_study

SRC = Path(__file__).resolve().parents[1] / "src" / "correlate"
DECLARED = {"numpy", "pandas", "scipy", "statsmodels", "correlate", "__future__"}
STDLIB = sysconfig.get_paths()["stdlib"]


def is_stdlib(name: str) -> bool:
    if name in sys.builtin_module_names:
        return True
    spec = importlib.util.find_spec(name)
    return spec is not None and spec.origin is not None and spec.origin.startswith(STDLIB) and "site-packages" not in spec.origin


def imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text())
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            out.add(node.module.split(".")[0])
    return out


def test_core_imports_only_its_own_dependencies():
    for f in SRC.glob("*.py"):
        stray = {m for m in imports(f) - DECLARED if not is_stdlib(m)}
        assert not stray, f"{f.name} imports {stray}; the core may not import a pack or anything not declared"


def test_core_never_names_the_packs_folder():
    for f in SRC.glob("*.py"):
        assert "correlate_packs" not in f.read_text()


def recorder():
    seen = []

    def build(view, lookback):
        seen.append((view.at, view.events["time"].max() if len(view.events) else None))
        n = view.events.groupby("id").size().reindex(view.entities.index).fillna(0)
        return pd.DataFrame({"demo.events_ever": n.astype(float)}, index=view.entities.index)

    return seen, packs.Pack("demo", "test pack", (FeatureBuilder("events_ever", "events ever seen", build),))


def test_a_pack_adds_features_and_sees_only_the_past(tmp_path):
    study = load_study(write_study(tmp_path, packs=["demo"]))
    seen, pack = recorder()
    loaded = packs.load(study.packs, {"demo": pack})
    rows = build_panel(study, read_tables(study), loaded).rows
    assert "demo.events_ever" in rows.columns
    for at, latest in seen:
        assert latest is None or latest < at


def test_a_pack_column_without_its_prefix_is_refused(tmp_path):
    study = load_study(write_study(tmp_path, packs=["demo"]))

    def bad(view, lookback):
        return pd.DataFrame({"x": 1.0}, index=view.entities.index)

    pack = packs.Pack("demo", "bad", (FeatureBuilder("x", "x", bad),))
    with pytest.raises(StudyError, match="must start with 'demo.'"):
        build_panel(study, read_tables(study), packs.load(study.packs, {"demo": pack}))


def test_a_missing_pack_is_named():
    with pytest.raises(StudyError, match="pack 'retail' is not installed"):
        packs.load(("retail",), {})


def test_a_pack_for_another_version_is_refused():
    fits, other = (packs.Pack("demo", "x", (), engines=(v,)) for v in (__version__.rsplit(".", 1)[0], "99.0"))
    assert packs.load(("demo",), {"demo": fits}) == [fits]
    with pytest.raises(StudyError, match=f"works with Correlate 99.0, and this is {__version__}"):
        packs.load(("demo",), {"demo": other})


def test_the_pack_example_in_the_docs_runs(tmp_path):
    doc = (Path(__file__).resolve().parents[1] / "docs" / "PACKS.md").read_text()
    code = doc.split("```python\n")[1].split("```")[0]
    space: dict = {}
    exec(compile(code, "docs/PACKS.md", "exec"), space)
    path = write_study(tmp_path, packs=["retail"])
    (tmp_path / "e.csv").write_text(
        "id,time,kind\nA,2024-03-01,return\nA,2024-03-02,order\nB,2024-03-05,order\nD,2024-04-10,return\nE,2024-03-01,order\nC,2024-06-01,order\n"
    )
    study = load_study(path)
    rows = build_panel(study, read_tables(study), packs.load(study.packs, {"retail": space["PACK"]})).rows
    first = rows[rows["at"] == rows["at"].min()].set_index("entity")
    assert first.loc["A", "retail.returns_share"] == 0.5
