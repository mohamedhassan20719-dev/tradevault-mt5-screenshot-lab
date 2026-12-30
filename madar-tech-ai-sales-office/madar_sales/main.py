import csv, json
from pathlib import Path
from .scout import discover
from .scoring import rank
from .writer import make_draft, make_report

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
FIELDS = ["score","signal_quality","title","summary","source","published","url","product_name","product_url","keyword_matches","intent_matches"]

def run():
    OUT.mkdir(exist_ok=True)
    raw, errors = discover()
    ranked = rank(raw)
    with (OUT / "opportunities.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows({k: item.get(k, "") for k in FIELDS} for item in ranked)
    (OUT / "drafts.md").write_text(
        "# Reviewable outreach drafts\n\n" + ("\n".join(make_draft(x) for x in ranked[:20]) if ranked else "No drafts: no relevant signals found.\n"),
        encoding="utf-8"
    )
    (OUT / "daily_report.md").write_text(make_report(ranked, errors), encoding="utf-8")
    (OUT / "run_summary.json").write_text(json.dumps({
        "signals_collected": len(raw), "opportunities_scored": len(ranked),
        "feed_errors": errors, "automated_sending": False
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Collected {len(raw)} public signals; scored {len(ranked)} opportunities; {len(errors)} feed errors.")

if __name__ == "__main__":
    run()
