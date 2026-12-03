"""Check the harness structure and each stage's status.

Standard library only. Idea from icm-architect's links check and the ICM
template's workspace checker, cut down for a solo repo.

    python tools/check_harness.py            # structure + status of every stage
    python tools/check_harness.py --stage 02 # run stage 02's check, write check.md
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGES = ROOT / "stages"
SECTIONS = ["## Inputs", "## Process", "## Outputs", "## Check"]
LINK = re.compile(r"\]\(([^)#]+)(?:#[^)]*)?\)")


def broken_links(md: Path) -> list[str]:
    bad = []
    for target in LINK.findall(md.read_text(encoding="utf-8")):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        if not (md.parent / target).resolve().exists():
            bad.append(target)
    return bad


def stage_status(stage: Path) -> str:
    check = stage / "output" / "check.md"
    if not check.exists():
        return "open (no check.md)"
    first = check.read_text(encoding="utf-8").splitlines()[:1]
    return first[0] if first else "open (empty check.md)"


def structure() -> int:
    problems = 0
    for name in ["AGENTS.md", "CLAUDE.md", "PROJECT.md", "GLOSSARY.md", "A3.md"]:
        if not (ROOT / name).exists():
            print(f"MISSING {name}")
            problems += 1
    for md in [ROOT / "AGENTS.md", ROOT / "PROJECT.md", *STAGES.glob("*/CONTEXT.md")]:
        for target in broken_links(md):
            print(f"BROKEN LINK in {md.relative_to(ROOT)}: {target}")
            problems += 1
    for ctx in sorted(STAGES.glob("*/CONTEXT.md")):
        text = ctx.read_text(encoding="utf-8")
        missing = [s for s in SECTIONS if s not in text]
        if missing:
            print(f"{ctx.parent.name}: missing sections {missing}")
            problems += 1
        print(f"{ctx.parent.name:15} {stage_status(ctx.parent)}")
    for skill in sorted((ROOT / ".claude" / "skills").glob("*/SKILL.md")):
        head = skill.read_text(encoding="utf-8")[:400]
        if "name:" not in head or "description:" not in head:
            print(f"skill {skill.parent.name}: frontmatter needs name and description")
            problems += 1
    print("structure:", "ok" if problems == 0 else f"{problems} problem(s)")
    return problems


def check_02() -> str:
    out = STAGES / "02_research" / "output"
    data_check = out / "data-check.txt"
    if not data_check.exists():
        return "fail: stages/02_research/output/data-check.txt is missing; run tools/verify_data.py"
    a3 = (ROOT / "A3.md").read_text(encoding="utf-8")
    left = a3.count("TODO(data)")
    if left:
        return f"fail: A3.md still has {left} TODO(data)"
    header = data_check.read_text(encoding="utf-8")
    m = re.search(r"PLUTO_COLUMNS: (.*)", header)
    if not m:
        return "fail: data-check.txt has no PLUTO_COLUMNS line"
    have = {c.strip().lower() for c in m.group(1).split(",")}
    part4 = a3.split("## Part 4", 1)[-1]
    named = set(re.findall(r"PLUTO `(\w+)`", part4))
    missing = sorted(c for c in named if c.lower() not in have)
    if missing:
        return f"fail: Part 4 names PLUTO columns not in 24v2: {missing}"
    return f"pass: {len(named)} PLUTO columns in Part 4 all found in 24v2"


def check_03() -> str:
    runs = ROOT / "experiments" / "runs.csv"
    if not runs.exists():
        return "fail: experiments/runs.csv is missing"
    rows = list(csv.DictReader(runs.open(encoding="utf-8")))
    bench = [r for r in rows if r.get("model", "").lower().startswith("benchmark")]
    models = {r.get("model") for r in rows} - {r.get("model") for r in bench}
    holdout = [r for r in rows if r.get("split") == "holdout"]
    if not bench:
        return "fail: no benchmark row in runs.csv"
    if len(models) < 2:
        return "fail: fewer than two models in runs.csv"
    if len(holdout) != 1:
        return f"fail: holdout scored {len(holdout)} times (must be exactly 1)"
    return "pass"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["02", "03"])
    args = parser.parse_args()
    if not args.stage:
        return 1 if structure() else 0
    verdict = {"02": check_02, "03": check_03}[args.stage]()
    stage_dir = next(STAGES.glob(f"{args.stage}_*"))
    (stage_dir / "output").mkdir(exist_ok=True)
    (stage_dir / "output" / "check.md").write_text(verdict + "\n", encoding="utf-8")
    print(verdict)
    return 0 if verdict.startswith("pass") else 1


if __name__ == "__main__":
    sys.exit(main())
