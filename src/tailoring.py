"""Connect the ad's priorities to specific confirmed evidence, without adding claims."""
import re
from ad_text import structured_text
from evidence import positive_claim_text
from matching import skills_in
from requirements import extract

FOCI = {
    'API development': r'\bREST\b|\bAPIs?\b|API endpoints?',
    'webhook integrations': r'webhooks?',
    'order processing': r'order processing|transactions?',
    'accessible interfaces': r'accessib\w*|keyboard navigation|screen readers?',
    'user onboarding': r'onboarding|registration|sign.?up',
    'automated testing': r'\btests?\b|testing|Playwright|Jest',
    'reliability and retry handling': r'retr(?:y|ies)|idempotenc\w*|duplicate processing|reliab\w*',
    'database development': r'PostgreSQL|database|data model',
    'performance': r'latency|profiling|performance|load times?',
    'developer tooling': r'developer tool|internal tool|CI/CD|continuous integration',
}


def focus_in(text):
    text = positive_claim_text(text)
    found = []
    for name, pattern in FOCI.items():
        match = re.search(pattern, text, re.I)
        if match:
            found.append((match.start(), name))
    return [name for _, name in sorted(found)]


def job_brief(card):
    text = structured_text(card.get('description') or card.get('excerpt') or '')
    requirements = extract(card, skills_in)
    # Keep a source quote for every responsibility used in application wording.
    clauses = [line.strip(' \t-•') for line in re.split(r'\n+|(?<=[.!?])\s+', text)]
    evidence = []
    kind = 'responsibility'
    for line in clauses:
        heading = line.rstrip(':').lower()
        if heading in ('responsibilities', 'what you will do', "what you'll do", 'about the role'):
            kind = 'responsibility'
        elif heading in ('requirements', 'required', 'qualifications'):
            kind = 'required'
        elif heading in ('preferred', 'nice to have', 'nice-to-have', 'bonus'):
            kind = 'preferred'
        elif heading in ('benefits', 'what we offer', 'about us', 'about the company'):
            kind = 'company'
        inline_preferred = re.match(r'preferred\b|nice[- ]to[- ]have\b|bonus\b', line, re.I)
        if kind in ('company', 'preferred') or inline_preferred:
            continue
        if line and (focus_in(line) or skills_in(positive_claim_text(line))):
            evidence.append({'quote': line, 'kind': kind, 'focus': focus_in(line),
                             'skills': sorted(skills_in(positive_claim_text(line)))})
    focus = list(dict.fromkeys(name for item in evidence for name in item['focus']))
    return {'required_skills': sorted(requirements['required']),
            'preferred_skills': sorted(requirements['preferred']),
            'focus': focus, 'evidence': evidence}


def evidence_plan(facts, card):
    brief = job_brief(card)
    required = set(brief['required_skills'])
    target_skills = skills_in(positive_claim_text(card.get('description') or card.get('excerpt') or ''))
    target_focus = set(brief['focus'])
    banned = skills_in(' '.join(facts.get('never_add') or []))
    candidates = []
    for section in ('experience', 'projects'):
        for entry_index, entry in enumerate(facts.get(section) or []):
            for bullet_index, claim in enumerate(entry.get('bullets') or []):
                supported = skills_in(positive_claim_text(claim)) - banned
                focus = set(focus_in(claim)) & target_focus
                matched = supported & target_skills
                if not (focus or matched) or skills_in(claim) & banned:
                    continue
                score = 5 * len(supported & required) + 3 * len(focus) + len(matched)
                candidates.append({'section': section, 'entry': entry_index, 'bullet': bullet_index,
                                   'claim': claim, 'skills': sorted(matched), 'focus': sorted(focus), 'score': score})
    ranked = sorted(candidates, key=lambda item: -item['score'])
    # Generic language overlap must not displace evidence about the actual work.
    topical = [item for item in ranked if item['focus']]
    if topical:
        ranked = topical
    selected, covered_focus, covered_skills = [], set(), set()
    remaining = list(ranked)
    while remaining and len(selected) < 3:
        def value(item):
            return (item['score'] + 8 * len(set(item['focus']) - covered_focus)
                    + 3 * len(set(item['skills']) - covered_skills))
        best = max(remaining, key=value)
        remaining.remove(best)
        novel = (set(best['focus']) - covered_focus) or (set(best['skills']) - covered_skills)
        if selected and (not novel or any(item['claim'] == best['claim'] for item in selected)):
            continue
        selected.append(best)
        covered_focus.update(best['focus'])
        covered_skills.update(best['skills'])
    supported_focus = [name for name in brief['focus'] if name in covered_focus]
    limitations = []
    if len(selected) < 2:
        limitations.append('Fewer than two distinct relevant source claims; the letter needs editorial review and may remain similar across jobs.')
    if not brief['evidence']:
        limitations.append('No specific job priorities could be grounded in the supplied ad.')
    return {'job': brief, 'ranked_claims': ranked, 'selected_claims': selected,
            'supported_focus': supported_focus, 'limitations': limitations,
            'editorial_review': 'editorial review required; factual checks do not establish writing quality'}


def join_terms(values):
    values = list(values)
    return ', '.join(values[:-1]) + ' and ' + values[-1] if len(values) > 1 else (values[0] if values else '')


def first_person(claim):
    """Only add a grammatical subject to an explicit source action; keep its tense."""
    verbs = r'Built|Build|Implemented|Implement|Added|Add|Reduced|Reduce|Designed|Design|Developed|Develop|Created|Create|Maintained|Maintain|Tested|Test|Delivered|Deliver|Improved|Improve|Integrated|Integrate|Automated|Automate|Led|Managed|Supported|Wrote|Deployed'
    match = re.match(r'^(' + verbs + r')\b', claim)
    if match:
        return 'I ' + claim[0].lower() + claim[1:]
    return claim
