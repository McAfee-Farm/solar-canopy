"""Sourcing guide: for each line of the bill of materials, what the part must be, a proposed product and an alternative.

The data is design/sourcing.toml (an input, written by hand from makers' and sellers' pages, each with the date it
was checked). This module joins it to the bill of materials and writes docs/sourcing.md and bom/sourcing.csv.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUBSTITUTION = {
    "none": "Buy exactly this product",
    "equal_only": "Only an equal",
    "free": "Any product that meets the list",
}
VERIFIED = {
    "maker_page": "checked on the maker's page",
    "seller_page": "checked on a seller's page",
    "not_verified": "NOT VERIFIED: confirm before ordering",
    "not_applicable": "",
}
SOURCE_FIELDS = ("maker", "model", "where", "url", "verified", "checked", "note")


def load(path: Path | None = None) -> dict:
    with (path or ROOT / "design" / "sourcing.toml").open("rb") as fh:
        return tomllib.load(fh)["parts"]


def _qty(v) -> str:
    return f"{v:,.0f}" if float(v) == int(v) else f"{v:,.2f}"


def join(parts: dict, items: list[dict]) -> list[dict]:
    """One entry per sourcing key, in bill-of-materials order, with the rows bought to it. Fails if the two disagree."""
    faults, out, seen = [], [], {}
    for it in items:
        key = it["sourcing_key"]
        if key == "owned":
            continue
        if key not in parts:
            faults.append(f"bill-of-materials row {it['item']!r} has no entry [parts.{key}] in design/sourcing.toml")
            continue
        if key not in seen:
            seen[key] = dict(parts[key], key=key, category=it["category"], rows=[])
            out.append(seen[key])
        seen[key]["rows"].append(it)
    order = list(dict.fromkeys(e["category"] for e in out))  # one heading per category: a late row joins its category
    out.sort(key=lambda e: order.index(e["category"]))
    faults += [f"design/sourcing.toml entry [parts.{k}] matches no bill-of-materials row" for k in parts if k not in seen]
    for e in out:
        k = e["key"]
        if not e.get("must") or not e.get("why"):
            faults.append(f"[parts.{k}] needs `must` and `why`")
        if e.get("substitution") not in SUBSTITUTION:
            faults.append(f"[parts.{k}] substitution must be one of {sorted(SUBSTITUTION)}")
        if e.get("substitution") in ("none", "equal_only") and not e.get("substitution_note"):
            faults.append(f"[parts.{k}] says why in substitution_note when substitution is not free")
        for which in ("proposed", "alternative"):
            src = e.get(which)
            if src is None:
                continue
            if set(src) - set(SOURCE_FIELDS):
                faults.append(f"[parts.{k}.{which}] unknown fields {sorted(set(src) - set(SOURCE_FIELDS))}")
            if src.get("verified") not in VERIFIED:
                faults.append(f"[parts.{k}.{which}] verified must be one of {sorted(VERIFIED)}")
            if src.get("verified") in ("maker_page", "seller_page") and not (str(src.get("url", "")).startswith("https://") and src.get("checked")):
                faults.append(f"[parts.{k}.{which}] a checked source needs an https url and the date it was checked")
            if not src.get("maker") and not src.get("note"):
                faults.append(f"[parts.{k}.{which}] needs a maker or a note")
    if faults:
        raise ValueError("sourcing data does not match the bill of materials:\n" + "\n".join(faults))
    return out


def _source(src: dict | None) -> str:
    if not src:
        return "none named."
    name = " ".join(str(src[f]) for f in ("maker", "model") if src.get(f))
    checked = src["verified"] in ("maker_page", "seller_page")
    if src.get("url") and checked:
        name = f"[{name}]({src['url']})"
    bits = [name] if name else []
    if src.get("where") and src["verified"] != "not_applicable":
        bits.append(f"from {src['where']}")
    status = VERIFIED[src["verified"]]
    if status:
        bits.append(f"({status}{', ' + str(src['checked']) if checked else ''})")
    text = " ".join(bits)
    if src.get("url") and not checked:
        text += f" ([page]({src['url']}))"
    note = str(src.get("note", "")).strip()
    return f"{text}. {note}" if note and text else (note or text + ".")


def _rows_text(e: dict) -> str:
    return "; ".join(f"{_qty(r['to_buy'])} {r['unit']} {r['item']}" for r in e["rows"])


def markdown(entries: list[dict], header: str, banner: str = "") -> str:
    out = [header, "# Sourcing guide: what to look for when buying each part\n"]
    if banner:
        out.append(banner.rstrip() + "\n")
    exact = [e for e in entries if e["substitution"] == "none"]
    unverified = [e for e in entries if (e.get("proposed") or {}).get("verified") == "not_verified"]
    exact_list = "\n".join(f"- **{e['proposed'].get('model') or e['rows'][0]['item']}** ({e['title']}): {e['substitution_note']}" for e in exact)
    out.append(f"""This goes with the [bill of materials](../bom/bom.csv): that file says how many of each part, this one says what the part has to be.
The same data is in [bom/sourcing.csv](../bom/sourcing.csv) (the `sourcing_key` column of the bill of materials points to it).

**This is not a stamped design.** A part named here was chosen by the author from the maker's or a seller's published page on the date
shown. Products, part numbers and stock change: check the part in your hand against the "must have" list, not only against the name.

## How to read an entry

- **Must have**: the properties to check on the label, the stamp or the data sheet. If one is missing, it is the wrong part.
- **Proposed** and **Alternative**: one product that meets the list and a second source or a second product. The link is the page that
  was checked. Prices are not given here; the estimate is in the bill of materials.
- **Do not accept**: things that look right on the shelf and are not.
- **Substitution** says how free the choice is:
  - *{SUBSTITUTION['none']}*: a calculation or a listing in this package is written for this product and no other.
  - *{SUBSTITUTION['equal_only']}*: another make is acceptable only if it matches the rating or listing named.
  - *{SUBSTITUTION['free']}*: an ordinary item; any make will do.

## Buy these exactly

{exact_list}
""")
    if unverified:
        out.append("## Not yet confirmed\n\nThe product proposed for each of these parts could not be confirmed on a published page (many retail sites refuse automated reading).\nThe must-have list still holds; confirm the model with the seller before ordering. Alternatives that are not confirmed say so in their entry.\n\n"
                   + "\n".join(f"- {e['title']}" for e in unverified) + "\n")
    category = None
    for e in entries:
        if e["category"] != category:
            category = e["category"]
            out.append(f"## {category}\n")
        lines = [f"### {e['title']}\n", f"**Buy:** {_rows_text(e)}\n", "**Must have:**\n", *[f"- {m}" for m in e["must"]], "", f"**Why:** {e['why']}\n",
                 f"**Proposed:** {_source(e.get('proposed'))}\n", f"**Alternative:** {_source(e.get('alternative'))}\n"]
        if e.get("avoid"):
            lines += ["**Do not accept:**\n", *[f"- {a}" for a in e["avoid"]], ""]
        note = f" {e['substitution_note']}" if e.get("substitution_note") else ""
        lines.append(f"**Substitution:** {SUBSTITUTION[e['substitution']]}.{note}\n")
        out.append("\n".join(lines))
    return "\n".join(out)


def csv_rows(entries: list[dict]) -> list[dict]:
    rows = []
    for e in entries:
        row = {"sourcing_key": e["key"], "category": e["category"], "part": e["title"], "bom_items": "; ".join(r["item"] for r in e["rows"]),
               "must_have": "; ".join(e["must"]), "why": e["why"], "do_not_accept": "; ".join(e.get("avoid", [])),
               "substitution": e["substitution"], "substitution_note": e.get("substitution_note", "")}
        for which in ("proposed", "alternative"):
            src = e.get(which) or {}
            for f in SOURCE_FIELDS:
                row[f"{which}_{f}"] = src.get(f, "")
        rows.append(row)
    return rows
