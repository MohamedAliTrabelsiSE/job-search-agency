"""Employer discovery consumes public search evidence, not a fixed token list."""
import sys
import unittest
import json
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from employers import discover_employers, merge_sources,load_discovery


class EmployerTest(unittest.TestCase):
    def test_queries_expand_skills_and_each_selected_country_independently(self):
        from employers import query_plan, queries
        facts = {'tech': [['Languages', 'TypeScript, Python, Go']], 'never_add': ['Go']}
        prefs = {'interest': 'both', 'current_country': 'Tunisia', 'places': ['Germany', 'France']}
        plan = query_plan(facts, prefs)
        remote = [item for item in plan if item['scouts'] == ['worldwide']]
        self.assertTrue(any('TypeScript' in item['query'] and 'Python' not in item['query'] for item in remote))
        self.assertTrue(any('Python' in item['query'] and 'TypeScript' not in item['query'] for item in remote))
        self.assertTrue(any('Tunisia' in item['query'] for item in remote))
        self.assertTrue(any(item['scouts'] == ['dach'] and 'Germany' in item['query'] for item in plan))
        self.assertTrue(any(item['scouts'] == ['relocation'] and 'France' in item['query'] for item in plan))
        self.assertTrue(any('sponsorship' not in item['query'] for item in plan if item['scouts'] == ['relocation']))
        self.assertEqual(queries(facts, prefs), [item['query'] for item in plan])
        self.assertEqual(len(queries(facts, prefs)), len(set(queries(facts, prefs))))

    def test_selected_country_outside_regional_groups_still_has_scout_plan(self):
        from places import scouts_for
        from scout import scout_plan
        prefs = {'interest': 'relocate', 'places': ['France', 'Spain']}
        self.assertEqual(scouts_for(prefs), ['relocation'])
        plan = scout_plan(prefs)
        self.assertEqual(len(plan), 1)
        self.assertTrue(plan[0][1].exists())
        self.assertEqual(plan[0][2].name, 'rules.relocation.yaml')

    def test_wider_relocation_search_reaches_assessment_for_selected_country(self):
        from scout import run_scouts
        from unittest.mock import patch
        from contextlib import redirect_stdout
        import io
        prefs = {'interest': 'relocate', 'places': ['France'], 'needs_visa_sponsorship': True}
        job = {'platform': 'ashby', 'company': 'fictional-france', 'title': 'Backend Engineer',
               'url': 'https://example.com/france', 'location': 'Paris, France',
               'description': 'Required: TypeScript. We offer visa sponsorship.'}
        with tempfile.TemporaryDirectory() as folder:
            with patch('discover.board_jobs', return_value=[job]), redirect_stdout(io.StringIO()):
                reports = run_scouts(prefs, Path(folder), discovery_path=Path(folder)/'missing.json')
            self.assertEqual(reports[0]['scout'], 'relocation')
            self.assertEqual(reports[0]['count'], 1)
            self.assertEqual(reports[0]['candidates'][0]['eligibility']['status'], 'eligible')
            self.assertEqual(reports[0]['market_discovery']['mode'], 'seed_only')
    def test_missing_invalid_and_expired_evidence_are_explicitly_seed_only(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'discovery.json'
            self.assertEqual(load_discovery(p)['market_discovery']['mode'],'seed_only')
            p.write_text('not json')
            self.assertEqual(load_discovery(p)['market_discovery']['mode'],'seed_only')
            p.write_text(json.dumps({'verified_at':'2020-01-01T00:00:00+00:00','boards':[], 'market_discovery':{'mode':'expanded'}}))
            self.assertEqual(load_discovery(p)['market_discovery']['mode'],'seed_only')
    def test_outside_employer_is_verified_and_duplicates_collapse(self):
        data={'queries':['fictional search'], 'results':[
            {'url':'https://jobs.ashbyhq.com/new-employer/job-one','query':'fictional search'},
            {'url':'https://jobs.ashbyhq.com/new-employer/job-two','query':'fictional search'},
            {'url':'https://jobs.ashbyhq.com.evil.example/fake/job'},
        ]}
        calls=[]
        def reader(platform,company):
            calls.append((platform,company)); return [{'title':'Backend Engineer'}]
        result=discover_employers(data,reader)
        self.assertEqual(calls,[('ashby','new-employer')])
        self.assertEqual(len(result['boards']),1)
        self.assertTrue(result['rejected'])
        sources=merge_sources({'ashby':['seed']},result['boards'],'worldwide')
        self.assertEqual(sources['ashby'],['new-employer','seed'])
        self.assertFalse(result['market_discovery']['exhaustive'])

    def test_failed_board_is_not_admitted(self):
        def fail(*args): raise OSError('fixture unavailable')
        result=discover_employers({'results':[{'url':'https://jobs.lever.co/new-company/1'}]},fail)
        self.assertEqual(result['boards'],[])
        self.assertTrue(result['rejected'])


if __name__=='__main__': unittest.main()
