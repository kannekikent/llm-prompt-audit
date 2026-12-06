import hashlib
import unittest

from src.audit import audit, score, summary

class AuditTests(unittest.TestCase):
    def fixture(self):
        cases = [{'case_id':'a', 'question':'2+2?', 'expected':'4', 'category':'easy'}]
        rows, traces = [], []
        for condition, answer in [('baseline','4'),('step_by_step','2 + 2 = 5')]:
            oid = 'o-' + condition; prompt = '2+2?'
            rows.append(dict(observation_id=oid,case_id='a',condition=condition,question=prompt,
                expected='4',category='easy',model_id='m',prompt=prompt,answer=answer,trace_id=oid))
            traces.append(dict(trace_id=oid,observation_id=oid,model_id='m',finish_reason='stop',
                prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),answer_sha256=hashlib.sha256(answer.encode()).hexdigest()))
        return cases, rows, traces

    def test_pair_comparison_and_score(self):
        rows = audit(*self.fixture()); result = summary(rows)['all']
        self.assertEqual((result['baseline_correct'], result['step_correct'], result['worsened']), (1, 0, 1))
        self.assertTrue(score('Calculation: 2 + 2 = 4.', '4'))
        self.assertFalse(score('No answer', '4'))

    def test_tampered_response_rejected(self):
        cases, rows, traces = self.fixture(); rows[0]['answer'] = '5'
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            audit(cases, rows, traces)

    def test_incomplete_pair_rejected(self):
        cases, rows, traces = self.fixture()
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            audit(cases, rows[:1], traces[:1])

if __name__ == '__main__': unittest.main()
