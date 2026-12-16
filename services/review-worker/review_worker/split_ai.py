"""AI proposal for the Speaking Test split (16/12/2026): one segment per student, for giáo vụ to check.

Built from the step 0 spike on session 860 (15/12/2026). Children's voices are faint, so the teacher's
script carries the split: each turn opens with "what's your name" (the teacher repeats the name) and
closes with "... amazing job today <name> ... see you next time, bye bye". The teacher is the dominant
voice of each part when diarization works; without it every turn counts.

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


def segments(turns, durations):
    """[{start_part, start_seconds, end_part, end_seconds, heard_name, closed}] in recording order."""
    order = sorted(turns, key=lambda t: (t['part'], t['start']))
    numbers = sorted(durations)
    opens = []
    for i, t in enumerate(order):
        if t['teacher'] and NAME_Q.search(t['text']):
            if opens and t['part'] == order[opens[-1]]['part'] and t['start'] - order[opens[-1]]['start'] < MERGE_SECONDS:
                continue
            opens.append(i)
    out = []
    for k, i in enumerate(opens):
        body = order[i:opens[k + 1] if k + 1 < len(opens) else len(order)]
        first = order[i]
        begin = first['start']
        for t in reversed(order[max(0, i - 3):i]):
            if (t['part'] == first['part'] and begin - t['end'] < GREETING_GAP and OPEN.search(t['text'])
                    and not BYE.search(t['text'])):
                begin = t['start']
        close = next((t for t in body if t['teacher'] and BYE.search(t['text'])
                      and (t['part'] > first['part'] or t['start'] > first['start'] + CLOSE_AFTER)), None)
        last = close or body[-1]
        heard = []
        for t in body[:8]:
            if t['part'] != first['part'] or t['start'] - first['start'] > 20:
                break
            # Without voices the answer often joins the question in one turn: only words after it count.
            heard += _names(t['text'][NAME_Q.search(t['text']).end():] if t is first else t['text'])
        opening = max(set(heard), key=heard.count) if heard else None
        match = CLOSE_NAME.search(close['text']) if close else None
        closing = match.group(1) if match and match.group(1).lower() not in STOP else None
        row = {'start_part': first['part'], 'start_seconds': round(max(0.0, begin - LEAD), 1),
               'end_part': last['part'],
               'end_seconds': round(min(last['end'] + TAIL, durations.get(last['part'], last['end'] + TAIL)), 1),
               'heard_name': _heard(opening, closing), 'closed': bool(close)}
        if out and (out[-1]['end_part'], out[-1]['end_seconds']) > (row['start_part'], row['start_seconds']):
            if out[-1]['end_part'] == row['start_part']:
                row['start_seconds'] = out[-1]['end_seconds']
            else:
                out[-1].update(end_part=row['start_part'], end_seconds=row['start_seconds'])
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
    return {'segments': segments(turns, {n: p['duration'] for n, p in parts.items()}), 'voices': voices}
