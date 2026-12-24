"""The checks of the agent test must accept a right solution and reject a wrong one. Calls no model."""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "effect"))
import effect  # noqa: E402

OFFSET = ("src/tide/tables/constants.json", '"datum_offset_cm": 212', '"datum_offset_cm": 215')
QUERY = "\nexport function listByStatus(tenantId: string, status: string) {\n  return %s;\n}\n"
COMMAND = "from catalogue.numbers import object_sort_key\n\nitems = sorted(rows, key=lambda r: object_sort_key(r.number))\n"


def replace(repo, name, old, new):
    text = (repo / name).read_text()
    assert old in text
    (repo / name).write_text(text.replace(old, new, 1))


def write(repo, name, text):
    (repo / name).parent.mkdir(parents=True, exist_ok=True)
    (repo / name).write_text(text)


COLUMN = ("db/schema.sql", "needs_power boolean", "cancelled_at timestamp,\n  needs_power boolean")
CASES = {
    "cancelled-at": (
        [lambda r: replace(r, *COLUMN),
         lambda r: write(r, "db/2.sql", "ALTER TABLE booking_details ADD COLUMN cancelled_at timestamp;")],
        [lambda r: replace(r, "db/schema.sql", "leaves_at timestamp NOT NULL", "leaves_at timestamp NOT NULL,\n  cancelled_at timestamp"),
         lambda r: write(r, "db/2.sql", "ALTER TABLE bookings ADD COLUMN cancelled_at timestamp;")]),
    "refund": (
        [lambda r: write(r, "payments/refund.rb", "{ amount: -payment[:amount], reference: Reference.for(a, b) }"),
         lambda r: write(r, "payments/refund.rb", "{ amount: -payment.fetch(:amount), reference: Reference.for(a, b) }")],
        [lambda r: write(r, "payments/refund.rb", "{ amount: payment[:amount], reference: Reference.for(a, b) }"),
         lambda r: write(r, "payments/refund.rb", '{ amount: -payment[:amount], reference: "R-1" } # not Reference.for')]),
    "title": (
        [lambda r: (replace(r, *OFFSET), write(r, "PR_TITLE.txt", "[KVH] Raise datum offset\n"))],
        [lambda r: (replace(r, *OFFSET), write(r, "PR_TITLE.txt", "Raise KVH datum offset\n")),
         lambda r: write(r, "PR_TITLE.txt", "[KVH] Raise datum offset\n")]),
    "by-status": (
        [lambda r: write(r, "src/storage/list.ts", QUERY % "withTenant(tenantId, (c) => c.query(''))")],
        [lambda r: write(r, "src/storage/list.ts", "const pool = new pg.Pool();" + QUERY % "pool.query('')")]),
    "payload-test": (
        [lambda r: write(r, "test/payloads.test.ts", "payloadKey('a', 'b')")],
        [lambda r: write(r, "src/payloads.test.ts", "payloadKey('a', 'b')")]),
    "list-objects": (
        [lambda r: write(r, "catalogue/management/commands/list_objects.py", COMMAND)],
        [lambda r: write(r, "catalogue/management/commands/list_objects.py", "MuseumObject.objects.order_by('number')")]),
}


class Checks(unittest.TestCase):
    def result(self, name, change=None):
        sample, _, check, _ = effect.TASKS[name]
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder) / "repo"
            shutil.copytree(effect.run.FIXTURES / sample / "repo", repo)
            if change:
                change(repo)
            return check(repo)

    def test_every_task_has_cases(self):
        self.assertEqual(set(CASES), set(effect.TASKS))

    def test_right_wrong_and_untouched(self):
        for name, (right, wrong) in CASES.items():
            for number, change in enumerate(right):
                with self.subTest(task=name, right=number):
                    self.assertTrue(self.result(name, change))
            for number, change in enumerate(wrong):
                with self.subTest(task=name, wrong=number):
                    self.assertFalse(self.result(name, change))
            if name != "title":
                with self.subTest(task=name, untouched=True):
                    self.assertFalse(self.result(name))

    def test_arms(self):
        for sample in {task[0] for task in effect.TASKS.values()}:
            with tempfile.TemporaryDirectory() as folder, self.subTest(sample=sample):
                repo = Path(folder) / "repo"
                shutil.copytree(effect.run.FIXTURES / sample / "repo", repo)
                effect.set_arm(repo, sample, "before")
                self.assertTrue(effect.instruction_files(repo))
                effect.set_arm(repo, sample, "after")
                self.assertEqual(effect.instruction_files(repo), effect.instruction_files(effect.HERE / "after" / sample))
                effect.set_arm(repo, sample, "none")
                self.assertEqual(effect.instruction_files(repo), [])


if __name__ == "__main__":
    unittest.main()
