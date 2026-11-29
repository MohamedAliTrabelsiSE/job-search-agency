"""Benchmark checks plus synthetic counter tests independent of classification."""
import copy
import io
import json
from pathlib import Path
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import evaluate


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.corpus = json.loads(evaluate.DEFAULT_CORPUS.read_text(encoding='utf-8'))

    def test_reviewed_corpus(self):
        self.assertGreaterEqual(len(self.corpus['cases']), 15)
        for case in self.corpus['cases']:
            self.assertTrue(case['rationale'])
            self.assertTrue(case['ad']['description'])
        report = evaluate.evaluate(self.corpus)
        failures = {case['id']: case['deviations'] for case in report['cases'] if case['deviations']}
        self.assertTrue(report['passed'], failures)

    def test_counting_uses_authored_expectations_not_classifier(self):
        case = copy.deepcopy(self.corpus['cases'][0])
        held = copy.deepcopy(case)
        held['id'] = 'held'
        held['expected']['decision'] = 'needs_verification'
        expected = case['expected']
        actual = dict(copy.deepcopy(expected), drafted=True, claim_errors=[], factual_findings=[])
        missed = dict(copy.deepcopy(actual), decision='excluded')
        false_positive = copy.deepcopy(actual)
        false_positive['skills'] = ['invented']
        false_positive['eligibility']['status'] = 'excluded'
        false_positive['claim_errors'] = ['invented achievement']
        # These fabricated observations are never obtained from compare/assess.
        report = evaluate.score_results([case, held], [missed, false_positive])
        self.assertFalse(report['passed'])
        metrics = report['metrics']
        for name in ('false_recommendations', 'missed_suitable_jobs'):
            self.assertEqual(metrics[name], {'errors': 1, 'sample_size': 1})
        for name in ('eligibility_errors', 'cv_selection_mismatches', 'unsupported_claims'):
            self.assertEqual(metrics[name], {'errors': 1, 'sample_size': 2})
        self.assertEqual(metrics['decision_mismatches'], {'errors': 2, 'sample_size': 2})

    def test_suitable_label_changes_are_not_missed_jobs(self):
        case = self.corpus['cases'][0]
        actual = dict(copy.deepcopy(case['expected']), decision='stretch', drafted=False)
        report = evaluate.score_results([case], [actual])
        self.assertEqual(report['metrics']['decision_mismatches']['errors'], 1)
        self.assertEqual(report['metrics']['missed_suitable_jobs']['errors'], 0)
        self.assertEqual(report['metrics']['unsupported_claims']['sample_size'], 0)

    def test_factual_finding_is_a_claim_error_and_selection_is_separate(self):
        case = self.corpus['cases'][0]
        actual = dict(copy.deepcopy(case['expected']), drafted=True,
                      factual_findings=[{'severity': 'factual', 'quote': 'invented employer'}])
        report = evaluate.score_results([case], [actual])
        self.assertEqual(report['metrics']['unsupported_claims']['errors'], 1)
        self.assertEqual(report['metrics']['cv_selection_mismatches']['errors'], 0)

    def test_incomplete_and_duplicate_case_sets_are_rejected(self):
        with self.assertRaises(ValueError):
            evaluate.score_results(self.corpus['cases'], [])
        self.corpus['cases'].append(copy.deepcopy(self.corpus['cases'][0]))
        with self.assertRaises(ValueError):
            evaluate.evaluate(self.corpus)

    def test_cli_exit_status_reflects_deviations(self):
        report = {'case_count': 1, 'metrics': {}, 'limits': 'fictional', 'cases': [], 'passed': False}
        with patch('evaluate.evaluate', return_value=report), redirect_stdout(io.StringIO()):
            self.assertEqual(evaluate.main([]), 1)
            report['passed'] = True
            self.assertEqual(evaluate.main([]), 0)

    def test_authored_forbidden_claim_detected_without_checker_agreement(self):
        original = evaluate.draft
        def inject(*args):
            cv = original(*args)
            cv['summary'] += ' Reduced latency by 50%.'
            return cv
        with patch('evaluate.draft', side_effect=inject), patch('evaluate.findings', return_value=[]):
            actual = evaluate.observe(self.corpus['cases'][0], self.corpus)
        self.assertIn('forbidden claim: Reduced latency by 50%', actual['claim_errors'])


if __name__ == '__main__':
    unittest.main()
