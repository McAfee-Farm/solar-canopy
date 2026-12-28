"""The staged copy that the public web site is built from (canopy/site.py)."""

import hashlib
import posixpath
import re
from pathlib import Path

from canopy import site

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"\]\(([^)\s]+)\)")


def _sums(folder: Path) -> dict[str, str]:
    return {f.relative_to(folder).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(folder.rglob("*")) if f.is_file()}


def test_every_link_in_the_staged_documents_resolves(tmp_path):
    before = _sums(ROOT / "docs")
    names = set(site.stage(tmp_path / "a"))
    url = site.repo_url()
    assert {"index.md", "data.md", "docs/proposal.md", "docs/build_guide.md", "docs/open_questions.md", "bom/bom.csv"} <= names
    assert not any(n.startswith(("scratch/", "references/", "canopy/", "tests/")) for n in names)
    for name in sorted(n for n in names if n.endswith(".md")):
        for target in LINK.findall((tmp_path / "a" / name).read_text()):
            if target.startswith("#"):
                continue
            if re.match(r"[a-z]+:", target):
                assert target.startswith(("https://", "http://")), (name, target)
                if "github.com/McAfee-Farm" in target:
                    assert target.startswith(url + "/"), (name, target)
                continue
            path = posixpath.normpath(posixpath.join(posixpath.dirname(name), target.partition("#")[0]))
            assert path in names, f"{name}: {target} is not on the site"
    # staging reads the documents and never writes to them, and gives the same files every time
    assert _sums(ROOT / "docs") == before
    site.stage(tmp_path / "b")
    assert _sums(tmp_path / "a") == _sums(tmp_path / "b")


def test_links_to_code_and_references_go_to_the_repository():
    url = site.repo_url()
    staged = set(site.staged_files())
    text = "[a](../canopy/design.py) [b](../references/) ![c](guide/cover.png) [d](proposal.md#9-cost) [e](https://example.org) [f](../bom/)"
    out = site.rewrite_links(text, "docs/x.md", staged, url)
    assert f"[a]({url}/blob/main/canopy/design.py)" in out
    assert f"[b]({url}/tree/main/references)" in out
    assert "![c](guide/cover.png)" in out and "[d](proposal.md#9-cost)" in out and "[e](https://example.org)" in out
    assert f"[f]({url}/tree/main/bom)" in out


def test_lists_are_adapted_for_the_site_generator():
    text = "para\n- one\n  more\n- two\n\n1. first\n   - inner\n   - inner two\n2. second\n"
    out = site.for_python_markdown(text).split("\n")
    assert out[:3] == ["para", "", "- one"]            # a blank line before a list that follows a paragraph
    assert out[3:5] == ["  more", "- two"]             # and none inside a list
    assert "    - inner" in out and "    - inner two" in out


def test_every_page_in_the_navigation_is_staged():
    staged = {"index.md", "data.md", *site.staged_files()}
    nav = re.findall(r":\s*(\S+\.md)\s*$", (ROOT / "mkdocs.yml").read_text().split("\nnav:")[1], re.MULTILINE)
    assert len(nav) >= 10 and set(nav) <= staged
    assert {n for n in staged if n.endswith(".md")} == set(nav), "a document is staged but not in the navigation (mkdocs.yml)"
