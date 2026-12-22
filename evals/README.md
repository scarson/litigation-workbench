# Skill checks

The two deposition skills were tested before release. The other six were not. This folder holds the test for those six: `argument-review`, `brief-audit`, `case-treatment-check`, `damages-reconciliation`, `evidence-matrix` and `lexis-research-handoff`.

## Protocol, fixed before any run

**Records.** Each skill has four fictional records in `records/<skill>/`. `dev-1` and `dev-2` show how the released skill behaves and may guide a revision. `hold-1` and `hold-2` are kept from the agent that writes a revision until the revision is frozen. Each record has the lawyer's request, the packet and a key. The authors saw a one-line description of the job and were told not to read the skill. A second agent answered each record without the key, then checked and repaired the record and key. Those blind answers found most targets, so expect high scores from a strong model.

**Key.** Five to seven targets are things a careful answer must get right. Three or four controls look suspicious and are fine. No target rewards a layout, an ID scheme or the name of a workflow, because the plain arm never sees those instructions.

**Round 1.** Each dev record goes to two arms, the plain request and the same request with the released 1.4.0 skill. Two models answer (`opus` and `haiku`), three times each, in isolated chats without tools. That gives 12 answers per skill and arm.

**Grading.** Two models (`opus` and `sonnet`) grade every answer separately against the record and key. They never learn the arm, though a skill can leave a recognizable shape in an answer. A target earns 1, 0.5 or 0. We report the average credit, false alarms on controls per answer, and consequential unsupported statements per answer. The two grades are averaged.

**When to revise.** Consider a revision if the released skill earns less credit than the plain request, adds false alarms or errors, or averages under half credit on a target for a reason a general instruction could address. Never add an instruction that only makes sense for a dev record.

**Round 2.** Run the plain request, the released skill and the frozen candidate on the held-out records, six times per model.

**When to adopt a revision.** On the held-out records its average credit must be at least 0.05 above the released skill, with a 90% interval for the difference that excludes zero. Neither model may lose more than 0.03. False alarms and errors together may rise by no more than 0.25 per answer. Otherwise the released text stays, and the result is reported either way. Intervals come from resampling answers within each record and model, so they describe repeat runs on these records and not new matters.

**Proposed handling rules.** A read-through of the skills suggested short additions about clawed-back and privileged documents, protective-order designations, settlement offers, errata sheets and Rule 30(b)(6) designees. The wording was frozen in `candidates/corrected` before the five `safe-*` records that test it existed. Targets marked `"theme": true` test the addition. Three arms run six times per model on these records. An addition ships only if the released skill averages under 0.8 on the theme targets, the addition raises that by at least 0.10, and credit on the other targets, false alarms and errors stay within the limits above. If the released skill already handles the point, the skill stays short.

**Grader check.** We damaged twelve full-credit answers on purpose. Each lost two targets, had two weakened to the partial standard, and gained one false alarm and one invented fact. `results/calibration` holds them.

**Round 2 additions, written after round 1 and before any round 2 run.** Round 1 hit a ceiling. The stronger model earned almost every point without a skill, so short records cannot show whether a skill helps it. Three things follow.

- `long-1` is one matter file of 11,000 words or more for each of the six skills. The plain and released arms answer it four times per model. This measures the skills on a record too long to hold in one glance. No adoption decision rests on it.
- The privilege rule for `evidence-matrix` closed a real gap but made the smaller model treat ordinary documents as privileged, so it failed the harm limit. A narrower version in `candidates/revised` was fixed before `safe-2` and `safe-3` were written. It ships if it raises theme credit on those two records by at least 0.10 and stays within the harm limits there and on the held-out records.
- `damages-reconciliation` produced more unsupported statements than the plain request. The aim of its revision is fewer errors at equal coverage, so it ships if errors on the held-out records fall by at least 0.25 per answer against the released skill, credit falls by no more than 0.03, and false alarms rise by no more than 0.10.

**What this cannot show.** The records are short and invented, and the authors, answerers and graders are all Claude models. The published deposition tests used GPT models. A result here does not carry over to another model, predict performance on a real matter or measure attorney time. Without tools, `argument-review` can only reach its handoff path, so independent delegation is untested.

## Results

The runs were made on December 22, 2026, with the models that the `opus`, `sonnet` and `haiku` aliases pointed to that day.

**Released skill against the plain request.** On the short dev records the skills made no measurable difference to coverage. Average credit was 0.959 with the skill and 0.956 without it, and no single skill showed a clear gain. The larger model earned 0.999 without a skill, which left nothing to improve. The smaller model earned 0.918 with a skill and 0.913 without. Unsupported statements per answer changed more than coverage did:

| Skill | Plain | Released | Difference (90% interval) |
| --- | --- | --- | --- |
| `case-treatment-check` | 1.42 | 0.79 | −0.62 (−1.19 to −0.06) |
| `lexis-research-handoff` | 0.88 | 0.50 | −0.38 (−0.62 to −0.06) |
| `brief-audit` | 1.04 | 0.79 | −0.25 (−0.69 to +0.25) |
| `evidence-matrix` | 1.21 | 1.04 | −0.17 (−0.50 to +0.19) |
| `argument-review` | 0.96 | 1.17 | +0.21 (−0.44 to +0.88) |
| `damages-reconciliation` | 0.50 | 1.12 | +0.62 (+0.25 to +1.00) |

Two of these intervals exclude zero in the skill's favor and one against it. The later rounds below did not confirm the two improvements, and they gave mixed results on damages.

**Long records.** Length did not bring out a benefit either. Across six matter files of 11,000 words or more, average credit was 0.952 with the skill and 0.956 without it (difference −0.005, −0.015 to +0.006). Unsupported statements were 1.60 with the skill and 1.33 without (+0.27, −0.03 to +0.57). The larger model earned 0.99 in both arms. For `case-treatment-check` the change in unsupported statements reversed to +0.44 (−0.00 to +0.92). For `lexis-research-handoff` it shrank to −0.06 (−1.08 to +0.92).

**Damages and the smaller model.** Four rounds compared the released `damages-reconciliation` skill with the plain request. The change in unsupported statements per answer was +0.62 on the dev records, −0.25 on the handling records, −0.17 on the held-out records and +0.94 on the long record (+0.42 to +1.42). Nearly all of the difference came from the smaller model. The graders' notes for the two rounds with an increase show unrelated slips in arithmetic, dates and attribution, not one repeated mistake. Use a strong model for this skill and recalculate every figure.

**Handling rules.** The released skills already averaged at least 0.87 on the handling targets for `brief-audit` (1.00), `damages-reconciliation` (0.89) and `record-to-deposition` (0.87). The proposed additions were dropped. `evidence-matrix` averaged 0.63. Its first proposed rule raised that by 0.27 but added 0.54 false alarms and unsupported statements per answer, so it failed the harm limit.

**Narrower privilege rule for `evidence-matrix`: not adopted.** On the two fresh records it raised credit on the handling targets by 0.090 (+0.017 to +0.167), short of the required 0.10. On the held-out records the smaller model lost 0.036 credit, more than the 0.03 allowed. Both misses are small. The larger model scored at least 0.98 on the fresh handling targets without the rule. The text is in `candidates/revised` for anyone who wants to test it further.

**Damages revision: not adopted.** Unsupported statements rose by 0.23 per answer on the held-out records instead of falling by 0.25.

**Grader check.** Across the 12 damaged answers both graders caught every planted false alarm and invented fact. No removed target earned full credit from either grader, and every weakened target earned half. The high scores above are not lenient grading.

**Untested edits.** Version 1.4.1 changes the wording of `argument-review` and `case-treatment-check` to correct model guidance and keep matter details out of outside searches. These are direct corrections. The runs above used the 1.4.0 text.

## Run it

```sh
python3 evals/run.py answer --round dev --records dev
python3 evals/run.py grade --round dev
python3 evals/run.py report --round dev
```

This needs the `claude` command line tool, signed in. Each finished round is in `results` as a CSV summary and a ZIP of every answer and grade. Unzip one inside `results` to rerun its report. Put a revised skill in `evals/candidates/<name>/<skill>/` and add `<name>` to `--arms`.
