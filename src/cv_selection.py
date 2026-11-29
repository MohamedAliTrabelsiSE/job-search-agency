"""Select an application subset without changing the confirmed master profile."""
import re
from evidence import positive_claim_text
from matching import skills_in
from requirements import extract
from tailoring import focus_in, job_brief

PROJECT_LIMIT = 3
PAGE_LIMIT = 3


def precise_skills(text):
    """Keep a specific technology from implicitly supplying its broader alias."""
    return skills_in(text)


def confirmed_inventory(facts):
    banned = facts.get('never_add') or []
    banned_skills = precise_skills(' '.join(banned))
    inventory = []
    for row in facts.get('tech') or []:
        items = row.get('items', '') if isinstance(row, dict) else row[1]
        for raw in str(items).split(','):
            raw = raw.strip()
            recognized = precise_skills(raw)
            # A compound source entry can substantiate separate known tools,
            # but retaining its whole label would leak an unrequested tool.
            entries = sorted(recognized) if len(recognized) > 1 else [raw]
            for bit in entries:
                if (bit and bit.casefold() not in {s.casefold() for s in inventory}
                        and bit.casefold() not in {s.casefold() for s in banned}
                        and not (precise_skills(bit) & banned_skills) and positive_claim_text(raw)):
                    inventory.append(bit)
    return inventory


def selection_for(facts, card):
    application = bool(card.get('title') or card.get('description') or card.get('excerpt'))
    banned = facts.get('never_add') or []
    banned_skills = precise_skills(' '.join(banned))
    inventory = confirmed_inventory(facts)
    if not application:
        return {'scope': 'general', 'skills': inventory, 'project_indices': list(range(len(facts.get('projects') or []))),
                'omitted_skills': [], 'omitted_projects': [], 'page_limit': None}
    requirements = extract(card, skills_in)
    brief = job_brief(card)
    requested = set(requirements['required']) | set(requirements['preferred'])
    for group in requirements['alternatives']:
        requested.update(group['options'])
    quotes = [e['quote'] for e in requirements['evidence']] + [e['quote'] for e in brief['evidence']]
    positive = '\n'.join(positive_claim_text(quote) for quote in quotes)
    requested |= precise_skills(positive)
    requested &= precise_skills(positive + '\n' + str(card.get('title') or ''))

    def mentioned(bit):
        recognized = precise_skills(bit)
        if recognized:
            return bool(recognized & requested)
        # Unrecognized tools/soft skills require an exact phrase in a request,
        # rather than silently treating every inventory entry as requested.
        return bool(re.search(r'(?<!\w)' + re.escape(bit) + r'(?!\w)', positive, re.I))

    skills = [bit for bit in inventory if mentioned(bit)]
    job_focus = set(brief['focus'])
    primary = set(brief['focus'][:2])
    ranked = []
    for index, project in enumerate(facts.get('projects') or []):
        text = positive_claim_text({key: project.get(key) for key in ('name', 'tagline', 'stack', 'bullets')})
        project_focus = set(focus_in(text))
        common_focus = project_focus & job_focus
        common_skills = precise_skills(text) & requested - banned_skills
        literal = sum(bool(re.search(r'(?<!\w)' + re.escape(skill) + r'(?!\w)', text, re.I))
                      for skill in skills if not skills_in(skill))
        if project_focus and job_focus:
            relevant = bool(common_focus & primary) or len(common_focus) >= 2
        else:
            relevant = bool(common_skills or literal)
        if relevant:
            score = 6 * len(common_focus & primary) + 3 * len(common_focus) + len(common_skills) + literal
            ranked.append((score, index))
    ranked.sort(key=lambda item: -item[0])
    selected = [index for _, index in ranked[:PROJECT_LIMIT]]
    return {'scope': 'application', 'skills': skills, 'project_indices': selected,
            'omitted_skills': [bit for bit in inventory if bit not in skills],
            'omitted_projects': [{'index': i, 'name': p['name'], 'reason': 'Outside the strongest relevant project selection'}
                                 for i, p in enumerate(facts.get('projects') or []) if i not in selected],
            'page_limit': PAGE_LIMIT,
            'note': 'Only confirmed requested skills; up to three matching projects; master facts remain unchanged.'}
