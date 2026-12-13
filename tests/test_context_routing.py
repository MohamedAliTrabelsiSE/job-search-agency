"""Keep deferred instructions reachable without dropping the application workflow."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ContextRoutingTest(unittest.TestCase):
    def test_each_workflow_stage_has_a_required_existing_reference(self):
        router = (ROOT/'AGENTS.md').read_text(encoding='utf-8')
        self.assertIn('mandatory instructions', router)
        for name in ('onboarding', 'search', 'documents', 'applications', 'development'):
            path = f'docs/workflows/{name}.md'
            with self.subTest(stage=name):
                self.assertIn(path, router)
                self.assertTrue((ROOT/path).is_file())

    def test_deferred_stages_retain_their_quality_and_confirmation_gates(self):
        required = {
            'onboarding': ('wait for', 'confirmation', 'src/profile.py confirm',
                           'changed profile', 'src/preview_cv.py'),
            'search': ('skills/job-research/SKILL.md', 'needs_verification',
                       'Unknown eligibility', 'preserves the complete ad', 'unreviewed'),
            'documents': ('prompts/rank.md', 'prompts/writer.md', 'prompts/ats.md',
                          'cover-letter', 'independently reviews', 'three pages',
                          'Inspect rendered pages', 'cv_selection.json'),
            'applications': ('approves the specific card', 'no sender',
                             'observed employer evidence'),
            'development': ('docs/manual-testing.md', 'manual acceptance',
                            'reduced-motion', 'docs/visuals.md'),
        }
        for stage, clauses in required.items():
            text = (ROOT/f'docs/workflows/{stage}.md').read_text(encoding='utf-8')
            for clause in clauses:
                with self.subTest(stage=stage, clause=clause):
                    self.assertIn(clause, text)

    def test_host_entry_points_use_the_same_workflow(self):
        for path in ('CLAUDE.md', '.cursor/rules/harness.mdc'):
            text = (ROOT/path).read_text(encoding='utf-8')
            with self.subTest(host=path):
                self.assertIn('AGENTS.md', text)
                self.assertIn('stage references', text)
                self.assertNotIn('Every ad that shares words', text)

    def test_savings_preserve_questions_and_full_independent_agent_inputs(self):
        router = (ROOT/'AGENTS.md').read_text(encoding='utf-8')
        for clause in ('Reuse confirmed, unchanged', 'confirmation again',
                       'Silence', 'complete original facts, preferences, ad',
                       'tailored CV and cover letter', 'independent Marco review',
                       'PDF text and page inspection'):
            self.assertIn(clause, router)
        paths = ('AGENTS.md', 'CLAUDE.md', '.cursor/rules/harness.mdc')
        words = sum(len((ROOT/p).read_text(encoding='utf-8').split()) for p in paths)
        self.assertLessEqual(words, 600, 'Keep always-loaded rules small; defer stage detail.')

    def test_referenced_repo_skills_prompts_and_tools_exist(self):
        for path in (ROOT/'docs/workflows').glob('*.md'):
            text = path.read_text(encoding='utf-8')
            for target in re.findall(r'`((?:skills|prompts|src|docs)/[^`\s]+\.(?:md|py))`', text):
                with self.subTest(file=path.name, target=target):
                    self.assertTrue((ROOT/target).is_file())


if __name__ == '__main__':
    unittest.main()
