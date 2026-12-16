"""AI proposal for the Speaking Test split: the teacher's script on synthetic transcripts (no real recordings)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from review_worker import split_ai  # noqa: E402


def transcript(lines):
    """[(start, text)] -> Whisper-like segments with one word per second."""
    return [{'start': s, 'end': s + len(t.split()), 'text': t,
             'words': [[s + i, s + i + 0.5, w] for i, w in enumerate(t.split())]} for s, t in lines]


def rows(found):
    return [(r['start_part'], r['start_seconds'], r['end_part'], r['end_seconds'], r['heard_name'], r['closed'])
            for r in found['segments']]


class Proposal(unittest.TestCase):
    def test_one_segment_per_student_with_the_name_the_teacher_repeats(self):
        parts = {1: {'duration': 900, 'segments': transcript([
            (30, 'good morning'), (34, "what's your name"), (38, 'Linda Linda okay'),
            (400, 'amazing job today Linda see you next time bye bye'),
            (420, "next please what's your name"), (425, 'Ken'), (700, 'well done Ken bye')])}}
        self.assertEqual(rows(split_ai.propose(parts, {1: None})), [
            (1, 28.0, 1, 410.5, 'Linda', True),       # the greeting just before the question is kept
            (1, 418.0, 1, 704.5, 'Ken', True)])

    def test_a_turn_across_two_parts_ends_in_the_second(self):
        parts = {1: {'duration': 600, 'segments': transcript([(500, "what's your name"), (504, 'Daisy')])},
                 2: {'duration': 600, 'segments': transcript([(100, 'good job Daisy bye')])}}
        self.assertEqual(rows(split_ai.propose(parts, {1: None, 2: None})),
                         [(1, 498.0, 2, 104.5, 'Daisy', True)])

    def test_an_interrupted_attempt_is_kept_without_a_closing(self):
        parts = {1: {'duration': 900, 'segments': transcript([
            (60, "what's your name"), (64, 'Lisa'), (200, 'okay hold on'),
            (230, "what's your name"), (234, 'Anna'), (600, 'amazing job today Anna bye')])}}
        found = rows(split_ai.propose(parts, {1: None}))
        self.assertEqual(found[0][4:], ('Lisa', False))
        self.assertLessEqual(found[0][3], found[1][1])      # never overlaps the next student
        self.assertEqual(found[1][4:], ('Anna', True))

    def test_two_names_heard_are_both_shown(self):
        parts = {1: {'duration': 900, 'segments': transcript([
            (10, "what's your name"), (14, 'Bane'), (300, 'amazing job today Ben bye')])}}
        self.assertEqual(rows(split_ai.propose(parts, {1: None}))[0][4], 'Ben / Bane')

    def test_the_teacher_is_the_dominant_voice(self):
        lines = [(10, "what's your name"), (14, 'Tom'), (200, 'good job Tom bye'),
                 (250, "what's your name")]          # a child asking back must not open a new turn
        parts = {1: {'duration': 400, 'segments': transcript(lines)}}
        speakers = {1: [[0, 249, 'A'], [249, 260, 'B']]}
        found = split_ai.propose(parts, speakers)
        self.assertTrue(found['voices'])
        self.assertEqual(len(found['segments']), 1)

    def test_nothing_found_without_the_name_question(self):
        parts = {1: {'duration': 300, 'segments': transcript([(10, 'hello class open your books')])}}
        self.assertEqual(split_ai.propose(parts, {1: None})['segments'], [])


if __name__ == '__main__':
    unittest.main()
