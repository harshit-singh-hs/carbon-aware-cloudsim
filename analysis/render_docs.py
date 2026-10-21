"""
Step 5 of the pipeline: fill the documentation templates with the numbers from results/numbers.json,
so README and viva guide never contain hand-typed results.

    python analysis/render_docs.py
"""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
N = json.loads((ROOT / "results" / "numbers.json").read_text(encoding="utf-8"))

for template, out in [("docs/VIVA_GUIDE.template.md", "docs/VIVA_GUIDE.md"),
                      ("docs/README.template.md", "README.md")]:
    text = (ROOT / template).read_text(encoding="utf-8").format_map(N)
    (ROOT / out).write_text(text, encoding="utf-8")
    print("written", out)
