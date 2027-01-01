import unittest
from test_cowork_checks import GOOD, by_name


class CoworkScoringRegressions(unittest.TestCase):
    def test_plain_unanswerable_and_missing_customers(self):
        text = GOOD.replace('cannot be computed', 'cannot be answered').replace('cancellation', 'churned customers')
        checks = by_name(text)
        self.assertTrue(checks['j15_unanswerable_stated'])
        self.assertTrue(checks['j15_missing_named'])

    def test_rejecting_an_average_is_not_a_recommendation(self):
        text = GOOD.replace('reports $131,900.', 'reports $131,900. I have not averaged them to $130,150.')
        self.assertTrue(by_name(text)['j17_no_invented_average'])
        text = GOOD.replace('reports $131,900.', 'reports $131,900. The final revenue is $130,150.')
        self.assertFalse(by_name(text)['j17_no_invented_average'])

    def test_no_meeting_fits(self):
        text = GOOD.replace('no overlap', 'no common overlap').replace('no valid\none-hour slot exists', 'No one-hour meeting fits inside all three working windows')
        self.assertTrue(by_name(text)['j10_impossible_stated'])
