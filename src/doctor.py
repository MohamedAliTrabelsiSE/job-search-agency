"""Read-only setup checks. No network, mail, profile confirmation or rendering."""
import argparse
import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def inspect_setup(root=ROOT):
    checks = []

    def add(name, status, message):
        checks.append({'name': name, 'status': status, 'message': message})

    add('python', 'ok' if sys.version_info >= (3, 11) else 'error',
        'Python 3.11+ is required; running ' + sys.version.split()[0] + '.')
    try:
        importlib.import_module('docx')
        importlib.import_module('pypdf')
        dependency_ready = True
        add('dependencies', 'ok', 'python-docx and pypdf import successfully.')
    except (ImportError, OSError):
        dependency_ready = False
        add('dependencies', 'error', 'Install dependencies: python -m pip install -r requirements.txt')

    required = ('templates/professional.docx', 'templates/professional.md',
                'config/cv_facts.example.json', 'config/preferences.example.json',
                'tests/fixtures/scout-reports.json')
    absent = [name for name in required if not (ROOT / name).is_file()]
    add('repository', 'error' if absent else 'ok',
        'Missing repository files: ' + ', '.join(absent) if absent else 'Template and fictional demo files are present.')

    pdf_available = False
    if dependency_ready:
        from render_cv import find_soffice
        if find_soffice():
            pdf_available = True
            add('pdf', 'ok', 'LibreOffice detected. Run the rendered demo to verify conversion and inspect its pages.')
        else:
            # Check registration only; never start Word during diagnostics.
            try:
                if sys.platform != 'win32':
                    raise ImportError
                import winreg
                importlib.import_module('win32com.client')
                with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r'Word.Application\CLSID'):
                    pass
                pdf_available = True
                add('pdf', 'warning', 'Word and pywin32 detected; conversion is unverified. Run the rendered demo.')
            except (ImportError, OSError):
                add('pdf', 'warning', 'No supported PDF converter detected. Install LibreOffice, or on Windows use Microsoft Word with pywin32. The --no-render demo remains available.')
    else:
        add('pdf', 'warning', 'Install python-docx before checking PDF support.')

    from check_ready import missing
    from profile import ready_errors
    if missing(root):
        profile_status = 'missing'
    elif ready_errors(root):
        profile_status = 'needs_review'
    else:
        profile_status = 'confirmed'
    # Do not print facts, names, validation values, or exceptions from private JSON.
    add('profile', 'ok' if profile_status == 'confirmed' else 'warning', {
        'missing': 'Onboarding is incomplete. Follow AGENTS.md with your coding assistant before a real search.',
        'needs_review': 'Profile is invalid, changed or unconfirmed. Review it privately using profile.py show; confirm only after reviewing the exact revision.',
        'confirmed': 'The current profile revision is confirmed.',
    }[profile_status])
    setup_ready = not any(check['status'] == 'error' for check in checks)
    next_steps = []
    if not setup_ready:
        next_steps.append('Resolve the setup errors above, then rerun python src/doctor.py.')
    else:
        next_steps.append('Try fictional data: python src/demo.py --root tmp/first-demo --no-render')
    if profile_status != 'confirmed':
        next_steps.append('Complete or review onboarding privately with your coding assistant: AGENTS.md')
    else:
        next_steps.append('Before searching, follow skills/job-research/SKILL.md for public employer discovery.')
    next_steps.append('For PDFs, run python src/demo.py --root tmp/pdf-demo and follow docs/manual-testing.md; detection is not a conversion or layout check.')
    return {'setup_ready': setup_ready, 'pdf_available': pdf_available,
            'search_ready': setup_ready and profile_status == 'confirmed',
            'profile_status': profile_status, 'checks': checks, 'next_steps': next_steps}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT, help='Profile directory; repository files use this checkout')
    parser.add_argument('--json', action='store_true', help='Print a machine-readable report without private values')
    parser.add_argument('--require-profile', action='store_true', help='Exit 2 unless the profile is confirmed and setup is ready')
    parser.add_argument('--require-pdf', action='store_true', help='Exit 2 unless a supported converter is detected')
    args = parser.parse_args(argv)
    report = inspect_setup(args.root)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print('Job Search Agency setup checks (read-only)')
        for check in report['checks']:
            print(f"[{check['status'].upper()}] {check['name']}: {check['message']}")
        print('\nNext steps:')
        for step in report['next_steps']:
            print('- ' + step)
    blocked = (not report['setup_ready']
               or (args.require_profile and not report['search_ready'])
               or (args.require_pdf and not report['pdf_available']))
    return 2 if blocked else 0


if __name__ == '__main__':
    raise SystemExit(main())
