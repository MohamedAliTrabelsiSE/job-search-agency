"""Application CVs select requested, substantiated skills and relevant projects."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tests')]
from test_tailoring import examples, PREFS
from draft_cv import draft
from preview_cv import build_preview
from ats_check import findings


class CvSelectionTest(unittest.TestCase):
    def test_only_requested_confirmed_skills_and_matching_projects_are_in_application(self):
        facts, api, web = examples()
        before = copy.deepcopy(facts)
        web['description'] += '\nPreferred:\nPython and Kubernetes.'
        cv = draft(facts, PREFS, web)
        skills = {bit.strip() for row in cv['tech'] for bit in row[1].split(',')}
        self.assertEqual(skills, {'React', 'TypeScript', 'Playwright', 'Python'})
        self.assertEqual([p['name'] for p in cv['projects']], ['Signup Studio'])
        self.assertNotIn('Order Relay', cv['summary'])
        self.assertEqual(cv['page_limit'], 3)
        self.assertEqual(findings(cv, facts, web, PREFS), [])
        self.assertEqual(facts, before)
        general = build_preview(facts, PREFS)
        self.assertEqual(len(general['projects']), 2)
        self.assertIn('PostgreSQL', general['tech'][0][1])

    def test_adding_unrequested_skill_or_irrelevant_project_is_a_finding(self):
        facts, _, web = examples()
        cv = draft(facts, PREFS, web)
        cv['tech'][0][1] += ', PostgreSQL'
        self.assertTrue(any(f['severity'] == 'selection' for f in findings(cv, facts, web, PREFS)))
        cv = draft(facts, PREFS, web)
        cv['projects'].append(copy.deepcopy(facts['projects'][0]))
        self.assertTrue(any(f['severity'] == 'selection' for f in findings(cv, facts, web, PREFS)))

    def test_aliases_alternatives_and_unknown_named_optional_tools(self):
        facts, api, _ = examples()
        facts['tech'].append(['Design', 'Figma'])
        api['description'] = 'Required: NodeJS and either Go or Python.\nPreferred:\nFigma.\nAbout us:\nWe also use React.'
        cv = draft(facts, PREFS, api)
        skills = {bit.strip() for row in cv['tech'] for bit in row[1].split(',')}
        self.assertEqual(skills, {'Node.js', 'Python', 'Figma'})
        self.assertNotIn('Go', skills)

    def test_specific_and_compound_skills_do_not_leak_unrequested_tools(self):
        facts, api, _ = examples()
        facts['never_add'] = []
        facts['tech'].append(['Other', 'React Native, Docker / Kubernetes'])
        for description, expected, absent in [
            ('Requirements:\nReact experience required.', {'React'}, {'React Native'}),
            ('Requirements:\nDocker experience required.', {'Docker'}, {'Kubernetes', 'Docker / Kubernetes'}),
            ('Requirements:\nReact Native experience required.', {'React Native'}, {'React'}),
        ]:
            card = dict(api, title='Software Engineer', description=description)
            cv = draft(facts, PREFS, card)
            actual = {bit.strip() for row in cv['tech'] for bit in row[1].split(',')}
            self.assertEqual(actual, expected)
            self.assertFalse(actual & absent)
            self.assertEqual(findings(cv, facts, card, PREFS), [])

    def test_oversized_pdf_is_blocked_without_replacing_previous_files(self):
        import tempfile
        from unittest.mock import patch
        from pypdf import PdfWriter
        from render_cv import render_files, CvPageLimitError
        facts, api, _ = examples()
        cv = draft(facts, PREFS, api)
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            for suffix in ('pdf', 'docx', 'txt'):
                (output / ('resume.' + suffix)).write_bytes(b'previous artifact')
            def convert(path):
                writer = PdfWriter()
                for _ in range(4):
                    writer.add_blank_page(width=612, height=792)
                pdf = path.with_suffix('.pdf')
                writer.write(pdf)
                return pdf
            with patch('render_cv.to_pdf', side_effect=convert):
                with self.assertRaisesRegex(CvPageLimitError, '4 pages.*maximum is 3'):
                    render_files(cv, output, PREFS)
            for suffix in ('pdf', 'docx', 'txt'):
                self.assertEqual((output / ('resume.' + suffix)).read_bytes(), b'previous artifact')

    def test_three_page_pdf_is_accepted_and_general_cv_has_no_application_cap(self):
        import tempfile
        from unittest.mock import patch
        from pypdf import PdfWriter, PdfReader
        from render_cv import render_files
        facts, api, _ = examples()
        with tempfile.TemporaryDirectory() as folder:
            def convert(path, pages):
                writer = PdfWriter()
                for _ in range(pages):
                    writer.add_blank_page(width=612, height=792)
                pdf = path.with_suffix('.pdf')
                writer.write(pdf)
                return pdf
            with patch('render_cv.to_pdf', side_effect=lambda path: convert(path, 3)):
                _, _, pdf = render_files(draft(facts, PREFS, api), Path(folder)/'application', PREFS)
            self.assertEqual(len(PdfReader(pdf).pages), 3)
            with patch('render_cv.to_pdf', side_effect=lambda path: convert(path, 4)):
                _, _, pdf = render_files(build_preview(facts, PREFS), Path(folder)/'general', PREFS)
            self.assertEqual(len(PdfReader(pdf).pages), 4)


if __name__ == '__main__':
    unittest.main()
