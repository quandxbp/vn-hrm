"""Worker output must pass the real Odoo validator (custom-addons/edu_session_review/models/report.py)."""
import importlib.util
import json
import sys
import tempfile
import types
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

odoo = types.ModuleType('odoo')
exceptions = types.ModuleType('odoo.exceptions')
exceptions.UserError = type('UserError', (Exception,), {})
odoo.exceptions = exceptions
sys.modules.setdefault('odoo', odoo)
sys.modules.setdefault('odoo.exceptions', exceptions)
spec = importlib.util.spec_from_file_location('report', ROOT / 'custom-addons/edu_session_review/models/report.py')
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)

from review_worker import synth  # noqa: E402
from review_worker.roster import Matcher  # noqa: E402
from review_worker.store import Conflict, Store  # noqa: E402

ROSTER = [{'key': 'student_11', 'label': 'NGUYỄN AN', 'aliases': ['NGUYỄN AN', 'An Nguyen']},
          {'key': 'student_12', 'label': 'TRẦN BÌNH', 'aliases': ['TRẦN BÌNH']},
          {'key': 'student_13', 'label': 'LÊ CHI', 'aliases': ['LÊ CHI']}]


def segs(start, end, step=20, text='Repeat after me: I usually go to school by bus.'):
    return [{'start': t, 'end': min(t + step - 2, end), 'text': text} for t in range(start, end, step)]


def frames(duration, names_at):
    """names_at(t) -> visible tile names at second t."""
    return {'interval': 10, 'frames': [{'t': t, 'brightness': 90.0, 'change': 1.0, 'text': ' '.join(names_at(t))}
                                       for t in range(0, int(duration), 10)]}


def build(parts, visuals, llm_out, labels_fn):
    matcher = Matcher(ROSTER)
    seg_by_part = {}
    for n, p in parts.items():
        rows = synth.windows(n, p, visuals.get(n), 60, matcher)
        labels = {w['id']: labels_fn(n, w) for w in rows}
        seg_by_part[n] = synth.teaching_segments(rows, labels)
    students = synth.student_observations(ROSTER, parts, visuals, matcher, 10)
    evidence = synth.Evidence(parts, 60)
    total = sum(p['duration'] for p in parts.values())
    speech = sum(s['end'] - s['start'] for p in parts.values() for s in p['segments'])
    return synth.assemble(llm_out, evidence, parts, seg_by_part, students, speech / total, True)


GOOD = {'summary': 'Buổi học luyện mẫu câu về phương tiện đi học.', 'sufficient_data': True, 'quality_note': '',
        'interaction_level': 'good', 'interaction_comment': 'Học sinh được gọi trả lời nhiều lượt.',
        'lesson_content': [{'comment': 'Mẫu câu "I usually go to school by ..."', 'evidence': ['S1.3', 'W1.2']}],
        'strengths': [{'comment': 'Làm mẫu rõ trước khi cho học sinh lặp lại.', 'evidence': ['S1.4']}],
        'improvements': [{'comment': 'Nên cho học sinh tự đặt câu.', 'evidence': ['S2.1', 'X9.9']}],
        'timing_note': 'Bắt đầu dạy sau phần chào hỏi.',
        'rubric': {k: {'score': 2.04, 'reason': 'Có căn cứ.', 'evidence': ['S1.5']}
                   for k in ('content', 'instruction', 'interaction', 'management')}}


class Contract(unittest.TestCase):
    def two_parts(self):
        parts = {1: {'duration': 1500.4, 'segments': segs(0, 1500)}, 2: {'duration': 1200.0, 'segments': segs(0, 1200)}}
        # student_11 and 12 visible from the start; 13 joins at 05:00 of part 1 after the list was readable.
        visuals = {1: frames(1500.4, lambda t: ['NGUYỄN AN', 'TRẦN BÌNH'] + (['LÊ CHI'] if t >= 300 else [])),
                   2: frames(1200, lambda t: ['NGUYỄN AN', 'TRẦN BÌNH', 'LÊ CHI'])}
        return parts, visuals

    def labels(self, n, w):
        return 'greeting' if n == 1 and w['k'] < 2 else 'teaching'

    def validate(self, data, parts):
        # edu_review_shadow strips the optional 'highlights' key before the Odoo validator.
        durations = {n: p['duration'] for n, p in parts.items()}
        data = {k: v for k, v in data.items() if k != 'highlights'}
        return report.validate_report(data, durations, require_v2=True, require_students=True,
                                      roster=ROSTER, planned_minutes=60)

    def test_highlight_ids_become_exact_clips_within_teaching_time(self):
        parts, visuals = self.two_parts()          # 20 s segments; part 1 teaching from 02:00
        picks = [{'start_id': 'S1.30', 'end_id': 'S1.38', 'reason': 'Hỏi đáp qua lại [student_11].'},
                 {'start_id': 'S1.40', 'end_id': 'S1.70', 'reason': 'Quá dài, cắt còn 5 phút.'},
                 {'start_id': 'S2.5', 'end_id': 'S2.5', 'reason': 'Một câu, nới thêm.'}]
        data = build(parts, visuals, dict(GOOD, highlights=picks), self.labels)
        clips = data['highlights']
        self.assertEqual(clips[0], {'part': 1, 'start': '09:58', 'end': '13:00', 'reason': 'Hỏi đáp qua lại học sinh.'})
        self.assertEqual((clips[1]['start'], clips[1]['end']), ('13:18', '18:20'))   # cut at a sentence end <= 5 min
        self.assertEqual(len(clips), 2)                                                # limit 2
        one = synth.highlight_clips(picks[2:], parts, {2: [(0, 1200)]})
        self.assertEqual((one[0]['start'], one[0]['end']), ('01:38', '03:20'))         # extended to ~90 s
        self.validate(data, parts)

    def test_bad_highlights_are_dropped(self):
        parts, visuals = self.two_parts()
        teaching = {1: [(120, 1500)], 2: [(0, 1200)]}
        bad = [{'start_id': 'S1.1', 'end_id': 'S1.5', 'reason': 'greeting'},      # before teaching starts
               {'start_id': 'S1.50', 'end_id': 'S2.3', 'reason': 'two parts'},
               {'start_id': 'S1.60', 'end_id': 'S1.50', 'reason': 'reversed'},
               {'start_id': 'S9.1', 'end_id': 'W1.2', 'reason': 'unknown'}, 'x']
        self.assertEqual(synth.highlight_clips(bad, parts, teaching), [])
        overlap = [{'start_id': 'S1.30', 'end_id': 'S1.38', 'reason': 'a'}, {'start_id': 'S1.35', 'end_id': 'S1.45', 'reason': 'b'}]
        self.assertEqual(len(synth.highlight_clips(overlap, parts, teaching)), 1)
        silent = build({1: {'duration': 1800.0, 'segments': segs(0, 60)}}, {1: frames(1800, lambda t: [])},
                       dict(GOOD, highlights=overlap[:1]), lambda n, w: 'no_data')
        self.assertEqual(silent['highlights'], [])                                    # insufficient data: none

    def test_full_report_passes_odoo_validator(self):
        parts, visuals = self.two_parts()
        data = build(parts, visuals, GOOD, self.labels)
        values = self.validate(data, parts)
        self.assertTrue(values['score_available'])
        self.assertEqual(values['score_total'], 8.0)
        self.assertEqual(values['teaching_started_at'], 'Phần 1 · 02:00')
        self.assertIn('Vào trễ', values['student_report'])          # LÊ CHI joined 03:00 after teaching start
        self.assertNotIn('X9.9', str(data))                         # unknown evidence id dropped
        self.assertNotIn('student_', data['summary'])

    def test_timestamps_never_exceed_floor_of_duration(self):
        parts, visuals = self.two_parts()
        data = build(parts, visuals, GOOD, lambda n, w: 'teaching')
        last = data['parts'][0]['teaching_segments'][-1]['end']
        self.assertLessEqual(report.timestamp(last), 1500)
        self.validate(data, parts)

    def test_silent_video_is_insufficient_with_null_scores(self):
        parts = {1: {'duration': 1800.0, 'segments': segs(0, 60)}}
        visuals = {1: frames(1800, lambda t: [])}
        data = build(parts, visuals, GOOD, lambda n, w: 'no_data')
        values = self.validate(data, parts)
        self.assertFalse(data['sufficient_data'])
        self.assertFalse(values['score_available'])
        self.assertEqual(data['interaction_level'], 'insufficient')

    def test_unreadable_screen_never_claims_absence(self):
        parts, _ = self.two_parts()
        visuals = {1: frames(1500.4, lambda t: []), 2: frames(1200, lambda t: [])}
        data = build(parts, visuals, GOOD, self.labels)
        self.assertTrue(all(s['attendance'] == 'uncertain' for s in data['student_observations']))
        values = self.validate(data, parts)
        self.assertNotIn('CẢNH BÁO: Chưa thấy', values['student_report'])

    def test_absence_needs_every_part_readable(self):
        parts, _ = self.two_parts()
        visuals = {1: frames(1500.4, lambda t: ['NGUYỄN AN', 'TRẦN BÌNH']), 2: frames(1200, lambda t: ['NGUYỄN AN'])}
        data = build(parts, visuals, GOOD, self.labels)
        chi = next(s for s in data['student_observations'] if s['student_key'] == 'student_13')
        self.assertEqual(chi['attendance'], 'not_observed')
        self.assertIn('CẢNH BÁO: Chưa thấy', self.validate(data, parts)['student_report'])

    def test_missing_llm_output_still_valid_and_insufficient(self):
        parts, visuals = self.two_parts()
        data = build(parts, visuals, {}, self.labels)
        self.assertFalse(data['sufficient_data'])
        self.validate(data, parts)

    def test_silent_gap_between_teaching_is_kept(self):
        parts = {1: {'duration': 600.0, 'segments': segs(0, 180) + segs(300, 600)}}
        matcher = Matcher(ROSTER)
        rows = synth.windows(1, parts[1], None, 60, matcher)
        labels = {w['id']: ('teaching' if w['speech'] else 'no_data') for w in rows}
        self.assertEqual(len(synth.teaching_segments(rows, labels)), 1)


class Regressions(unittest.TestCase):
    """Failures seen on the first real benchmark (session 42, 2026-11-22)."""

    def test_repeated_setup_labels_inside_lesson_count_as_teaching(self):
        parts = {1: {'duration': 1805.5, 'segments': segs(20, 1800)}}
        matcher = Matcher(ROSTER)
        rows = synth.windows(1, parts[1], None, 60, matcher)
        labels = {1: {w['id']: ('greeting' if w['k'] == 0 else 'setup' if w['k'] < 10 else 'teaching') for w in rows}}
        # model said teaching starts at the segment at ~01:40
        n = next(i for i, s in enumerate(parts[1]['segments']) if s['start'] >= 100)
        start, end = synth.boundary_seconds(parts, {'start_id': 'S1.%d' % n, 'end_id': 'S1.%d' % (len(parts[1]['segments']) - 1)})
        clips = synth.apply_boundaries({1: rows}, labels, start, end)
        spans = synth.teaching_segments(rows, labels[1], clip_start=clips[1][0], clip_end=clips[1][1])
        self.assertEqual(spans[0][0], 100)
        self.assertGreater(sum(e - s for s, e in spans), 1600)

    def test_invalid_boundary_ids_change_nothing(self):
        parts = {1: {'duration': 600.0, 'segments': segs(0, 600)}}
        self.assertEqual(synth.boundary_seconds(parts, {'start_id': 'S9.9', 'end_id': 'x'}), (None, None))

    def test_spoken_name_blocks_absence_claim(self):
        parts, _ = Contract().two_parts()
        # tiles readable for AN and BÌNH in every frame; CHI never on screen but called by name
        visuals = {1: frames(1500.4, lambda t: ['NGUYỄN AN', 'TRẦN BÌNH']), 2: frames(1200, lambda t: ['NGUYỄN AN', 'TRẦN BÌNH'])}
        parts[1]['segments'][3] = dict(parts[1]['segments'][3], text='Chi, can you read number two?')
        matcher = Matcher(ROSTER)
        spoken = synth.spoken_counts(ROSTER, parts, matcher)
        self.assertEqual(spoken['student_13'], 1)
        obs = synth.student_observations(ROSTER, parts, visuals, matcher, 10, spoken)
        chi = next(s for s in obs if s['student_key'] == 'student_13')
        self.assertEqual(chi['attendance'], 'uncertain')

    def test_names_read_in_few_frames_do_not_enable_absence(self):
        parts, _ = Contract().two_parts()
        visuals = {1: frames(1500.4, lambda t: ['TRẦN BÌNH'] if t < 20 else []),
                   2: frames(1200, lambda t: ['TRẦN BÌNH'] if t < 20 else [])}
        obs = synth.student_observations(ROSTER, parts, visuals, Matcher(ROSTER), 10, {})
        self.assertNotIn('not_observed', {s['attendance'] for s in obs})


    def test_lesson_opening_phrase_beats_late_model_start(self):
        # session 27: model chose 05:42, teacher opened the lesson at 03:54 (plain hello before it)
        part = {'duration': 1700.0, 'segments': [{'start': 91, 'end': 95, 'text': 'Hello teacher. Hello Ellie.'},
                                                  {'start': 234, 'end': 250, 'text': 'So in our last lesson, this is where we stopped'},
                                                  {'start': 342, 'end': 350, 'text': 'which one will you choose'}]}
        parts = {1: part}
        model, _ = synth.boundary_seconds(parts, {'start_id': 'S1.2', 'end_id': 'S1.2'})
        self.assertEqual(synth.earliest_start(model, synth.cue_start(parts)), (1, 234))
        self.assertEqual(synth.earliest_start(None, None), None)

    def test_warm_up_question_counts_as_teaching_start(self):
        parts = {1: {'duration': 1700.0, 'segments': [{'start': 60, 'end': 62, 'text': 'Can you hear me?'},
                                                       {'start': 91, 'end': 95, 'text': 'Hello Ellie. How are you today?'},
                                                       {'start': 234, 'end': 250, 'text': 'So in our last lesson'}]}}
        self.assertEqual(synth.cue_start(parts), (1, 91))

    def test_start_inside_quiet_greeting_window_is_exact(self):
        segments = [{'start': 92, 'end': 96, 'text': 'How are you today, Ellie?'},
                    {'start': 100, 'end': 106, 'text': 'Fine, thank you.'}] + segs(120, 900)
        parts = {1: {'duration': 900.0, 'segments': segments}}
        rows = synth.windows(1, parts[1], None, 60, Matcher(ROSTER))
        labels = {1: {w['id']: ('greeting' if w['k'] == 1 else 'teaching' if w['speech'] else 'no_data') for w in rows}}
        clips = synth.apply_boundaries({1: rows}, labels, synth.cue_start(parts), (1, 900))
        spans = synth.teaching_segments(rows, labels[1], clip_start=clips[1][0], clip_end=clips[1][1])
        self.assertEqual(spans[0][0], 92)

    def test_task_before_silence_keeps_silent_work_as_teaching(self):
        # session 27 part 2: "check the supporting opinion" then 2.5 minutes of silent reading
        segments = segs(0, 1380) + [{'start': 1435, 'end': 1440, 'text': 'Okay, keep check the support in opinion'}] + segs(1580, 1700)
        parts = {1: {'duration': 1700.0, 'segments': segments}}
        rows = synth.windows(1, parts[1], None, 60, Matcher(ROSTER))
        labels = {1: {w['id']: ('interruption' if w['k'] == 23 else 'teaching' if w['speech'] else 'no_data') for w in rows}}
        clips = synth.apply_boundaries({1: rows}, labels, (1, 0), (1, 1700))
        spans = synth.teaching_segments(rows, labels[1], clip_start=clips[1][0], clip_end=clips[1][1])
        self.assertEqual(len(spans), 1)

    def test_repeated_comments_are_dropped(self):
        parts, visuals = Contract().two_parts()
        same = 'Giáo viên thảo luận về việc học tin tức trong trường.'
        out = dict(GOOD, lesson_content=[{'comment': same, 'evidence': ['S1.1']}, {'comment': same + ' ', 'evidence': ['S1.2']},
                                         {'comment': 'Luyện mẫu câu "I usually go to school by bus".', 'evidence': ['S1.3']}])
        data = build(parts, visuals, out, Contract().labels)
        self.assertEqual(len(data['lesson_content']), 2)

    def test_top_score_needs_two_evidence_ids(self):
        parts, visuals = Contract().two_parts()
        rubric = {k: {'score': 2.5, 'reason': 'Rất tốt.', 'evidence': ['S1.5']} for k in synth.RUBRIC}
        rubric['content'] = {'score': 2.5, 'reason': 'Rất tốt.', 'evidence': ['S1.5', 'S1.6']}
        data = build(parts, visuals, dict(GOOD, rubric=rubric), Contract().labels)
        self.assertEqual(data['rubric']['content']['score'], 2.5)
        self.assertEqual(data['rubric']['interaction']['score'], 2.0)
        self.assertEqual(Contract().validate(data, parts)['score_total'], 8.5)

    def test_evidence_ranges_are_accepted_and_hidden_in_text(self):
        parts, visuals = Contract().two_parts()
        out = dict(GOOD, strengths=[{'comment': 'Giải thích từ mới rõ (S1.41-S1.42, S1.53).', 'evidence': ['S1.3-S1.5']},
                                    {'comment': 'Khoảng quá dài.', 'evidence': ['S1.1-S1.70']},
                                    {'comment': 'Khác phần.', 'evidence': ['S1.1-S2.2']}])
        data = build(parts, visuals, out, Contract().labels)
        self.assertEqual(data['strengths'], [{'comment': 'Giải thích từ mới rõ.',
                                              'evidence': [{'part': 1, 'start': '01:00', 'end': '01:58'}]}])
        Contract().validate(data, parts)

    def test_review_prompt_marks_pauses(self):
        parts = {1: {'duration': 120.0, 'segments': [{'start': 0, 'end': 5, 'text': 'What is this?'},
                                                     {'start': 17, 'end': 20, 'text': 'A clock.'},
                                                     {'start': 22, 'end': 25, 'text': 'Good.'}]}}
        prompt = synth.review_prompt({}, parts, {1: ''}, 100, {}, lambda t: t)
        self.assertIn('S1.0 [00:00] What is this?\n(im lặng 12s)\nS1.1 [00:17] A clock.\nS1.2', prompt)


class Pseudonym(unittest.TestCase):
    def test_names_replaced_and_common_words_kept(self):
        m = Matcher(ROSTER)
        text = m.pseudonymize('Good job An, now Bình please read. And you?')
        self.assertIn('[student_11]', text)
        self.assertIn('[student_12]', text)
        self.assertIn('And you?', text)

    def test_fuzzy_catches_asr_spelling_for_external_text_only(self):
        m = Matcher([{'key': 'student_21', 'label': 'ELLY', 'aliases': ['ELLY']},
                     {'key': 'student_22', 'label': 'NGUYỄN PHƯƠNG', 'aliases': ['NGUYỄN PHƯƠNG']}])
        text = 'Very good, Ellie. Fuong, your turn. Then read it again. Elly?'
        self.assertIn('Ellie', m.pseudonymize(text))
        out = m.pseudonymize(text, fuzzy=True)
        self.assertNotIn('Ellie', out)
        self.assertNotIn('Fuong', out)
        self.assertEqual(out.count('[student_21]'), 2)
        self.assertIn('[student_22]', out)
        self.assertIn('Then read it again', out)

    def test_review_prompt_has_no_roster_names(self):
        parts = {1: {'duration': 600.0, 'segments': [{'start': 10, 'end': 15, 'text': 'Hello Elli, how are you?'},
                                                     {'start': 20, 'end': 25, 'text': 'Good, Lê Chi. Open your book.'}]}}
        roster = ROSTER + [{'key': 'student_21', 'label': 'ELLY', 'aliases': ['ELLY']}]
        m = Matcher(roster)
        prompt = synth.review_prompt({'roster': roster, 'planned_minutes': 10}, parts, {1: '00:00–10:00 dạy'}, 590,
                                     {'start': (1, 10.0), 'end': (1, 600.0)}, lambda t: m.pseudonymize(t, fuzzy=True))
        for name in ('Elli', 'Chi', 'Lê'):
            self.assertNotIn(name, prompt)
        self.assertIn('S1.0 [00:10]', prompt)


class GeminiBackend(unittest.TestCase):
    def setUp(self):
        from review_worker import llm
        self.llm = llm
        self.settings = types.SimpleNamespace(gemini_key='k', gemini_model='gemini-3.5-flash')
        self.waits = []

    def run_with(self, responses):
        import requests
        from unittest import mock

        def post(url, json, timeout, headers, allow_redirects):
            self.assertNotIn('k', url)          # key only in the header
            self.assertEqual(headers['x-goog-api-key'], 'k')
            item = responses.pop(0)
            if isinstance(item, Exception):
                raise item
            return item

        with mock.patch.object(requests, 'post', post):
            model = self.llm.GeminiLLM(self.settings, sleep=self.waits.append)
            return model.complete('sys', 'user', {'type': 'object'}, 100)

    def response(self, status, body=None, headers=None):
        from unittest import mock
        return mock.Mock(status_code=status, headers=headers or {}, json=lambda: body)

    def ok(self, finish='STOP'):
        return self.response(200, {'candidates': [{'finishReason': finish, 'content': {'parts': [
            {'text': 'thinking', 'thought': True}, {'text': '{"a": 1}'}]}}],
            'usageMetadata': {'promptTokenCount': 5, 'candidatesTokenCount': 2}})

    def daily(self):
        return self.response(429, {'error': {'code': 429, 'message': 'secret', 'details': [
            {'@type': 'type.googleapis.com/google.rpc.QuotaFailure',
             'violations': [{'quotaId': 'GenerateRequestsPerDayPerProjectPerModel-FreeTier'}]},
            {'@type': 'type.googleapis.com/google.rpc.RetryInfo', 'retryDelay': '41s'}]}})

    def test_retries_minute_quota_and_overload_then_parses(self):
        import requests
        data, used = self.run_with([self.response(429, headers={'Retry-After': '90'}), requests.Timeout(),
                                    self.response(503), self.ok()])
        self.assertEqual(data, {'a': 1})
        self.assertEqual(used, {'prompt_tokens': 5, 'completion_tokens': 2, 'model': 'gemini-3.5-flash'})
        self.assertEqual(self.waits, [90, 20, 60])

    def test_daily_quota_moves_to_the_fallback_model_and_blocks_until_reset(self):
        from unittest import mock
        self.settings.gemini_fallback_models = ('gemini-3.5-flash-lite',)
        urls = []
        responses = [self.daily(), self.ok()]

        def post(url, **kwargs):
            urls.append(url.split('/models/')[1].split(':')[0])
            return responses.pop(0)

        import requests
        import datetime as dt
        now = dt.datetime(2026, 11, 25, 7, 20, tzinfo=dt.timezone.utc).timestamp()
        with mock.patch.object(requests, 'post', post):
            model = self.llm.GeminiLLM(self.settings, sleep=self.waits.append, clock=lambda: now)
            data, used = model.complete('sys', 'user', {'type': 'object'}, 100)
            self.assertEqual(used['model'], 'gemini-3.5-flash-lite')
            self.assertEqual(urls, ['gemini-3.5-flash', 'gemini-3.5-flash-lite'])
            self.assertEqual(self.waits, [])          # a daily quota is not waited out inside the call
            self.assertEqual(model.quota.available(model.models), ['gemini-3.5-flash-lite'])
            responses[:] = [self.daily()]
            with self.assertRaisesRegex(self.llm.LLMError, '^gemini_quota$'):
                model.complete('sys', 'user', {'type': 'object'}, 100)
            self.assertEqual(urls[-1], 'gemini-3.5-flash-lite')   # the blocked model is not called again
            self.assertGreater(model.quota.until(model.models), 0)

    def test_quota_reset_is_after_midnight_pacific(self):
        import datetime as dt
        at = lambda *a: dt.datetime(*a, tzinfo=dt.timezone.utc).timestamp()
        self.assertEqual(self.llm.next_quota_reset(at(2026, 11, 25, 7, 20)), at(2026, 11, 25, 8, 5))
        self.assertEqual(self.llm.next_quota_reset(at(2026, 11, 25, 9, 0)), at(2026, 11, 26, 8, 5))

    def test_quota_file_is_shared_between_processes(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.llm.Quota(tmp).block('m', 4102444800)
            self.assertEqual(self.llm.Quota(tmp).until(['m']), 4102444800)
            self.assertEqual(self.llm.Quota(tmp).until(['m', 'other']), 0)

    def test_gives_up_with_code_only(self):
        with self.assertRaisesRegex(self.llm.LLMError, '^gemini_quota$'):
            self.run_with([self.response(429)] * 4)   # per-minute limit that never clears
        with self.assertRaisesRegex(self.llm.LLMError, '^gemini_http_400$'):
            self.run_with([self.response(400, {'error': {'message': 'secret transcript'}})])
        with self.assertRaisesRegex(self.llm.LLMError, '^truncated$'):
            self.run_with([self.ok('MAX_TOKENS')])


class StudentCheck(unittest.TestCase):
    OTHERS = [{'key': 'student_90', 'aliases': ['PHẠM MINH KHOA', 'Khoa']},
              {'key': 'student_91', 'aliases': ['NGUYỄN AN']},          # namesake of a roster student
              {'key': 'student_92', 'aliases': ['ĐỖ THU HÀ']}]

    def test_ocr_misread_full_name_still_confirms_presence(self):
        matcher = Matcher(ROSTER)
        self.assertEqual(matcher.keys_in('TRAM BINH  Teacher  NGUYFN AN')[0], {'student_12', 'student_11'})
        self.assertEqual(matcher.keys_in('NGUYEN AM')[0], set())        # given name misread: not confirmed
        self.assertEqual(matcher.keys_in('NGUYEN ANH TUAN')[0], set())  # another child (Anh), never An
        self.assertEqual(matcher.keys_in('LE CHA')[0], set())

    def test_other_students_need_exact_full_name_in_two_frames(self):
        visuals = {1: frames(60, lambda t: ['NGUYỄN AN', 'Pham Minh Khoa'] + (['DO THU HA'] if t == 20 else [])),
                   2: frames(30, lambda t: ['Khoa'])}
        out = synth.other_students(self.OTHERS, ROSTER, visuals)
        self.assertEqual(out, [{'key': 'student_90', 'frames': 6, 'first_part': 1, 'first_at': '00:00'}])
        self.assertEqual(synth.other_students([], ROSTER, visuals), [])

    def test_spec_accepts_optional_others_only_in_shape(self):
        from review_worker.store import validate_spec
        spec = {'roster': ROSTER, 'planned_minutes': 60, 'parts': [{'number': 1, 'size': 10, 'md5': '0' * 32}]}
        validate_spec(dict(spec, others=self.OTHERS))
        validate_spec(spec)
        for bad in ('x', [{'key': 'teacher_1'}], [{'key': 'student_1', 'aliases': [1]}]):
            with self.assertRaises(ValueError):
                validate_spec(dict(spec, others=bad))


class SpokenNames(unittest.TestCase):
    @staticmethod
    def parts(*texts, duration=1200.0):
        """texts: (part, second, text)"""
        out = {}
        for part, t, text in texts:
            out.setdefault(part, {'duration': duration, 'segments': []})['segments'].append(
                {'start': t, 'end': t + 4, 'text': text})
        return out

    def mentions(self, *texts):
        return synth.spoken_mentions(ROSTER, self.parts(*texts), Matcher(ROSTER))

    def test_names_said_as_a_call_count_and_ordinary_words_do_not(self):
        m = self.mentions((1, 10, 'Hi An, how are you today?'), (1, 20, 'An apple a day.'),
                          (1, 30, 'Chi, can you read number two?'), (1, 40, 'Chi read it.'),
                          (1, 50, 'Very good, Chi'), (1, 60, 'Nguyen is here?'), (1, 70, 'Ask Trần Bình'),
                          (1, 80, 'I like an orange'), (1, 90, 'Hello Chi. How are you Chi?'), (1, 100, 'An, sit down!'))
        self.assertEqual([t for _, t in m['student_11']], [10, 100])      # not "An apple", not "Nguyen"
        self.assertEqual([t for _, t in m['student_13']], [30, 40, 50, 90])   # once per segment
        self.assertEqual([t for _, t in m['student_12']], [70])

    def test_confirmation_needs_two_calls_a_minute_apart(self):
        self.assertFalse(synth.spoken_confirmed([(1, 10.0)]))
        self.assertFalse(synth.spoken_confirmed([(1, 10.0), (1, 50.0)]))
        self.assertTrue(synth.spoken_confirmed([(1, 10.0), (1, 70.0)]))
        self.assertTrue(synth.spoken_confirmed([(1, 1190.0), (2, 5.0)]))

    def test_observation_and_extra_key(self):
        parts = self.parts((1, 65, 'Hello Chi!'), (1, 200, 'Good job, Chi.'), (1, 300, 'Hi An'), (1, 320, 'Bye An'))
        mentions = synth.spoken_mentions(ROSTER, parts, Matcher(ROSTER))
        visuals = {1: frames(1200, lambda t: [])}
        obs = {o['student_key']: o for o in synth.student_observations(ROSTER, parts, visuals, Matcher(ROSTER), 10,
                                                                       mentions=mentions)}
        self.assertEqual(obs['student_13']['attendance'], 'uncertain')
        self.assertIn('xác nhận có tham gia qua giọng nói', obs['student_13']['comment'])
        self.assertIn('Phần 1 · 01:05', obs['student_13']['comment'])
        self.assertNotIn('giọng nói', obs['student_11']['comment'])     # 2 calls 20 s apart: not enough
        self.assertEqual(synth.spoken_students(mentions, parts), [
            {'key': 'student_11', 'count': 2, 'first_part': 1, 'first_at': '05:00', 'confirmed': False},
            {'key': 'student_13', 'count': 2, 'first_part': 1, 'first_at': '01:05', 'confirmed': True}])
        self.assertEqual(synth.spoken_students({}, parts), [])

    def test_name_hints_are_plain_and_unique(self):
        self.assertEqual(synth.name_hints(ROSTER), 'Nguyen An, An Nguyen, Tran Binh, Le Chi')
        self.assertIsNone(synth.name_hints([]))


class StoreIdempotency(unittest.TestCase):
    def test_same_key_same_spec_returns_job_and_conflict_otherwise(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(tmp)
            spec = {'roster': ROSTER, 'planned_minutes': 60, 'prompt_version': '2.1',
                    'parts': [{'number': 1, 'size': 10, 'md5': '0' * 32}]}
            first = store.create('kim-0123456789ab', spec)
            self.assertEqual(store.create('kim-0123456789ab', spec)['key'], first['key'])
            with self.assertRaises(Conflict):
                store.create('kim-0123456789ab', dict(spec, planned_minutes=30))
            with self.assertRaises(Conflict):
                store.start('kim-0123456789ab')               # parts not verified yet
            store.mark_verified('kim-0123456789ab', 1)
            self.assertEqual(store.start('kim-0123456789ab')['state'], 'queued')
            self.assertEqual(store.start('kim-0123456789ab')['state'], 'queued')
            self.assertEqual(store.claim_next(), 'kim-0123456789ab')
            store.update('kim-0123456789ab', state='done', result={'x': 1})
            self.assertEqual(store.start('kim-0123456789ab')['state'], 'done')  # never re-queued

    def test_quota_parks_the_job_without_using_an_attempt(self):
        from review_worker.pipeline import after_failure
        settings = types.SimpleNamespace(max_attempts=3)
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(tmp)
            spec = {'roster': [], 'planned_minutes': 60, 'prompt_version': '2.1',
                    'parts': [{'number': 1, 'size': 10, 'md5': '0' * 32}]}
            key = 'kim-0123456789ab'
            store.create(key, spec)
            store.mark_verified(key, 1)
            store.start(key)
            for _ in range(5):                       # quota several days in a row: never fails the job
                store.claim_next()
                after_failure(store, settings, key, store.row(key)['attempts'], 'LLMError:gemini_quota')
            job = store.get(key)
            self.assertEqual((job['state'], job['stage'], job['error'], job['attempts']),
                             ('queued', 'quota_wait', 'gemini_quota', 0))
            store.part_path(key, 1).write_bytes(b'x')
            for _ in range(3):
                store.claim_next()
                after_failure(store, settings, key, store.row(key)['attempts'], 'LLMError:gemini_http_400')
            self.assertEqual(store.get(key)['state'], 'failed')
            self.assertFalse(store.part_path(key, 1).exists())


if __name__ == '__main__':
    unittest.main()


def talk(*lines):
    """lines: (start, end, voice, text) -> (parts, speakers_by_part) with word times spread evenly."""
    segments, speakers = [], []
    for start, end, voice, text in lines:
        words = text.split()
        step = (end - start) / len(words)
        segments.append({'start': start, 'end': end, 'text': text,
                         'words': [[round(start + i * step, 2), round(start + (i + 1) * step, 2), w]
                                   for i, w in enumerate(words)]})
        speakers.append([start, end, voice])
    return {1: {'duration': 1800.0, 'segments': segments}}, {1: speakers}


def lesson(student_lines):
    """Teacher (voice 0) talks most; student_lines: [(t, voice, call, answer)]"""
    lines = [(0, 40, 0, 'Hello everyone, today we learn about animals and how to describe them in full sentences.')]
    for t, voice, call, answer in student_lines:
        lines.append((t, t + 20, 0, '%s what animal do you like and why do you like it so much tell me please' % call))
        lines.append((t + 22, t + 30, voice, answer))
    return lines


class StudentReview(unittest.TestCase):
    ROSTER1 = [ROSTER[0]]
    ROSTER2 = [ROSTER[0], ROSTER[2]]

    def run_roles(self, lines, roster):
        from review_worker import students
        parts, speakers = talk(*lines)
        turns = students.build_turns(parts, speakers)
        modes = students.assign(turns, roster, Matcher(roster))
        return turns, modes, students.stats(turns, roster)

    def test_one_student_every_other_voice_is_that_student(self):
        answers = [(100 + 60 * i, 1, 'An,', 'I like dogs because they are friendly') for i in range(5)]
        turns, modes, numbers = self.run_roles(lesson(answers), self.ROSTER1)
        self.assertEqual(modes, {1: 'voice'})
        self.assertEqual(numbers['student_11']['turns'], 5)
        self.assertEqual(numbers['student_11']['called'], 5)
        self.assertEqual(numbers['student_11']['answered'], 5)
        self.assertEqual(numbers['student_11']['avg_words'], 7.0)
        self.assertEqual({t['role'] for t in turns}, {'teacher', 'student_11'})

    def test_two_students_are_told_apart_by_who_answers_a_called_name(self):
        answers = [(100, 1, 'Hi An,', 'I like cats a lot'), (200, 2, 'Chi,', 'My favourite is the rabbit'),
                   (300, 1, 'Okay An,', 'Cats are soft and cute'), (400, 2, 'Good job, Chi.', 'Rabbits can jump high')]
        turns, modes, numbers = self.run_roles(lesson(answers), self.ROSTER2)
        self.assertEqual(modes, {1: 'names'})
        self.assertEqual(numbers['student_11']['turns'], 2)
        self.assertEqual(numbers['student_13']['turns'], 2)
        self.assertEqual(next(t for t in turns if t['start'] == 222)['role'], 'student_13')

    def test_one_device_answering_for_both_children_is_split_turn_by_turn(self):
        answers = [(100, 1, 'Hi An,', 'I like cats'), (200, 1, 'Chi,', 'I like rabbits'),
                   (300, 1, 'An,', 'Cats are cute'), (400, 1, 'Chi,', 'Rabbits jump')]
        turns, modes, numbers = self.run_roles(lesson(answers), self.ROSTER2)
        self.assertEqual(modes, {1: 'shared'})
        self.assertEqual([t['role'] for t in turns if t['voice'] == 1],
                         ['student_11', 'student_13', 'student_11', 'student_13'])

    def test_no_dominant_voice_means_no_attribution(self):
        lines = [(i * 10, i * 10 + 9, i % 3, 'some words spoken here by someone') for i in range(30)]
        turns, modes, numbers = self.run_roles(lines, self.ROSTER1)
        self.assertEqual(modes, {1: 'uncertain'})
        self.assertEqual(numbers['student_11']['turns'], 0)

    def test_a_segment_spoken_by_two_voices_is_split_and_missing_speakers_disable_turns(self):
        from review_worker import students
        parts = {1: {'duration': 60.0, 'segments': [{'start': 0, 'end': 4, 'text': 'what is it a cat',
                                                     'words': [[0, 1, 'what'], [1, 2, 'is'], [2, 2.5, 'it'],
                                                               [3, 3.5, 'a'], [3.5, 4, 'cat']]}]}}
        turns = students.build_turns(parts, {1: [[0, 2.6, 0], [2.9, 4, 1]]})
        self.assertEqual([(t['voice'], t['text']) for t in turns], [(0, 'what is it'), (1, 'a cat')])
        self.assertIsNone(students.build_turns(parts, {}))

    def test_prompt_schema_and_clean_keep_only_supported_gentle_points(self):
        from review_worker import students
        answers = [(100 + 60 * i, 1, 'An,', 'I like dogs because they are friendly') for i in range(5)]
        turns, modes, numbers = self.run_roles(lesson(answers), self.ROSTER1)
        text, wanted = students.prompt(self.ROSTER1, turns, numbers, {'summary': 'Animals', 'lesson_content': []},
                                       Matcher(self.ROSTER1).pseudonymize)
        self.assertEqual(wanted, ['student_11'])
        self.assertIn('[student_11]: I like dogs', text)
        self.assertIn('GV: [student_11], what animal', text)
        self.assertNotIn('An,', text)
        self.assertEqual(students.schema(wanted)['properties']['students']['items']['properties']['student_key']['enum'],
                         ['student_11'])
        student_turn = next(t['id'] for t in turns if t['role'] == 'student_11')
        result = {'students': [
            {'student_key': 'student_11', 'participation': 'good', 'listening': 'ok', 'speaking': 'great',
             'vocabulary': 'needs_work', 'parent_summary': '[student_11] tham gia tốt (%s), giống [student_13].' % student_turn,
             'strengths': [{'comment': 'Trả lời đủ câu', 'evidence': [student_turn]},
                           {'comment': 'Không có dẫn chứng', 'evidence': ['T9.9']}],
             'improvements': [], 'home_practice': ['Luyện mẫu câu I like ... because ...'], 'language_used': ['I like dogs']},
            {'student_key': 'student_99', 'parent_summary': 'x'}]}
        cleaned = students.clean(result, wanted, turns)
        entry = cleaned['student_11']
        self.assertEqual(entry['levels'], {'participation': 'good', 'listening': 'ok', 'speaking': 'insufficient',
                                           'vocabulary': 'needs_work'})
        self.assertEqual(entry['parent_summary'], '[student_11] tham gia tốt, giống bạn cùng lớp.')
        self.assertEqual([p['comment'] for p in entry['strengths']], ['Trả lời đủ câu'])
        self.assertEqual(entry['strengths'][0]['evidence'][0]['part'], 1)
        fb = students.feedback(self.ROSTER1, turns, modes, numbers, cleaned, 'ok')
        self.assertEqual(fb['status'], 'ok')
        self.assertEqual((fb['students'][0]['sufficient'], fb['students'][0]['attribution']), (True, 'voice'))

    def test_student_stage_never_fails_the_job(self):
        from review_worker import llm, pipeline
        answers = [(100 + 60 * i, 1, 'An,', 'I like dogs because they are friendly') for i in range(5)]
        parts, speakers = talk(*lesson(answers))
        spec = {'roster': self.ROSTER1}
        settings = types.SimpleNamespace(reduce_backend='gemini')

        class Fake:
            def __init__(self, answer):
                self.answer = answer

            def complete(self, system, user, schema, max_tokens):
                if isinstance(self.answer, Exception):
                    raise self.answer
                return self.answer, {'prompt_tokens': 10, 'completion_tokens': 5}
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp)
            answer = {'students': [{'student_key': 'student_11', 'participation': 'good', 'listening': 'good',
                                    'speaking': 'ok', 'vocabulary': 'ok', 'parent_summary': 'Con tham gia tích cực.',
                                    'strengths': [], 'improvements': [], 'home_practice': [], 'language_used': []}]}
            for fake, status in ((Fake(answer), 'ok'), (Fake(llm.LLMError('gemini_quota')), 'quota'),
                                 (Fake(llm.LLMError('gemini_http_500')), 'llm_error:gemini_http_500')):
                with unittest.mock.patch.object(llm, 'backend', return_value=fake):
                    pipeline._student_stage(job, spec, parts, speakers, {'summary': 'x'}, settings)
                stored = json.loads((job / pipeline.STUDENT_FILE).read_text(encoding='utf-8'))
                self.assertEqual(stored['feedback']['status'], status)
            pipeline._student_stage(job, spec, parts, {1: 'diarization_off'}, {}, settings)
            stored = json.loads((job / pipeline.STUDENT_FILE).read_text(encoding='utf-8'))
            self.assertEqual(stored['feedback'], {'status': 'diarization_off', 'students': []})

    def test_diarization_is_off_without_models(self):
        from review_worker import diarize
        settings = types.SimpleNamespace(diar_segmentation='', diar_embedding='', threads=2, diar_threshold=0.5)
        self.assertFalse(diarize.enabled(settings))
        self.assertEqual(diarize.diarize('x.wav', settings), {'speakers': None, 'error': 'diarization_off'})
