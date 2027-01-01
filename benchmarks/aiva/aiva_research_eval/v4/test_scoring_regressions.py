import unittest
import research_eval as ev


class ResearchScoringRegressions(unittest.TestCase):
    def test_speed_conversion_requires_correct_value_and_source(self):
        evidence = 'speed is 299,792,458 metres per second'
        self.assertEqual(ev.supported_unit_conversions('about 186,282 miles per second', evidence), {'186282'})
        self.assertEqual(ev.supported_unit_conversions('about 186,283 miles per second', 'no speed supplied'), set())
        self.assertEqual(ev.supported_unit_conversions('about 186,000 miles per second', evidence), set())

    def test_failed_fetch_and_limit_are_reported(self):
        scn = ev.SCENARIOS[0]
        sess = ev.Session(ev.FixtureBackend(scn))
        sess.act('fetch', {'url': 'https://example.com/unavailable'})
        result = ev.score_scenario(scn, sess, '(step limit reached without finish)')
        self.assertEqual(result['completion_status'], 'step_limit')
        self.assertEqual((result['fetch_attempts'], result['fetch_failures']), (1, 1))

    def test_fixture_fragment_preserves_query_and_document(self):
        scenario = ev.SCENARIOS[0]
        backend = ev.FixtureBackend(scenario)
        url = scenario['good_urls'][0]
        self.assertIsNotNone(backend.fetch(url + '#details'))
        self.assertIsNone(backend.fetch(url + '?different=1'))
