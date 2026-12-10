"""Command-line entry point: load a sponsor CSV, rank it, write the result.

Usage:
    python -m sponsor_scout.cli data/sample_sponsors.csv

Writes a readable report (sponsor_report.docx) and the full ranking as a
spreadsheet (ranked_sponsors.csv).
"""

import argparse
import csv
import sys

from .loader import load_sponsors, EmptySponsorFileError
from .report import write_report
from .scoring import rank_sponsors, _FACTOR_LABELS


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Rank prospective sponsors by fit for the robotics team."
    )
    parser.add_argument("input_csv", help="Path to the sponsor-lead CSV file")
    parser.add_argument(
        "--out", default="ranked_sponsors.csv",
        help="Path to write the ranked output CSV (default: ranked_sponsors.csv)",
    )
    parser.add_argument(
        "--report", default="sponsor_report.docx",
        help="Path to write the Word report (default: sponsor_report.docx)",
    )
    return parser


def run(input_csv: str, out_csv: str, report_path: str = None) -> int:
    try:
        sponsors = load_sponsors(input_csv)
    except EmptySponsorFileError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"Error: input file not found: {input_csv}", file=sys.stderr)
        return 1

    everyone = rank_sponsors(sponsors)
    # Companies that already support us aren't leads, so they don't get a rank.
    ranked = [s for s in everyone if not s.sponsor.current_sponsor]
    current = [s for s in everyone if s.sponsor.current_sponsor]

    fieldnames = ["rank", "name", "total_score"] + list(_FACTOR_LABELS.keys()) + ["current_sponsor", "rationale"]
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for i, scored in enumerate(ranked + current, start=1):
            row = {
                "rank": "" if scored.sponsor.current_sponsor else i,
                "name": scored.sponsor.name,
                "total_score": scored.total_score,
                "current_sponsor": "true" if scored.sponsor.current_sponsor else "",
                "rationale": scored.rationale,
            }
            row.update(scored.factor_scores)
            writer.writerow(row)

    print(f"Ranked {len(ranked)} sponsor(s). Top 3:")
    for scored in ranked[:3]:
        print(f"  {scored.total_score:5.1f}  {scored.sponsor.name}  -- {scored.rationale}")
    print(f"Full ranking written to {out_csv}")
    if report_path:
        write_report(everyone, report_path)
        print(f"Report written to {report_path}")
    return 0


def main():
    args = build_parser().parse_args()
    sys.exit(run(args.input_csv, args.out, args.report))


if __name__ == "__main__":
    main()
