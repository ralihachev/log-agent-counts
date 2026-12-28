import json
from pathlib import Path
import subprocess
import sys
import unittest

from log_agents import summarize

HERE = Path(__file__).parent
SAMPLE = (HERE / 'example.txt').read_bytes()
ROW = SAMPLE.splitlines()[0]


class TestCounts(unittest.TestCase):
    def test_denominator(self):
        data = summarize(SAMPLE.splitlines() + [b'malformed'])
        self.assertEqual(data, dict(parsed=8, skipped=1, ai=1, search=1, other=1,
                                   unknown=4, missing=1, recognized=3, recognized_percent=37.5))

    def test_no_parseable_lines(self):
        self.assertIsNone(summarize([])['recognized_percent'])
        self.assertEqual(summarize([b'not combined', ROW + b' "trailing"'])['skipped'], 2)

    def test_request_referrer_do_not_count(self):
        row = ROW.replace(b'GET /', b'GET /GPTBot?q=\\"test\\"').replace(b'"-"', b'"https://example.com/Googlebot"')
        self.assertEqual(summarize([row])['unknown'], 1)

    def test_boundaries_and_precedence(self):
        rows = [ROW.replace(b'Mozilla/5.0', ua) for ua in
                [b'notgptbot', b'PERPLEXITYBOT/1.0 Googlebot', b'curl/8 bingbot/2.0', b'', b'\xff']]
        totals = summarize(rows)
        self.assertEqual((totals['ai'], totals['search'], totals['missing'], totals['unknown']), (1, 1, 1, 2))

    def test_stdin_does_not_echo(self):
        raw = ROW.replace(b'- - -', b'192.0.2.1 - -').replace(b'GET /', b'GET /?secret=do-not-log')
        run = subprocess.run([sys.executable, str(HERE / 'log_agents.py'), '--json'],
                             input=raw + b'\nprivate line', capture_output=True, check=True)
        for word in (b'192.0.2.1', b'do-not-log', b'Mozilla', b'private line'):
            self.assertNotIn(word, run.stdout + run.stderr)
        self.assertEqual(json.loads(run.stdout)['skipped'], 1)

    def test_file_and_pipe_agree(self):
        cmd = [sys.executable, str(HERE / 'log_agents.py'), '--json']
        file_run = subprocess.run(cmd + [str(HERE / 'example.txt')], capture_output=True, check=True)
        pipe_run = subprocess.run(cmd + ['-'], input=SAMPLE, capture_output=True, check=True)
        self.assertEqual(file_run.stdout, pipe_run.stdout)
        self.assertEqual(json.loads(file_run.stdout)['recognized_percent'], 37.5)

    def test_empty_input_is_distinct_from_zero_matches(self):
        cmd = [sys.executable, str(HERE / 'log_agents.py'), '--json']
        empty = subprocess.run(cmd, input=b'', capture_output=True)
        self.assertEqual(empty.returncode, 1)
        self.assertIsNone(json.loads(empty.stdout)['recognized_percent'])
        valid = subprocess.run(cmd, input=ROW, capture_output=True, check=True)
        self.assertEqual(json.loads(valid.stdout)['recognized_percent'], 0)

    def test_read_error(self):
        cmd = [sys.executable, str(HERE / 'log_agents.py'), str(HERE)]
        run = subprocess.run(cmd, capture_output=True)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, b'')
        self.assertNotIn(str(HERE).encode(), run.stderr)


if __name__ == '__main__':
    unittest.main()
