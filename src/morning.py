"""Run an evidence-based search; record results and stop before any submission."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from ats_check import findings, revise
from check_ready import ensure_ready
from draft_cv import draft
from load_config import load_json
from merge import merge_cards
from rank import rank_cards
from render_cv import render_files, render_cover_letter_files, CvPageLimitError
from cv_selection import selection_for
from cover_letter import draft_letter, letter_findings, letter_text
from scout import run_scouts
from source_health import coverage
from state import Store, job_key, write_json
from verification import assess_with_records, load_records
from places import scouts_for
from handoff import build_handoff, verification_tasks

ROOT = Path(__file__).resolve().parents[1]


def slug(text):
    value = ''.join(c.lower() if c.isalnum() else '-' for c in text)
    return '-'.join(part for part in value.split('-') if part)[:48] or 'role'


def run_workflow(root=ROOT, reports=None, render=True, read_mail=True, review_mode='automated'):
    if review_mode not in ('automated','team'):
        raise ValueError('Review mode must be automated or team.')
    root = Path(root).resolve()
    ensure_ready(root)
    facts = load_json(root/'data/cv_facts.json')
    prefs = load_json(root/'data/preferences.json')
    store = Store(root/'data')
    run_id, run_dir = store.start_run()
    summary = {'run_id':run_id, 'status':'running', 'folders':[], 'errors':[], 'nothing_submitted':True, 'rendering_requested':render,
               'review_mode':review_mode, 'pending_team_reviews':0, 'team_packets':[]}
    kept, skipped, reviews = [], [], []
    try:
        employer_evidence = load_records(root/'data/employer-evidence.json')
        print('Ida reading the mail.' if read_mail else 'Ida skipped: isolated run; inbox not read.', flush=True)
        if read_mail:
            # Inbox has its own credential check. Isolated roots must not touch the real mailbox.
            if root.resolve() != ROOT.resolve():
                raise ValueError('Inbox access is available only for the repository root.')
            code = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT/'src/inbox.py'), '--out', str(run_dir/'inbox.json')]).returncode
            if code:
                raise RuntimeError('Inbox step failed.')
        else:
            write_json(run_dir/'inbox.json', {'skipped':'disabled for this run','messages':[]})
        if reports is None:
            reports = run_scouts(prefs, run_dir, root/'data/roles.json',root/'data/employer-discovery.json')
        reports = [report for report in reports if report.get('scout','worldwide') in scouts_for(prefs)]
        paths = []
        for report in reports:
            name = report.get('scout', 'worldwide')
            if name not in scouts_for(prefs):
                continue
            report = dict(report)
            kind = 'worldwide' if name == 'worldwide' else 'relocation'
            report['candidates'] = [dict(card, path=kind, eligibility=assess_with_records(card, prefs, kind, employer_evidence))
                                    for card in report.get('candidates', [])]
            path = run_dir/f'scout-{name}.json'
            if path in paths:
                raise ValueError('Duplicate scout report: ' + name)
            write_json(path, dict(report, run_id=run_id))
            paths.append(path)
        health = [source for report in reports for source in report.get('sources', [])]
        store.record_sources(health)
        summary['coverage'] = coverage(health)
        summary['market_discovery']=[r.get('market_discovery',{'mode':'fixture','exhaustive':False}) for r in reports]
        summary['coverage']['limited'] |= any(report.get('errors') or report.get('greenhouse_descriptions_skipped') for report in reports)
        write_json(run_dir/'source-health.json', {'coverage':summary['coverage'],'sources':health})
        if not summary['coverage']['healthy']:
            raise RuntimeError('All configured sources failed; this is not a no-jobs result.')
        print('Sami pooling jobs from this run only.', flush=True)
        roles_path = root/'data/roles.json'
        roles = load_json(roles_path) if roles_path.exists() else {}
        cards = merge_cards(paths, roles)
        cards = [card for card in cards if not (store.application(card) or {}).get('status') in ('submitted','duplicate_blocked')]
        write_json(run_dir/'pool.json', {'cards':cards,'count':len(cards)})
        print('Python ranking technical fit and gaps; Theo AI assessment has not run.', flush=True)
        kept, skipped = rank_cards(cards, facts, prefs.get('matching_policy'))
        for card in kept:
            card['verification_tasks'] = verification_tasks(card, prefs)
        for path in paths:
            for excluded in load_json(path).get('candidates', []):
                if excluded.get('eligibility', {}).get('status') == 'excluded':
                    skipped.append(dict(excluded, decision='excluded', why='; '.join(excluded['eligibility']['reasons'])))
        write_json(run_dir/'shortlist.json', {'cards':kept,'skipped':skipped,'count':len(kept)})
        summary['shortlisted'] = len(kept)
        summary['needs_verification'] = [card for card in kept if card['decision'] == 'needs_verification']
        reviews = []
        for card in kept:
            if card['decision'] == 'needs_verification':
                continue
            import hashlib
            suffix = hashlib.sha256(job_key(card).encode()).hexdigest()[:8]
            base = root/'outbox'/run_id
            label = slug(card['company'])[:20]+'-'+slug(card['title'])[:24]
            budget = 220 - len(str(base)) - 1 - len(suffix) - 1
            if budget < 8:
                raise ValueError('Output root is too long for portable resume paths; select a shorter --root.')
            folder = base/(label[:budget]+'-'+suffix)
            folder.mkdir(parents=True, exist_ok=True)
            write_json(folder/'card.json', card)
            if review_mode == 'team':
                from team import prepare
                print(f"Preparing AI team packet for {card['company']} / {card['title']}; actual agents must run in the host.", flush=True)
                prepare(root, folder)
                check = load_json(folder/'ats.json')
                reviews.append({'card':card,'first':[],'remaining':[],'folder':str(folder),
                                'checks':check['checks'],'ai_review':check['ai_review'],
                                'writing_review':{'status':'AI team has not run', 'limitations':[]}})
                summary['pending_team_reviews'] += 1
                summary['team_packets'].append(str(folder/'packet.json'))
                continue
            print(f"Python baseline drafting {card['company']} / {card['title']}; no independent AI reviewer.", flush=True)
            cv = draft(facts, prefs, card)
            write_json(folder/'cv_selection.json', selection_for(facts, card))
            cv_first = findings(cv, facts, card, prefs)
            letter = draft_letter(facts, prefs, card)
            write_json(folder/'writing_brief.json', letter['tailoring'])
            letter_first = letter_findings(letter, facts, prefs, card)
            first = cv_first + letter_first
            if cv_first:
                cv = revise(cv, cv_first, facts, prefs, card)
            if letter_first:
                letter = draft_letter(facts, prefs, card)
            cv_remaining = findings(cv, facts, card, prefs)
            letter_remaining = letter_findings(letter, facts, prefs, card)
            remaining = cv_remaining + letter_remaining
            write_json(folder/'cv.json', cv)
            write_json(folder/'cover_letter.json', letter)
            check = {'verdict':'block' if remaining else 'pass', 'findings':remaining,
                     'first_pass_findings':first, 'revision_count':int(bool(first)),
                     'checks':{'facts':'blocked' if cv_remaining else 'checked', 'pdf':'not_checked', 'page_limit':'not_checked',
                               'cover_letter_facts':'blocked' if letter_remaining else 'checked', 'cover_letter_pdf':'not_checked'},
                     'job_fit_gaps':card['missing_required_skills'], 'eligibility':card.get('eligibility')}
            check['writing_review'] = {'status':'editorial review required',
                                       'limitations':letter['tailoring']['limitations'],
                                       'note':'Factual checks do not certify natural wording or meaningful personalization.'}
            check['ai_review'] = {'status':'not_run', 'mode':'automated'}
            check['job_fit']={key:card.get(key) for key in ('decision','decision_reasons','one_of_requirements','missing_essential_expertise','experience_gap_years','unresolved_requirements')}
            reviews.append({'card':card,'first':first,'remaining':remaining,'folder':str(folder),
                            'checks':check['checks'], 'writing_review':check['writing_review'], 'ai_review':check['ai_review']})
            if not remaining:
                phase = 'pdf'
                try:
                    if render:
                        render_files(cv, folder, prefs)
                        check['checks']['pdf'] = 'rendered; visual review still required'
                        check['checks']['page_limit'] = 'checked: at most 3 pages'
                        phase = 'cover_letter_pdf'
                        render_cover_letter_files(letter, folder)
                        check['checks']['cover_letter_pdf'] = 'rendered; visual review still required'
                    else:
                        (folder/'cover_letter.txt').write_text(letter_text(letter), encoding='utf-8')
                    summary['folders'].append(str(folder))
                except Exception as exc:
                    check['checks'][phase] = 'failed'
                    if isinstance(exc, CvPageLimitError):
                        check['checks']['page_limit'] = 'exceeded; application CV blocked'
                    summary['errors'].append({'job':job_key(card),'document':phase,'error':str(exc)})
            else:
                summary['errors'].append({'job':job_key(card),'error':'Resume blocked by factual findings.'})
            write_json(folder/'ats.json', check)
        summary['status'] = ('awaiting_team' if summary['pending_team_reviews'] else
                             'partial' if summary['errors'] or summary['coverage']['limited'] else 'complete')
        write_json(run_dir/'reviews.json', reviews)
        (run_dir/'thread.md').write_text(build_handoff(summary, kept, skipped, reviews, reports), encoding='utf-8')
        # Publish pointers only after processing; old successful runs remain intact.
        write_json(root/'data/latest-run.json', {'run_id':run_id,'folder':str(run_dir),'status':summary['status']})
    except Exception as exc:
        summary['status'] = 'failed'
        summary['errors'].append({'error':str(exc)})
        (run_dir/'thread.md').write_text(build_handoff(summary, kept, skipped, reviews, reports or []), encoding='utf-8')
    write_json(run_dir/'summary.json', summary)
    store.finish_run(run_id, summary['status'], summary)
    console = dict(summary, needs_verification=len(summary.get('needs_verification',[])), run_folder=str(run_dir))
    print(json.dumps(console, ensure_ascii=False, indent=2), flush=True)
    return summary


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT)
    p.add_argument('--fixture', type=Path, help='Use fictional scout reports without network')
    p.add_argument('--no-render', action='store_true', help='Exercise decisions/facts without generating PDFs')
    p.add_argument('--skip-inbox', action='store_true')
    p.add_argument('--review-mode', choices=['team','automated'], default='team',
                   help='Team exports packets and waits for real host-run agents; automated is an explicitly unreviewed Python baseline')
    args = p.parse_args()
    reports = load_json(args.fixture)['reports'] if args.fixture else None
    result = run_workflow(args.root, reports, not args.no_render, not (args.skip_inbox or args.fixture), args.review_mode)
    return 1 if result['status'] == 'failed' else 0


if __name__ == '__main__':
    raise SystemExit(main())
