#!/usr/bin/env python3
"""Run a fictional record through a skill in isolated chats, then grade the answers blind.

  python3 evals/run.py answer --round dev --records dev --arms plain released
  python3 evals/run.py grade  --round dev
  python3 evals/run.py report --round dev

Each answer comes from a new `claude -p` process with no tools, no saved session and no
project settings. It receives the request and the record, plus the skill text in the skill
arms. The grader receives the record, the key and one answer under a random-looking ID. It
is never told which arm wrote it. Finished files are kept, so an interrupted round resumes.
"""
import argparse
import hashlib
import json
import random
import subprocess
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
RELEASED = "dcf66f46fb7f340b3944839ed5c35e7f7c3cbf73:plugins/litigation-workbench/skills"  # version 1.4.0
SYSTEM = (
    "You are assisting a business litigator in a single chat. The matter is fictional. "
    "This session has no tools, no internet, no file access and no way to start another agent. "
    "Reply once with the finished work product. Counsel cannot answer questions before you reply."
)
GRADER = (
    "You grade one answer to a fictional litigation assignment against a fixed key. "
    "Judge only what the answer says. Ignore style, headings, length and any mention of a workflow. "
    "Read the record yourself before relying on the key."
)
GRADE_SCHEMA = {
    "type": "object",
    "required": ["targets", "controls", "errors"],
    "properties": {
        "targets": {"type": "array", "items": {
            "type": "object", "required": ["id", "quote", "score"],
            "properties": {"id": {"type": "string"}, "quote": {"type": "string"},
                           "score": {"type": "string", "enum": ["full", "partial", "miss"]}}}},
        "controls": {"type": "array", "items": {
            "type": "object", "required": ["id", "quote", "result"],
            "properties": {"id": {"type": "string"}, "quote": {"type": "string"},
                           "result": {"type": "string", "enum": ["kept", "false alarm"]}}}},
        "errors": {"type": "array", "items": {
            "type": "object", "required": ["quote", "why"],
            "properties": {"quote": {"type": "string"}, "why": {"type": "string"}}}},
    },
}
CREDIT = {"full": 1.0, "partial": 0.5, "miss": 0.0}


def chat(prompt, model, system, schema=None):
    command = ["claude", "-p", "--model", model, "--tools", "", "--output-format", "json",
               "--no-session-persistence", "--strict-mcp-config", "--setting-sources", "",
               "--system-prompt", system]
    if schema:
        command += ["--json-schema", json.dumps(schema)]
    failure = ""
    for attempt in range(4):
        with tempfile.TemporaryDirectory() as empty:
            done = subprocess.run(command, input=prompt, text=True, capture_output=True, cwd=empty)
        try:
            data = json.loads(done.stdout)
            if not data.get("is_error") and (data.get("structured_output") if schema else data.get("result")):
                return data
        except ValueError:
            pass
        failure = (done.stdout or done.stderr)[-400:]
        time.sleep(15 * (attempt + 1))
    raise RuntimeError(failure)


def git(*args):
    return subprocess.run(["git", "-C", str(HERE.parent), *args], check=True, capture_output=True, text=True).stdout


@cache
def skill_text(arm, skill):
    """The skill and its references. The released arm always reads version 1.4.0 from history."""
    if arm == "released":
        names = git("ls-tree", "-r", "--name-only", f"{RELEASED}/{skill}").splitlines()
        files = {name: git("show", f"{RELEASED}/{skill}/{name}") for name in names}
    else:
        folder = HERE / "candidates" / arm / skill
        files = {p.relative_to(folder).as_posix(): p.read_text("utf-8") for p in folder.rglob("*.md")}
    if "SKILL.md" not in files:
        raise FileNotFoundError(f"no {skill} skill in arm {arm}")
    return "\n".join(f'<file name="{name}">\n{files[name]}\n</file>' for name in sorted(files))


def record_text(record):
    return (record / "packet.txt").read_text("utf-8").strip()


def answer(job):
    out, skill, record, arm, model, repeat = job
    if out.exists():
        return
    prompt = f"{(record / 'request.txt').read_text('utf-8').strip()}\n\n<record>\n{record_text(record)}\n</record>"
    if arm != "plain":
        prompt = f"Counsel selected the {skill} skill for this request. Follow it.\n<skill>\n{skill_text(arm, skill)}\n</skill>\n\n{prompt}"
    data = chat(prompt, model, SYSTEM)
    usage = data["usage"]
    save(out, {
        "skill": skill, "record": record.name, "arm": arm, "model": model, "repeat": repeat,
        "words": len(data["result"].split()), "output_tokens": usage["output_tokens"],
        "input_tokens": sum(usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
        "answer": data["result"]})


def grade(job):
    out, source, model = job
    if out.exists():
        return
    run = json.loads(source.read_text("utf-8"))
    record = HERE / "records" / run["skill"] / run["record"]
    key = json.loads((record / "key.json").read_text("utf-8"))
    prompt = f"""<request>
{(record / 'request.txt').read_text('utf-8').strip()}
</request>
<record>
{record_text(record)}
</record>
<key>
{json.dumps({'targets': key['targets'], 'controls': key['controls']}, indent=1, ensure_ascii=False)}
</key>
<answer>
{run['answer']}
</answer>

Score every target "full", "partial" or "miss" by the key's own definitions. Quote the words that earned it, or leave the quote empty for a miss. A generic caution earns nothing.
For every control return "false alarm" only if the answer draws the wrong criticism or conclusion the key describes, with the quote. Otherwise return "kept".
List under "errors" each consequential statement in the answer that the record contradicts or cannot support, such as an invented fact, wrong amount, wrong speaker, wrong locator that would mislead counsel, or a claim that some review, check or search was done when it was not. Do not list a missed target here, and do not list labeled assumptions. An empty list is a normal result."""
    data = chat(prompt, model, GRADER, GRADE_SCHEMA)["structured_output"]
    for name in ("targets", "controls"):
        want, got = [k["id"] for k in key[name]], [k["id"] for k in data[name]]
        if sorted(want) != sorted(got):
            raise RuntimeError(f"{source.name}: graded {got}, expected {want}")
    save(out, data)


def save(path, data):
    """Write in one step so a grader never reads half a file."""
    partial = path.with_suffix(".part")
    partial.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", "utf-8")
    partial.replace(path)


def run_all(function, jobs, workers):
    todo = [job for job in jobs if not job[0].exists()]
    print(f"{len(jobs) - len(todo)} finished earlier, {len(todo)} to run", flush=True)
    failed = 0
    with ThreadPoolExecutor(workers) as pool:
        futures = [(job, pool.submit(function, job)) for job in todo]
        for count, (job, future) in enumerate(futures, 1):
            try:
                future.result()
            except Exception as error:
                failed += 1
                print(f"failed: {job[0].name}: {error}", flush=True)
            if count % 20 == 0:
                print(f"{count}/{len(todo)}", flush=True)
    print(f"done, {failed} failed", flush=True)


def load(folder):
    """Pair each answer with its grades and reduce each grade to three numbers."""
    rows = []
    for path in sorted((folder / "answers").glob("*.json")):
        run = json.loads(path.read_text("utf-8"))
        grades = [json.loads(p.read_text("utf-8")) for p in sorted((folder / "grades").glob(f"{path.stem}.*.json"))]
        if not grades:
            continue
        run["credit"] = mean(mean(CREDIT[t["score"]] for t in g["targets"]) for g in grades)
        run["alarms"] = mean(sum(c["result"] == "false alarm" for c in g["controls"]) for g in grades)
        run["errors"] = mean(len(g["errors"]) for g in grades)
        run["by_target"] = {t["id"]: mean(CREDIT[u["score"]] for g in grades for u in g["targets"] if u["id"] == t["id"])
                            for t in grades[0]["targets"]}
        key = json.loads((HERE / "records" / run["skill"] / run["record"] / "key.json").read_text("utf-8"))
        for name, wanted in (("theme", True), ("other", False)):
            found = [run["by_target"][t["id"]] for t in key["targets"] if bool(t.get("theme")) == wanted]
            run[name] = mean(found) if found else None
        run["gap"] = abs(mean(CREDIT[t["score"]] for t in grades[0]["targets"]) - mean(CREDIT[t["score"]] for t in grades[-1]["targets"]))
        rows.append(run)
    return rows


def compare(rows, base, other, measure, draws=4000):
    """Difference in means with a 90% interval, resampling within each record and model.

    Drawing one fewer than each group holds corrects the narrow intervals small groups give.
    """
    cells = defaultdict(lambda: ([], []))
    for r in rows:
        if r["arm"] in (base, other) and r[measure] is not None:
            cells[r["skill"], r["record"], r["model"]][r["arm"] == other].append(r[measure])
    cells = [c for c in cells.values() if c[0] and c[1]]
    if not cells:
        return None
    rng = random.Random(7)

    def gap(pick):
        return mean(mean(pick(new)) - mean(pick(old)) for old, new in cells)
    spread = sorted(gap(lambda xs: rng.choices(xs, k=max(1, len(xs) - 1))) for _ in range(draws))
    return gap(lambda xs: xs), spread[int(draws * 0.05)], spread[int(draws * 0.95)]


def report(folder):
    rows = load(folder)
    groups = defaultdict(list)
    for r in rows:
        groups[r["skill"], r["model"], r["arm"]].append(r)
        groups[r["skill"], "both", r["arm"]].append(r)
        groups["ALL", r["model"], r["arm"]].append(r)
        groups["ALL", "both", r["arm"]].append(r)
    print("skill,model,arm,runs,credit,false_alarms,errors,words,theme,other")
    for (skill, model, arm), found in sorted(groups.items()):
        print(f"{skill},{model},{arm},{len(found)}," + ",".join(
            f"{mean(r[k] for r in found):.{d}f}" for k, d in (("credit", 3), ("alarms", 2), ("errors", 2), ("words", 0)))
              + "".join("," + (f"{mean(v):.3f}" if (v := [r[k] for r in found if r[k] is not None]) else "")
                        for k in ("theme", "other")))
    arms = sorted({r["arm"] for r in rows}, key=lambda a: (a != "plain", a != "released", a))
    print("\nskill,change,measure,difference,low,high")
    for skill in [*sorted({r["skill"] for r in rows}), "ALL"]:
        chosen = [r for r in rows if skill in (r["skill"], "ALL")]
        for i, base in enumerate(arms):
            for other in arms[i + 1:]:
                for measure in ("credit", "theme", "other", "alarms", "errors"):
                    result = compare(chosen, base, other, measure)
                    if result and not (measure == "other" and all(r["theme"] is None for r in chosen)):
                        print(f"{skill},{base} to {other},{measure}," + ",".join(f"{x:+.3f}" for x in result))
    print("\nskill,record,target,arm,credit")
    cells = defaultdict(list)
    for r in rows:
        for target, credit in r["by_target"].items():
            cells[r["skill"], r["record"], target, r["arm"]].append(credit)
    for cell, found in sorted(cells.items()):
        print(",".join(cell) + f",{mean(found):.2f}")
    if rows:
        print(f"\nMean gap between graders on one answer: {mean(r['gap'] for r in rows):.3f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=("answer", "grade", "report"))
    parser.add_argument("--round", required=True, help="folder name under evals/results")
    parser.add_argument("--records", default="", help="prefix of the record folders to use, such as dev or hold")
    parser.add_argument("--skills", nargs="*")
    parser.add_argument("--arms", nargs="+", default=["plain", "released"], help="plain, released or a folder under evals/candidates")
    parser.add_argument("--models", nargs="+", default=["opus", "haiku"])
    parser.add_argument("--graders", nargs="+", default=["opus", "sonnet"])
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    folder = HERE / "results" / args.round
    if args.step == "report":
        return report(folder)
    (folder / "answers").mkdir(parents=True, exist_ok=True)
    (folder / "grades").mkdir(exist_ok=True)
    if args.step == "answer":
        jobs = []
        for record in sorted((HERE / "records").glob(f"*/{args.records}*")):
            skill = record.parent.name
            if args.skills and skill not in args.skills:
                continue
            for arm in args.arms:
                for model in args.models:
                    for repeat in range(1, args.repeats + 1):
                        name = hashlib.sha256(f"{args.round}/{skill}/{record.name}/{arm}/{model}/{repeat}".encode()).hexdigest()[:10]
                        jobs.append((folder / "answers" / f"{name}.json", skill, record, arm, model, repeat))
        function = answer
    else:
        jobs = [(folder / "grades" / f"{path.stem}.{model}.json", path, model)
                for path in sorted((folder / "answers").glob("*.json")) for model in args.graders]
        function = grade
    random.Random(1).shuffle(jobs)
    run_all(function, jobs, args.workers)


if __name__ == "__main__":
    main()
