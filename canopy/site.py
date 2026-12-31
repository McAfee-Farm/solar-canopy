"""Stage the documents for the public web site (GitHub Pages, built with MkDocs).

    python -m canopy.site          # writes build/site_src/
    mkdocs build --strict          # writes build/site/ from it (mkdocs.yml)

The site is built from a copy, never from the working files: the generated documents stay byte-identical and
carry no web-only markup. The copy keeps the repository's folder layout, so the documents' relative links to
drawings, tables and inputs work unchanged. A link to something that is not copied (code, tests, the
manufacturers' documents under references/, a bare folder) is turned into a link to the repository on GitHub.
"""

from __future__ import annotations

import posixpath
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "site_src"

# Folders copied whole, and single files; everything else is reached through the repository link.
COPY_DIRS = ("docs", "cad", "bom")
COPY_GLOBS = ("design/*.toml",)
HOME = ("README.md", "index.md")
SKIP = ("__pycache__", ".ipynb_checkpoints")

_LINK = re.compile(r"(\]\()([^)\s]+)(\))")
_EXTERNAL = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|#|//)", re.IGNORECASE)
_NESTED = re.compile(r"^( {2,3})([-*+] |\d+\. )")
_ITEM = re.compile(r"^(?:[-*+] |\d+\. )")


def repo_url(root: Path = ROOT) -> str:
    m = re.search(r"^repo_url:\s*(\S+)", (root / "mkdocs.yml").read_text(), re.MULTILINE)
    if not m:
        raise ValueError("mkdocs.yml has no repo_url")
    return m.group(1).rstrip("/")


def staged_files(root: Path = ROOT) -> dict[str, str]:
    """{path in the site: path in the repository}, both with forward slashes."""
    out = {HOME[1]: HOME[0]}
    for d in COPY_DIRS:
        for f in sorted((root / d).rglob("*")):
            if f.is_file() and not any(part in SKIP or part.startswith(".") for part in f.relative_to(root).parts):
                rel = f.relative_to(root).as_posix()
                out[rel] = rel
    for pattern in COPY_GLOBS:
        for f in sorted(root.glob(pattern)):
            rel = f.relative_to(root).as_posix()
            out[rel] = rel
    return out


def rewrite_links(text: str, repo_path: str, staged: set[str], url: str, root: Path = ROOT) -> str:
    """Point every relative link of the document at `repo_path` to the site if its target is staged, else to GitHub."""
    here = posixpath.dirname(repo_path)

    def fix(m: re.Match) -> str:
        target = m.group(2)
        if _EXTERNAL.match(target):
            return m.group(0)
        path, _, frag = target.partition("#")
        if not path:
            return m.group(0)
        rel = posixpath.normpath(posixpath.join(here, path))
        if rel.startswith(".."):
            raise ValueError(f"{repo_path}: link leaves the repository: {target}")
        if rel in staged and not path.endswith("/"):
            return m.group(0)
        on_disk = root / rel
        if on_disk.is_dir():
            kind = "tree"
        elif on_disk.is_file():
            kind = "blob"
        else:
            raise ValueError(f"{repo_path}: link to a file that does not exist: {target}")
        return f"{m.group(1)}{url}/{kind}/main/{rel}{'#' + frag if frag else ''}{m.group(3)}"

    return _LINK.sub(fix, text)


def for_python_markdown(text: str) -> str:
    """The documents are written for GitHub's Markdown. MkDocs differs in two ways that matter here: it wants four
    spaces before a nested list item (the documents use two or three), and a list cannot start straight after a
    paragraph line without a blank line between."""
    out, fenced, block_is_list = [], False, False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        if fenced:
            out.append(line)
            continue
        is_item = bool(_ITEM.match(line))
        if not line.strip():
            block_is_list = False
        elif not out or not out[-1].strip():
            block_is_list = is_item or bool(_NESTED.match(line))
        elif is_item and not block_is_list:
            out.append("")
            block_is_list = True
        out.append(_NESTED.sub(lambda m: "    " + m.group(2), line))
    return "\n".join(out)


def data_page(staged: dict[str, str]) -> str:
    """A page listing the tables, drawings and model files that can be downloaded."""
    def rows(prefix: str, suffixes: tuple[str, ...]) -> list[str]:
        return [f"- [{posixpath.basename(f)}]({f})" for f in sorted(staged) if f.startswith(prefix) and f.endswith(suffixes)]

    hold = ROOT / "bom" / "HOLD.txt"
    parts = ["# Data and drawings\n", *([f"> **{hold.read_text().splitlines()[0]}**\n"] if hold.is_file() else []), ("Every file here is generated from the same parameters as the documents. Tables are CSV, results JSON, inputs TOML, "
              "the model STEP (millimetres) and the drawings DXF, SVG and PNG.\n")]
    for title, prefix, suffixes in (("The plan: tables, drawings, 3D model", "docs/plan/", (".csv", ".step", ".dxf", ".svg", ".png")), ("First design: bill of materials", "bom/", (".csv",)), ("First design: calculation tables", "docs/calcs/", (".csv", ".json")),
                                    ("First design: build guide as data", "docs/guide/", (".json",)), ("Comparison study", "docs/study/", (".csv", ".json", ".dxf", ".svg", ".png")), ("Design inputs", "design/", (".toml",)),
                                    ("First design: 3D model", "cad/", (".step", ".scad", ".json")), ("First design: drawings", "cad/drawings/", (".png", ".svg", ".dxf"))):
        found = [r for r in rows(prefix, suffixes) if prefix != "cad/" or "/drawings/" not in r]
        if found:
            parts += [f"## {title}\n", "\n".join(found) + "\n"]
    return "\n".join(parts)


def stage(out: Path = OUT, root: Path = ROOT) -> list[str]:
    """Write the site's source tree into `out`. Returns the staged paths."""
    files = staged_files(root)
    url = repo_url(root)
    names = set(files)
    if out.exists():
        shutil.rmtree(out)
    for site_path, repo_path in files.items():
        dst = out / site_path
        dst.parent.mkdir(parents=True, exist_ok=True)
        if site_path.endswith(".md"):
            text = (root / repo_path).read_text()
            dst.write_text(for_python_markdown(rewrite_links(text, repo_path, names, url, root)))
        else:
            shutil.copyfile(root / repo_path, dst)
    (out / "data.md").write_text(data_page(files))
    return sorted([*files, "data.md"])


if __name__ == "__main__":
    print(f"{len(stage())} files staged in {OUT.relative_to(ROOT)}")
