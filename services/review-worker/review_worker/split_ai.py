"""AI proposal for the Speaking Test split (16/12/2026): one segment per student, for giáo vụ to check.

Built from the step 0 spike on session 860 (15/12/2026). Children's voices are faint, so the teacher's
script carries the split: each turn opens with "what's your name" (the teacher repeats the name) and
closes with "... amazing job today <name> ... see you next time, bye bye". The name question is found on the
word stream whoever speaks it (diarization of faint children is not reliable enough to filter it: on session 860
it would drop a student); the closing must come from the teacher, the dominant voice of each part, when
diarization works.

Input: Whisper words and speaker turns per part. Output: time marks and heard names only, never
transcript text (children's speech stays on the worker and goes with the job).
"""
import re

from .students import build_turns

NAME_Q = re.compile(r"\b(what'?s|what is) your name\b", re.I)
OPEN = re.compile(r"\bnext (one|student|person|please)?\b|\bwho'?s next\b|\bcome (in|up|here)\b|\byour turn\b|"
                  r"\bhello\b|\bhi\b|\bgood (morning|afternoon|evening)\b", re.I)
BYE = re.compile(r"\b(bye|see you next time)\b", re.I)
CLOSE_NAME = re.compile(r"(?:amazing|great|good) job(?: today)?,? ([a-z]+)", re.I)
STOP = {'okay', 'ok', 'good', 'alright', 'hi', 'hello', 'how', 'what', 'your', 'name', 'my', 'is', 'you', 'are',
        'welcome', 'the', 'today', 'teacher', 'nice', 'so', 'yes', 'right', 'hold', 'on', 'job', 'amazing', 'did',
        'see', 'next', 'time', 'bye', 'test', 'to', 'have', 'it', 'we', 'going', 'end', 'here', 'and', 'a', 'an',
        'i', 'am', "i'm", 'old', 'they', 'again', 'listen', 'this', 'one', 'church', 'say', 'eve', 'mom', 'years',
        'year', 'sound', 'fine', 'letter', 'later', 'can', 'hear', 'smile', 'five', 'six', 'seven', 'there', 'for',
        'me', 'read', 'great', 'well', 'done', 'please', 'sit', 'down', 'thank', 'thanks', 'come', 'good'}
MERGE_SECONDS = 45     # a second "what's your name" this soon belongs to the same student
CLOSE_AFTER = 60       # a "bye" sooner than this after the opening is a greeting, not the end
GREETING_GAP = 12      # a greeting this close before the name question is part of the same turn
LEAD, TAIL = 2.0, 1.0  # seconds kept before the opening and after the closing
MIN_SECONDS = 5
ASK_GAP = 15          # "what's" ... "your name" may be split by a pause this long


def mark_teacher(turns):
    """The dominant voice of each part is the teacher; with no voices at all every turn counts."""
    for number in {t['part'] for t in turns}:
        part = [t for t in turns if t['part'] == number]
        talk = {}
        for t in part:
            if t['voice'] is not None:
                talk[t['voice']] = talk.get(t['voice'], 0) + t['end'] - t['start']
        teacher = max(talk, key=talk.get) if talk else None
        for t in part:
            t['teacher'] = teacher is None or t['voice'] == teacher
    return turns


def _names(text):
    return [w for w in re.findall(r"[A-Za-z]+", text) if w.lower() not in STOP and len(w) > 2]


def _heard(opening, closing):
    names = []
    for name in (closing, opening):
        if name and name.lower() not in (n.lower() for n in names):
            names.append(name.capitalize())
    return ' / '.join(names)


def _tokens(parts):
    """{part: [(start, end, word)]}: Whisper words, or the words of a segment spread evenly over it."""
    out = {}
    for number, part in parts.items():
        words = []
        for seg in part['segments']:
            if seg.get('words'):
                words += [(w0, w1, w) for w0, w1, w in seg['words']]
            else:
                pieces = seg['text'].split()
                step = (seg['end'] - seg['start']) / max(1, len(pieces))
                words += [(seg['start'] + k * step, seg['start'] + (k + 1) * step, w) for k, w in enumerate(pieces)]
        out[number] = [(w0, w1, re.sub(r"[^a-z']", '', w.lower().replace('\u2019', "'")), w)
                       for w0, w1, w in sorted(words)]
    return out


def openings(tokens):
    """[(part, time, names heard)]: every "(what's / what is) your name", even when Whisper splits it over
    several turns ("what's" ... 10 s ... "your name") or glues it to the previous goodbye."""
    found = []
    for number in sorted(tokens):
        words = tokens[number]
        for i in range(1, len(words)):
            if words[i][2] != 'name' or words[i - 1][2] != 'your':
                continue
            at = words[i - 1][0]
            for j in (i - 2, i - 3):
                if j >= 0 and words[j][2] in ("what's", 'whats', 'what') and at - words[j][0] <= ASK_GAP:
                    at = words[j][0]
                    break
            if found and found[-1][0] == number and at - found[-1][1] < MERGE_SECONDS:
                continue
            heard = [w for t0, _t1, _n, w in words[i + 1:i + 12] if t0 - words[i][1] <= 20]
            found.append((number, at, _names(' '.join(heard))))
    return found


def segments(turns, durations, tokens):
    """[{start_part, start_seconds, end_part, end_seconds, heard_name, closed}] in recording order."""
    order = sorted(turns, key=lambda t: (t['part'], t['start']))
    numbers = sorted(durations)
    opens = openings(tokens)
    out = []
    for k, (part, at, heard) in enumerate(opens):
        nxt = opens[k + 1] if k + 1 < len(opens) else None
        limit = (nxt[0], nxt[1] - LEAD) if nxt else (numbers[-1], durations[numbers[-1]])
        body = [t for t in order if (part, at) <= (t['part'], t['start']) < limit]
        begin = at
        for t in order:
            if (t['part'] == part and begin - t['end'] < GREETING_GAP and t['start'] < begin
                    and OPEN.search(t['text']) and not BYE.search(t['text'])):
                begin = t['start']
        before = [t for t in order if t['part'] == part and t['start'] < at <= t['end']]   # glued to a goodbye
        close = next((t for t in body if t['teacher'] and BYE.search(t['text'])
                      and (t['part'] > part or t['start'] > at + CLOSE_AFTER)), None)
        last = close or (body[-1] if body else (before[0] if before else None))
        if last is None:
            continue
        end = (last['part'], last['end'] + TAIL)
        end = min(end, limit, (last['part'], durations.get(last['part'], end[1])))
        match = CLOSE_NAME.search(close['text']) if close else None
        closing = match.group(1) if match and match.group(1).lower() not in STOP else None
        opening = max(set(heard), key=heard.count) if heard else None
        row = {'start_part': part, 'start_seconds': round(max(0.0, begin - LEAD), 1),
               'end_part': end[0], 'end_seconds': round(end[1], 1),
               'heard_name': _heard(opening, closing), 'closed': bool(close)}
        if out and (out[-1]['end_part'], out[-1]['end_seconds']) > (row['start_part'], row['start_seconds']):
            row['start_part'], row['start_seconds'] = out[-1]['end_part'], out[-1]['end_seconds']
        if _length(row, numbers, durations) >= MIN_SECONDS:
            out.append(row)
    return out


def _length(row, numbers, durations):
    if row['start_part'] == row['end_part']:
        return row['end_seconds'] - row['start_seconds']
    middle = numbers[numbers.index(row['start_part']):numbers.index(row['end_part'])]
    return sum(durations[n] for n in middle) - row['start_seconds'] + row['end_seconds']


def propose(parts, speakers):
    """parts: {number: {'duration', 'segments' (Whisper, with words)}}; speakers: {number: [[start, end, voice]]}
    or an error/None per part. Returns {'segments': [...], 'voices': bool}."""
    voices = all(isinstance(speakers.get(n), list) for n in parts)
    turns = build_turns(parts, {n: speakers[n] if voices else [] for n in parts}) or []
    mark_teacher(turns)
    durations = {n: p['duration'] for n, p in parts.items()}
    return {'segments': segments(turns, durations, _tokens(parts)), 'voices': voices}
