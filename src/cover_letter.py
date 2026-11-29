"""Job-specific letters assembled from confirmed claims with exact provenance."""
from tailoring import evidence_plan, first_person, join_terms


def draft_letter(facts, preferences, card):
    if card.get('decision') not in ('recommended', 'stretch') or (card.get('eligibility') or {}).get('status') != 'eligible':
        raise ValueError('Application letters require an eligible recommended/stretch job.')
    plan = evidence_plan(facts, card)
    selected = plan['selected_claims']
    focus = plan['supported_focus'][:2]
    supported_skills = list(dict.fromkeys(skill for item in selected for skill in item['skills']))
    subject = join_terms(focus or supported_skills[:3])
    opening = f"For the {card['title']} position at {card['company']}, "
    opening += (f'my most relevant experience is in {subject}.' if subject else 'I would like to discuss the experience described in my attached resume.')
    job_context = next((item for item in plan['job']['evidence']
                        if set(item['focus']) & set(focus)), None)
    if job_context and len(job_context['quote']) <= 350:
        opening += ' Your posting describes the work as “' + job_context['quote'].rstrip('.!?') + '”.'
    paragraphs = [opening]
    provenance = []
    previous_source = None
    used_quotes = {job_context['quote']} if job_context else set()
    for item in selected:
        section, index = item['section'], item['entry']
        entry = facts[section][index]
        same_role = previous_source == (section, index) and section == 'experience'
        context = ('In the same role, ' if same_role else
                   f"In my role as {entry['title']} at {entry['company']}, " if section == 'experience'
                   else f"For my {entry['name']} project, ")
        claim, bullet_index = item['claim'], item['bullet']
        sentence = first_person(claim)
        if sentence == claim:
            sentence = 'my work included the following: “' + claim.rstrip('.!?') + '”.'
        paragraph = context + sentence
        # Put the ad's actual request next to its supporting example. Never use
        # internal checking language in the applicant's letter.
        relevant = [e for e in plan['job']['evidence'] if e['quote'] not in used_quotes
                    and e['kind'] == 'responsibility' and set(e['focus']) & set(item['focus'])
                    and len(e['quote']) <= 250]
        if relevant and previous_source is not None:
            quote = max(relevant, key=lambda e: len(set(e['focus']) & set(item['focus'])))['quote']
            paragraph = 'You also ask for “' + quote.rstrip('.!?') + '”. ' + paragraph
            used_quotes.add(quote)
        paragraphs.append(paragraph)
        previous_source = (section, index)
        provenance.append({'paragraph': len(paragraphs) - 1, 'section': section,
                           'entry': index, 'bullet': bullet_index, 'claim': claim,
                           'adaptation': 'grammatical subject only; source action and tense retained',
                           'job_evidence': [e for e in plan['job']['evidence'] if set(e['focus']) & set(item['focus'])]})
    gaps = card.get('missing_required_skills') or []
    if gaps:
        paragraphs.append('The examples above are the experience I can substantiate. I am not claiming experience with ' + join_terms(gaps) + '.')
    route = 'remote' if card.get('path') == 'worldwide' else 'relocation'
    right = (preferences.get('work_right') or {}).get(route)
    if right:
        paragraphs.append(right)
    # A closing points back to a concrete example instead of claiming enthusiasm
    # or cultural alignment that has never been confirmed by the person.
    last = selected[-1] if selected else None
    if last:
        entry = facts[last['section']][last['entry']]
        example = entry.get('name') or ('my work at ' + entry['company'])
        paragraphs.append('I would be glad to walk you through ' + example + ', including the implementation details relevant to ' +
                          (join_terms(focus) if focus else 'this role') + '. Thank you for considering my application.')
    else:
        paragraphs.append('Thank you for reviewing my application. I would be glad to discuss the experience in my attached resume.')
    return {'name': facts['name'], 'email': facts['email'], 'phone': facts.get('phone') or '',
            'location': facts.get('location') or '', 'company': card['company'], 'role': card['title'],
            'job_url': card.get('url'), 'salutation': 'Dear Hiring Team,', 'paragraphs': paragraphs,
            'closing': 'Kind regards,', 'provenance': provenance, 'tailoring': plan,
            'method': 'job priorities connected to confirmed source actions; grammatical subject adaptation only'}


def letter_findings(letter, facts, preferences, card):
    try:
        expected = draft_letter(facts, preferences, card)
    except ValueError as exc:
        return [{'severity': 'eligibility', 'quote': str(exc), 'action': 'verify the job before drafting'}]
    if letter != expected:
        return [{'severity': 'factual', 'quote': 'cover letter provenance or wording changed',
                 'action': 'regenerate from confirmed facts; free-form edits require separate factual review'}]
    return []


def letter_text(letter):
    contact = ' | '.join(str(letter[key]) for key in ('email', 'phone', 'location') if letter.get(key))
    return '\n\n'.join([letter['name'], contact,
                         f"Application for {letter['role']} at {letter['company']}",
                         letter['salutation'], *letter['paragraphs'],
                         letter['closing'] + '\n' + letter['name']]) + '\n'
