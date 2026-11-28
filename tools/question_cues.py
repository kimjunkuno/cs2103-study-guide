"""Checks that guard the question bank against common MCQ/MRQ test-taking cues.

A cue is anything that lets someone pick the key without knowing the topic:
the longest or most elaborate option, hedged wording ("can", "usually") that
only the key uses, absolute wording ("always", "never") that only distractors
use, "all/none of the above", options that repeat the stem's wording, and MRQs
where almost every option is correct. Option order is shuffled on the page,
so position is not checked.

Per-question rules make the build fail for the question that breaks them.
Bank-wide limits keep each cue near what chance would give, so the fix for one
cue (such as making every key short) cannot become a new cue.
"""
import re
import statistics
from collections import Counter

# Per-question limits.
LENGTH_RATIO = 1.2          # key may be at most 20% longer than the longest distractor...
LENGTH_SLACK = 4            # ...plus a few characters, for very short options.
CLAUSE_MARGIN = 2           # key may not have 2+ more clauses than every distractor.

# Bank-wide limits (MCQ chance level for a unique extreme among four is about 25%).
MAX_KEY_LONGEST = 0.30      # key is the single longest option
MAX_KEY_SHORTEST = 0.30     # key is the single shortest option (the opposite cue)
MAX_KEY_MOST_CLAUSES = 0.30
MAX_STEM_ECHO = 0.35        # key alone repeats the most stem words
MAX_WORD_RATE_GAP = 0.06    # hedge/absolute word rate, keys versus distractors
MAX_MRQ_ALL_BUT_ONE = 0.60  # MRQs whose only wrong option is a single one
MAX_MRQ_KEYS_LONGER = 0.30  # every key longer than every distractor
MRQ_LENGTH_BAND = (0.85, 1.15)  # median of mean key length / mean distractor length
MAX_MRQ_SAME_KEY_COUNT = 0.75  # MRQs with the same option count sharing one number of keys

HEDGES = re.compile(r'\b(?:can|may|might|could|usually|often|generally|typically|sometimes|tends?|likely|helps?|it depends)\b', re.I)
ABSOLUTES = re.compile(r"\b(?:always|never|only|must|every|cannot|can't|impossible|guarantee[sd]?|completely|entirely|none|nothing|no one)\b", re.I)
CLAUSES = re.compile(r'[,;:—]|\b(?:and|but|while|because|so|which|whereas|although|unless|since)\b', re.I)
ABOVE = re.compile(r'\b(?:all|none|both|neither) of (?:the )?(?:above|these|those|options|others)\b|\b[A-E] (?:and|or) [A-E]\b', re.I)
STOP = set('''the a an of to in is are and or for on by with which what that this be it as its from at not does do
 when how why who than then into only should would will can may each their they there these those your you about
 following statement statements correct true best describes describe course select apply'''.split())


def length(text):
    return len(text.replace('`', ''))


def clauses(text):
    return len(CLAUSES.findall(text.replace('`', '')))


def words(text):
    return {w for w in re.findall(r'[a-z][a-z-]{3,}', text.lower()) if w not in STOP}


def _split(question):
    keys = [o['text'] for o in question['options'] if o['correct']]
    wrong = [o['text'] for o in question['options'] if not o['correct']]
    return keys, wrong


def question_cues(question):
    """Return the cue problems found in one question, as short messages."""
    problems = []
    keys, wrong = _split(question)
    for option in question['options']:
        if ABOVE.search(option['text']):
            problems.append(f'option {option["key"]} refers to other options')
    if not wrong:
        problems.append('every option is correct, so "select all" always wins')
        return problems
    if question['type'] == 'MCQ':
        key = keys[0]
        longest = max(length(text) for text in wrong)
        if length(key) > LENGTH_RATIO * longest + LENGTH_SLACK:
            problems.append(f'key is {length(key)} characters, much longer than the longest distractor ({longest})')
        if clauses(key) >= max(clauses(text) for text in wrong) + CLAUSE_MARGIN:
            problems.append('key has clearly more clauses than any distractor')
        if HEDGES.search(key) and not any(HEDGES.search(text) for text in wrong):
            problems.append(f'only the key is hedged ("{HEDGES.search(key).group(0)}")')
        if not ABSOLUTES.search(key) and sum(bool(ABSOLUTES.search(text)) for text in wrong) >= 2:
            problems.append('absolute words ("always", "never", "only"...) appear only in distractors')
    else:
        if min(length(text) for text in keys) > LENGTH_RATIO * max(length(text) for text in wrong) + LENGTH_SLACK:
            problems.append('every key is much longer than every distractor')
        if all(ABSOLUTES.search(text) for text in wrong) and not any(ABSOLUTES.search(text) for text in keys):
            problems.append('absolute words mark every distractor and no key')
    return problems


def bank_metrics(questions):
    """Return bank-wide cue rates as {name: value}."""
    mcq = [q for q in questions if q['type'] == 'MCQ']
    mrq = [q for q in questions if q['type'] == 'MRQ']
    longest = shortest = most_clauses = echo = echo_base = 0
    for q in mcq:
        keys, wrong = _split(q)
        key = keys[0]
        lk, lw = length(key), [length(text) for text in wrong]
        longest += lk > max(lw)
        shortest += lk < min(lw)
        most_clauses += clauses(key) > max(clauses(text) for text in wrong)
        stem = words(q['stem'])
        overlap = [len(words(o['text']) & stem) for o in q['options']]
        if max(overlap):
            echo_base += 1
            best = overlap[[o['correct'] for o in q['options']].index(True)]
            echo += best == max(overlap) and overlap.count(best) == 1
    options = [o for q in questions for o in q['options']]
    keys = [o['text'] for o in options if o['correct']]
    wrong = [o['text'] for o in options if not o['correct']]
    rate = lambda pattern, texts: sum(bool(pattern.search(t)) for t in texts) / len(texts)
    all_but_one = sum(sum(not o['correct'] for o in q['options']) == 1 for q in mrq)
    keys_longer = 0
    ratios = []
    for q in mrq:
        k, w = _split(q)
        if not w:
            continue
        keys_longer += min(length(t) for t in k) > max(length(t) for t in w)
        ratios.append(statistics.mean(length(t) for t in k) / statistics.mean(length(t) for t in w))
    return {
        'mcq_key_longest': longest / len(mcq),
        'mcq_key_shortest': shortest / len(mcq),
        'mcq_key_most_clauses': most_clauses / len(mcq),
        'mcq_stem_echo': echo / max(echo_base, 1),
        'hedge_gap': rate(HEDGES, keys) - rate(HEDGES, wrong),
        'absolute_gap': rate(ABSOLUTES, wrong) - rate(ABSOLUTES, keys),
        'mrq_all_but_one': all_but_one / len(mrq),
        'mrq_keys_longer': keys_longer / len(mrq),
        'mrq_length_ratio': statistics.median(ratios) if ratios else 1.0,
    }


def mrq_key_counts(questions):
    """Return {number of options: Counter of number of correct options} for MRQs."""
    counts = {}
    for q in questions:
        if q['type'] == 'MRQ':
            counts.setdefault(len(q['options']), Counter())[sum(o['correct'] for o in q['options'])] += 1
    return counts


def bank_cues(questions):
    """Return bank-wide cue problems as messages."""
    m = bank_metrics(questions)
    limits = [
        ('mcq_key_longest', MAX_KEY_LONGEST, 'MCQ keys are the single longest option'),
        ('mcq_key_shortest', MAX_KEY_SHORTEST, 'MCQ keys are the single shortest option'),
        ('mcq_key_most_clauses', MAX_KEY_MOST_CLAUSES, 'MCQ keys have the most clauses'),
        ('mcq_stem_echo', MAX_STEM_ECHO, 'MCQ keys alone repeat the most stem words'),
        ('hedge_gap', MAX_WORD_RATE_GAP, 'hedged words are commoner in keys than distractors'),
        ('absolute_gap', MAX_WORD_RATE_GAP, 'absolute words are commoner in distractors than keys'),
        ('mrq_all_but_one', MAX_MRQ_ALL_BUT_ONE, 'MRQs have exactly one wrong option'),
        ('mrq_keys_longer', MAX_MRQ_KEYS_LONGER, 'MRQs have every key longer than every distractor'),
    ]
    problems = [f'{label} in {m[name]:.0%} of cases (limit {limit:.0%})' for name, limit, label in limits if m[name] > limit]
    for options, counts in mrq_key_counts(questions).items():
        total = sum(counts.values())
        keys, most = counts.most_common(1)[0]
        if total >= 10 and most / total > MAX_MRQ_SAME_KEY_COUNT:
            problems.append(f'{most / total:.0%} of {options}-option MRQs have exactly {keys} correct options (limit {MAX_MRQ_SAME_KEY_COUNT:.0%})')
    low, high = MRQ_LENGTH_BAND
    if not low <= m['mrq_length_ratio'] <= high:
        problems.append(f'MRQ keys average {m["mrq_length_ratio"]:.2f}x the length of distractors (allowed {low}-{high})')
    return problems
