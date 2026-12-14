"""Build the same standalone report used by Streamlit, without a web server."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from dashboard.studio_data import ROOT, StudioOptions, build_studio_data


ASSETS = Path(__file__).parent


def render_report(data: dict[str, Any]) -> str:
    """Only trusted, local code is executable. Dynamic values stay in JSON."""
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    payload = payload.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    css = (ASSETS / "studio.css").read_text(encoding="utf-8")
    js = (ASSETS / "studio.js").read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<meta name="description" content="Adaptive Equity · Laboratorio per confrontare simulazioni storiche di strategie azionarie">
<title>Adaptive Equity · Portfolio Studio</title>
<style>{css}</style>
</head>
<body>
<a class="skip" href="#content">Vai ai dati · Skip to data</a>
<div id="studio"></div>
<div role="status" id="notice"></div>
<noscript>Attiva JavaScript per esplorare i risultati. JavaScript is required to explore this report.</noscript>
<script id="data" type="application/json">{payload}</script>
<script>{js}</script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "studio.html")
    parser.add_argument("--cutoff", default="2025-01-01")
    parser.add_argument("--costs", nargs="+", type=int, default=[0, 100, 375])
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--permutations", type=int, default=200)
    parser.add_argument("--symbols", nargs="+")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".html":
        parser.error("--output must be an .html file")
    opts = StudioOptions(
        cutoff=args.cutoff, top_k=args.top_k, costs=tuple(args.costs),
        permutations=args.permutations, symbols=tuple(args.symbols or ()),
    )
    try:
        data = build_studio_data(options=opts)
        report = render_report(data)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(report, encoding="utf-8", newline="\n")
    print(f"{args.output} · {len(data['days'])} sessions · {len(data['scenarios'])} scenarios")


if __name__ == "__main__":
    main()
