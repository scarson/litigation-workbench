"""Run with: python3 -m unittest discover evals"""
import json
import tempfile
import unittest
from pathlib import Path

import run


class Records(unittest.TestCase):
    def test_every_record_is_complete(self):
        folders = [p for p in (run.HERE / "records").glob("*/*") if p.is_dir()]
        self.assertTrue(folders)
        for folder in folders:
            with self.subTest(folder.relative_to(run.HERE)):
                self.assertEqual({p.name for p in folder.iterdir()}, {"request.txt", "packet.txt", "key.json"})
                key = json.loads((folder / "key.json").read_text("utf-8"))
                ids = [item["id"] for item in key["targets"] + key["controls"]]
                self.assertEqual(len(ids), len(set(ids)))
                for target in key["targets"]:
                    self.assertLessEqual({"what", "locator", "full", "partial"}, target.keys())
                for control in key["controls"]:
                    self.assertLessEqual({"what", "locator", "false_alarm"}, control.keys())


class Skills(unittest.TestCase):
    def test_every_arm_receives_its_skill(self):
        for arm in ("released", *(p.name for p in (run.HERE / "candidates").iterdir())):
            for folder in (run.HERE / "records").iterdir():
                if arm == "released" or (run.HERE / "candidates" / arm / folder.name).is_dir():
                    with self.subTest(arm=arm, skill=folder.name):
                        self.assertIn(f"name: {folder.name}", run.skill_text(arm, folder.name))


class Scoring(unittest.TestCase):
    def test_two_graders_are_averaged(self):
        def grade(scores, alarm, errors):
            return {"targets": [{"id": i, "score": s, "quote": ""} for i, s in scores.items()],
                    "controls": [{"id": "C1", "result": alarm, "quote": ""}],
                    "errors": [{"quote": "", "why": ""}] * errors}
        with tempfile.TemporaryDirectory() as name:
            here = run.HERE
            self.addCleanup(setattr, run, "HERE", here)
            run.HERE = root = Path(name)
            record, results = root / "records/s/safe-1", root / "results/r"
            for folder in (record, results / "answers", results / "grades"):
                folder.mkdir(parents=True)
            (record / "key.json").write_text(json.dumps({"targets": [{"id": "T1", "theme": True}, {"id": "T2", "theme": False}]}))
            (results / "answers/a.json").write_text(json.dumps({"skill": "s", "record": "safe-1", "arm": "plain", "model": "m"}))
            (results / "grades/a.x.json").write_text(json.dumps(grade({"T1": "full", "T2": "miss"}, "kept", 0)))
            (results / "grades/a.y.json").write_text(json.dumps(grade({"T1": "full", "T2": "partial"}, "false alarm", 3)))
            row, = run.load(results)
        self.assertEqual(row["credit"], 0.625)
        self.assertEqual((row["theme"], row["other"]), (1.0, 0.25))
        self.assertEqual((row["alarms"], row["errors"], row["gap"]), (0.5, 1.5, 0.25))

    def rows(self, arm, values, record="r"):
        return [{"skill": "s", "record": record, "model": "m", "arm": arm, "credit": v} for v in values]

    def test_interval_separates_a_clear_change_from_noise(self):
        clear = self.rows("a", [.1, .2, .1, .2]) + self.rows("b", [.8, .9, .8, .9])
        middle, low, high = run.compare(clear, "a", "b", "credit")
        self.assertAlmostEqual(middle, .7)
        self.assertGreater(low, 0)
        noise = self.rows("a", [0, 1, 0, 1]) + self.rows("b", [1, 0, 1, 0])
        middle, low, high = run.compare(noise, "a", "b", "credit")
        self.assertEqual(middle, 0)
        self.assertLess(low, 0)
        self.assertGreater(high, 0)

    def test_records_count_equally(self):
        rows = (self.rows("a", [0]) + self.rows("b", [1])
                + self.rows("a", [0] * 9, "q") + self.rows("b", [0] * 9, "q"))
        self.assertEqual(run.compare(rows, "a", "b", "credit")[0], .5)


if __name__ == "__main__":
    unittest.main()
