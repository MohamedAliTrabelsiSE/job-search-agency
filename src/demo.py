"""Run a fictional search in a separate private folder; no network, mail or submissions."""
import argparse
from pathlib import Path
from morning import ROOT, run_workflow
from profile import confirm
from load_config import load_json
from state import write_json


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT/'tmp/demo')
    p.add_argument('--no-render', action='store_true')
    p.add_argument('--scenario', choices=['standard', 'personalization'], default='standard',
                   help='Compare API/reliability and accessible-frontend jobs against the same richer fictional resume')
    args = p.parse_args()
    if args.root.resolve() == ROOT.resolve():
        p.error('Demo must use a separate root; it cannot replace the real profile.')
    data = args.root/'data'
    data.mkdir(parents=True, exist_ok=True)
    scenario = load_json(ROOT/'tests/fixtures/personalization.json') if args.scenario == 'personalization' else None
    for source, dest in [('cv_facts.example.json','cv_facts.json'),('preferences.example.json','preferences.json')]:
        value = scenario['facts' if dest == 'cv_facts.json' else 'preferences'] if scenario else load_json(ROOT/'config'/source)
        target = data/dest
        if target.exists() and load_json(target) != value:
            p.error('Demo root contains another profile. Select a new empty --root.')
        write_json(target, value)
    confirm(args.root, 'Ada Okonkwo')
    result = run_workflow(args.root, (scenario or load_json(ROOT/'tests/fixtures/scout-reports.json'))['reports'],
                          render=not args.no_render, read_mail=False, review_mode='automated')
    return int(result['status'] == 'failed' or bool(result['errors']))


if __name__ == '__main__':
    raise SystemExit(main())
