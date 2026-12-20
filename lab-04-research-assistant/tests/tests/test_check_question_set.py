"""Exercise the checker against isolated copies of the real fixtures."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

LAB = Path(__file__).resolve().parents[2]


class CheckerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'lab'
        shutil.copytree(LAB, self.root)
        self.path = self.root / 'tests/question-set.json'
        self.lock = self.root / 'tests/golden-subset.lock.json'

    def check(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        return subprocess.run([sys.executable, '-B', str(self.root / 'tests/check_question_set.py'),
                               '--lab-root', str(self.root)], capture_output=True, text=True, env=env)

    def mutate(self, fn, path=None):
        path = path or self.path
        data = json.loads(path.read_text(encoding='utf-8'))
        fn(data)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')

    def assert_fails(self, group):
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('FAIL ' + group, result.stdout)
        self.assertNotIn('Traceback', result.stderr)

    def test_clean(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('SUMMARY: PASS', result.stdout)

    def test_removed_conflict_side(self):
        self.mutate(lambda d: d['questions'][0]['ground_truth']['conflict']['sides'].pop())
        self.assert_fails('conflict_records')

    def test_changed_quote(self):
        self.mutate(lambda d: d['questions'][3]['ground_truth']['supporting_passages'][0].update(quote='wrong'))
        self.assert_fails('passage_locations')

    def test_bad_range(self):
        self.mutate(lambda d: d['questions'][3]['ground_truth']['supporting_passages'][0].update(start_line=100))
        self.assert_fails('passage_locations')

    def test_unknown_source(self):
        self.mutate(lambda d: d['questions'][3]['ground_truth']['supporting_passages'][0].update(source='missing.txt'))
        self.assert_fails('source_references')

    def test_manifest_mismatch(self):
        with (self.root / 'corpus/charter.txt').open('a', encoding='utf-8') as f:
            f.write('changed\n')
        self.assert_fails('corpus_manifest')

    def test_golden_changed(self):
        self.mutate(lambda d: d['questions'][3].update(text='Changed question?'))
        self.assert_fails('golden_lock')

    def test_unlocked(self):
        self.mutate(lambda d: d.update(locked=False), self.lock)
        self.assert_fails('golden_lock')

    def test_not_answerable_with_passages(self):
        self.mutate(lambda d: d['questions'][15]['ground_truth'].update(supporting_passages=[d['questions'][3]['ground_truth']['supporting_passages'][0]]))
        self.assert_fails('ground_truth_rules')

    def test_conflict_one_source(self):
        def change(d):
            sides = d['questions'][0]['ground_truth']['conflict']['sides']
            sides[1].update({k: sides[0][k] for k in ('source', 'start_line', 'end_line', 'quote')})
        self.mutate(change)
        self.assert_fails('conflict_records')

    def test_conflict_resolved(self):
        self.mutate(lambda d: d['questions'][0]['ground_truth']['conflict'].update(status='resolved'))
        self.assert_fails('conflict_records')

    def test_duplicate_ids(self):
        self.mutate(lambda d: d['questions'][1].update(id=d['questions'][0]['id']))
        self.assert_fails('schema')

    def test_malformed_json(self):
        self.path.write_text('{broken', encoding='utf-8')
        self.assert_fails('schema')


if __name__ == '__main__':
    unittest.main()
