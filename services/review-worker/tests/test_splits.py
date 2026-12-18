"""Speaking Test split: spec, previews kept with their sources, retention, API and (when available) a real preview."""
import hashlib
import importlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
import types
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from review_worker import media, splits  # noqa: E402
from review_worker.store import Conflict  # noqa: E402

KEY = 'split-860-0123456789abcdef'
SETTINGS = types.SimpleNamespace(clip_threads=2, split_retention_days=14, max_attempts=3)
HAS_FFMPEG = bool(shutil.which(media.BIN['ffmpeg']) and shutil.which(media.BIN['ffprobe']))
try:
    import fastapi  # noqa: F401
    import httpx  # noqa: F401
    HAS_API = True
except ImportError:
    HAS_API = False


def part(number, data=b'video'):
    return {'number': number, 'size': len(data), 'md5': hashlib.md5(data).hexdigest()}


def spec(data=b'video'):
    return {'parts': [part(1, data), part(2, data)]}


class SplitJobs(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = splits.SplitStore(Path(folder.name) / 'splits')

    def queued(self, data=b'video'):
        self.store.create(KEY, spec(data))
        for number in (1, 2):
            self.store.part_path(KEY, number).write_bytes(data)
            self.store.mark_verified(KEY, number)
        self.store.start(KEY)
        self.assertEqual(self.store.claim_next(), KEY)

    def test_spec_takes_parts_only(self):
        self.assertTrue(splits.validate_split_spec(spec()))
        for bad in ({}, {'parts': []}, dict(spec(), clips=[]), {'parts': [part(1), part(1)]}):
            with self.assertRaises(ValueError):
                splits.validate_split_spec(bad)

    def test_previews_are_made_and_the_sources_stay_for_the_cut(self):
        self.queued()
        with unittest.mock.patch.object(splits, 'preview', side_effect=lambda v, out, t: out.write_bytes(b'mp4')), \
                unittest.mock.patch.object(media, 'probe', return_value={'duration': 1654.5}):
            splits.run(self.store, SETTINGS, KEY)
        job = self.store.get(KEY)
        self.assertEqual(job['state'], 'done')
        self.assertEqual([(p['number'], p['duration'], p['size']) for p in job['result']['previews']],
                         [(1, 1654.5, 3), (2, 1654.5, 3)])
        self.assertAlmostEqual(job['result']['expires'], time.time() + 14 * 86400, delta=60)
        self.assertTrue(self.store.part_path(KEY, 1).exists() and self.store.preview_path(KEY, 2).exists())

    def test_a_part_that_fails_fails_the_job_and_frees_the_disk(self):
        self.queued()
        with unittest.mock.patch.object(splits, 'preview', side_effect=subprocess.CalledProcessError(1, 'ffmpeg')) as maker, \
                unittest.mock.patch.object(media, 'probe', return_value={'duration': 60}):
            splits.run(self.store, SETTINGS, KEY)
        job = self.store.get(KEY)
        self.assertEqual((job['state'], job['error'], maker.call_count), ('failed', 'preview_failed', 2))
        self.assertEqual(len(job['result']['previews']), 1)        # part 2 is not tried after part 1 failed
        self.assertFalse(self.store.job_dir(KEY).exists())

    def test_restart_reuses_a_finished_preview(self):
        self.queued()
        self.store.preview_path(KEY, 1).write_bytes(b'mp4')
        with unittest.mock.patch.object(splits, 'preview', side_effect=lambda v, out, t: out.write_bytes(b'x')) as maker, \
                unittest.mock.patch.object(media, 'probe', return_value={'duration': 60}):
            splits.run(self.store, SETTINGS, KEY)
        self.assertEqual(maker.call_count, 1)

    def test_expiry_removes_previews_and_sources(self):
        self.queued()
        self.store.preview_path(KEY, 1).write_bytes(b'mp4')
        self.store.finish(KEY, [{'number': 1, 'state': 'done', 'error': None}], 14)
        self.assertEqual(self.store.expire(), 0)
        self.store.update(KEY, result={'previews': [], 'expires': time.time() - 1})
        self.assertEqual(self.store.expire(), 1)
        self.assertFalse(self.store.job_dir(KEY).exists())

    def test_spec_may_ask_for_the_ai_proposal(self):
        self.assertTrue(splits.validate_split_spec(dict(spec(), propose=True)))
        with self.assertRaises(ValueError):
            splits.validate_split_spec(dict(spec(), propose='yes'))

    def test_previews_are_served_while_the_proposal_runs(self):
        self.store.create(KEY, dict(spec(), propose=True))
        for number in (1, 2):
            self.store.part_path(KEY, number).write_bytes(b'video')
            self.store.mark_verified(KEY, number)
        self.store.start(KEY)
        self.store.claim_next()
        seen = {}

        def propose(store, settings, key, numbers):
            seen.update(store.get(key))
            return {'state': 'done', 'segments': [{'start_part': 1}], 'voices': True}
        with unittest.mock.patch.object(splits, 'preview', side_effect=lambda v, out, t: out.write_bytes(b'mp4')), \
                unittest.mock.patch.object(media, 'probe', return_value={'duration': 60}), \
                unittest.mock.patch.object(splits, 'propose', side_effect=propose):
            splits.run(self.store, SETTINGS, KEY)
        self.assertEqual((seen['state'], seen['result']['proposal']), ('running', {'state': 'running'}))
        self.assertEqual(len(seen['result']['previews']), 2)
        job = self.store.get(KEY)
        self.assertEqual((job['state'], job['result']['proposal']['segments']), ('done', [{'start_part': 1}]))

    def test_no_proposal_without_the_spec_flag(self):
        self.queued()
        with unittest.mock.patch.object(splits, 'preview', side_effect=lambda v, out, t: out.write_bytes(b'mp4')), \
                unittest.mock.patch.object(media, 'probe', return_value={'duration': 60}), \
                unittest.mock.patch.object(splits, 'propose') as propose:
            splits.run(self.store, SETTINGS, KEY)
        propose.assert_not_called()
        self.assertNotIn('proposal', self.store.get(KEY)['result'])

    def test_proposal_reads_the_teacher_script_and_caches_the_transcript(self):
        self.queued()
        words = lambda start, text: [[start + i, start + i + 0.5, w] for i, w in enumerate(text.split())]
        script = [(10, "hello what's your name"), (14, 'Anna Anna good'), (200, 'amazing job today Anna see you next time bye'),
                  (230, "hi what's your name"), (234, 'Ben Ben'), (500, 'great job Ben bye bye')]
        transcript = {'segments': [{'start': s, 'end': s + len(t.split()), 'text': t, 'words': words(s, t)}
                                   for s, t in script]}
        calls = []

        def isolated(fn, wav, out, settings):
            calls.append(fn)
            media.atomic_json(out, transcript if out.name == 'asr-01.json' else {'segments': []})
        settings = types.SimpleNamespace(**vars(SETTINGS), diar_segmentation='', diar_embedding='')
        with unittest.mock.patch.object(media, 'probe', return_value={'duration': 600, 'has_audio': True}), \
                unittest.mock.patch.object(media, 'extract_audio', side_effect=lambda v, w: w.write_bytes(b'')), \
                unittest.mock.patch.object(splits.pipeline, 'isolated', side_effect=isolated):
            found = splits.propose(self.store, settings, KEY, [1, 2])
            again = splits.propose(self.store, settings, KEY, [1, 2])
        self.assertEqual(found, again)
        self.assertEqual(len(calls), 2)       # one ASR per part, then the cache
        self.assertEqual((found['state'], found['voices']), ('done', False))
        self.assertEqual([(s['heard_name'], s['start_seconds'], s['end_seconds']) for s in found['segments']],
                         [('Anna', 8.0, 209.5), ('Ben', 228.0, 505.5)])
        self.assertFalse(list(self.store.job_dir(KEY).glob('*.wav')))
        self.assertFalse(splits.pipeline.HEAVY.locked())

    def test_proposal_without_speech_fails_softly(self):
        self.queued()
        with unittest.mock.patch.object(media, 'probe', return_value={'duration': 60, 'has_audio': False}):
            found = splits.propose(self.store, types.SimpleNamespace(diar_segmentation=''), KEY, [1, 2])
        self.assertEqual(found, {'state': 'failed', 'error': 'no_speech'})

    def test_propose_again_only_on_a_finished_job(self):
        self.queued()
        self.assertFalse(self.store.propose_again(KEY))          # still running
        self.store.finish(KEY, [{'number': 1, 'state': 'done', 'error': None}], 14)
        self.assertTrue(self.store.propose_again(KEY))
        job = self.store.get(KEY)
        self.assertEqual((job['state'], self.store.spec(KEY)['propose']), ('queued', True))
        self.assertEqual(self.store.claim_next(), KEY)
        self.store.purge(KEY)
        self.store.update(KEY, state='done')
        self.assertFalse(self.store.propose_again(KEY))

    # ---------------------------------------------------------------- step 2: cut one video per student
    def cut(self, cut_id='a' * 16, start_part=1, start=10, end_part=1, end=70):
        return {'id': cut_id, 'start_part': start_part, 'start': start, 'end_part': end_part, 'end': end}

    def finished(self, proposal=None):
        self.queued()
        self.store.preview_path(KEY, 1).write_bytes(b'mp4')
        self.store.preview_path(KEY, 2).write_bytes(b'mp4')
        self.store.finish(KEY, [{'number': n, 'state': 'done', 'error': None} for n in (1, 2)], 14, proposal)

    def test_cut_list_is_checked(self):
        self.assertTrue(splits.validate_split_spec(dict(spec(), cuts=[self.cut(), self.cut('b' * 16, 1, 600, 2, 30.5)])))
        for bad in ([], [self.cut('A' * 16)], [self.cut(start_part=3)], [self.cut(start=70, end=10)],
                    [self.cut(start_part=2, end_part=1)], [self.cut(), self.cut()], [dict(self.cut(), extra=1)],
                    [self.cut(start=float('nan'))], [self.cut(start=True)]):
            with self.assertRaises(ValueError):
                splits.validate_split_spec(dict(spec(), cuts=bad))

    def test_cuts_are_queued_only_on_a_job_with_its_sources(self):
        self.queued()
        self.assertEqual(self.store.request_cuts(KEY, [self.cut()]), 'busy')     # the runner has the spec
        self.store.finish(KEY, [{'number': 1, 'state': 'done', 'error': None}], 14)
        expires = self.store.get(KEY)['result']['expires']
        self.assertTrue(self.store.request_cuts(KEY, [self.cut()]))
        self.assertTrue(self.store.request_cuts(KEY, [self.cut('b' * 16)]))       # still queued: added
        self.assertTrue(self.store.request_cuts(KEY, [self.cut()]))               # asked twice
        job = self.store.get(KEY)
        self.assertEqual(job['state'], 'queued')
        self.assertEqual(job['result']['expires'], expires)
        self.assertEqual([c['id'] for c in self.store.spec(KEY)['cuts']], ['a' * 16, 'b' * 16])
        with self.assertRaises(ValueError):
            self.store.request_cuts(KEY, [self.cut(start_part=7)])
        self.store.purge(KEY)
        self.assertFalse(self.store.request_cuts(KEY, [self.cut()]))

    def test_segment_pieces_over_the_parts(self):
        durations = {1: 1600.0, 2: 1800.0, 3: 900.0}
        self.assertEqual(splits.pieces(self.cut(start=10, end=70), [1, 2, 3], durations), [(1, 10, 70)])
        self.assertEqual(splits.pieces(self.cut(start=1620 - 400, end_part=2, end=408), [1, 2, 3], durations),
                         [(1, 1220, 1600.0), (2, 0, 408)])
        self.assertEqual(splits.pieces(self.cut(start=1599.8, end_part=2, end=60), [1, 2, 3], durations),
                         [(2, 0, 60)])          # a sliver at the joint is dropped

    def test_cuts_run_and_keep_the_proposal_and_the_deadline(self):
        proposal = {'state': 'done', 'segments': [{'start_part': 1}], 'voices': True}
        self.finished(proposal)
        expires = self.store.get(KEY)['result']['expires']
        cuts = [self.cut(), self.cut('b' * 16, 1, 1500, 2, 30), self.cut('c' * 16, 2, 50, 2, 52)]
        self.assertTrue(self.store.request_cuts(KEY, cuts))
        self.assertEqual(self.store.claim_next(), KEY)
        joined, single = [], []

        def write(out):
            out.write_bytes(b'cut')
        with unittest.mock.patch.object(splits.clips, 'cut', side_effect=lambda v, out, s, e, t: (single.append((s, e)), write(out))),                 unittest.mock.patch.object(splits, 'join', side_effect=lambda src, out, t: (joined.append(
                    [(Path(v).name, s, e, a) for v, s, e, a in src]), write(out))),                 unittest.mock.patch.object(media, 'probe', return_value={'duration': 1600, 'has_audio': True}),                 unittest.mock.patch.object(splits, 'propose') as propose:
            splits.run(self.store, SETTINGS, KEY)
        propose.assert_not_called()
        job = self.store.get(KEY)
        self.assertEqual((job['state'], job['result']['proposal'], job['result']['expires']), ('done', proposal, expires))
        self.assertEqual([(c['id'][0], c['state'], c['error']) for c in job['result']['cuts']],
                         [('a', 'done', None), ('b', 'done', None), ('c', 'failed', 'bad_length')])
        self.assertEqual(single, [(10, 70)])
        self.assertEqual(joined, [[('part-01.video', 1500, 1600, True), ('part-02.video', 0, 30, True)]])
        self.assertTrue(self.store.cut_path(KEY, 'a' * 16).exists())
        self.assertTrue(self.store.part_path(KEY, 2).exists())     # sources stay for later cuts

    def test_a_cut_made_before_is_not_cut_again(self):
        self.finished()
        self.store.cut_path(KEY, 'a' * 16).write_bytes(b'cut')
        self.store.request_cuts(KEY, [self.cut()])
        self.store.claim_next()
        with unittest.mock.patch.object(splits.clips, 'cut') as cut, \
                unittest.mock.patch.object(media, 'probe', return_value={'duration': 60, 'has_audio': True}):
            splits.run(self.store, SETTINGS, KEY)
        cut.assert_not_called()
        self.assertEqual(self.store.get(KEY)['result']['cuts'][0]['state'], 'done')

    def test_propose_again_redoes_only_the_proposal(self):
        self.finished({'state': 'failed', 'error': 'no_segments'})
        self.store.propose_again(KEY)
        self.assertNotIn('proposal', self.store.get(KEY)['result'])

    def test_same_key_with_other_parts_is_a_conflict(self):
        self.store.create(KEY, spec())
        with self.assertRaises(Conflict):
            self.store.create(KEY, spec(b'other'))


@unittest.skipUnless(HAS_FFMPEG, 'ffmpeg/ffprobe not available')
class RealPreview(unittest.TestCase):
    def test_preview_is_480p_with_sound_and_same_length(self):
        with tempfile.TemporaryDirectory() as tmp:
            video, out = Path(tmp) / 'source.mp4', Path(tmp) / 'preview.mp4'
            subprocess.run([media.BIN['ffmpeg'], '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=1280x720:r=25:d=20',
                            '-f', 'lavfi', '-i', 'sine=frequency=440:duration=20', '-c:v', 'libx264', '-c:a', 'aac',
                            str(video)], check=True)
            splits.preview(video, out, 2)
            info = media.probe(out)
            self.assertAlmostEqual(info['duration'], 20, delta=0.2)
            self.assertTrue(info['has_audio'])
            size = subprocess.run([media.BIN['ffprobe'], '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                                   'stream=width,height', '-of', 'csv=p=0', str(out)],
                                  check=True, capture_output=True, text=True).stdout.strip()
            self.assertEqual(size, '854,480')
            small = Path(tmp) / 'small.mp4'
            subprocess.run([media.BIN['ffmpeg'], '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=640x360:r=25:d=3',
                            '-c:v', 'libx264', str(small)], check=True)
            splits.preview(small, out, 2)                      # never enlarged; no audio is fine
            self.assertFalse(media.probe(out)['has_audio'])


@unittest.skipUnless(HAS_FFMPEG, 'ffmpeg/ffprobe not available')
class RealJoin(unittest.TestCase):
    def test_two_parts_become_one_video_with_sound(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second, out = Path(tmp) / 'a.mp4', Path(tmp) / 'b.mp4', Path(tmp) / 'cut.mp4'
            subprocess.run([media.BIN['ffmpeg'], '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=1280x720:r=25:d=12',
                            '-f', 'lavfi', '-i', 'sine=frequency=440:duration=12', '-c:v', 'libx264', '-c:a', 'aac',
                            str(first)], check=True)
            subprocess.run([media.BIN['ffmpeg'], '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=640x360:r=30:d=10',
                            '-c:v', 'libx264', str(second)], check=True)        # other size, no sound
            splits.join([(first, 5, 12, True), (second, 0, 6, False)], out, 2)
            info = media.probe(out)
            self.assertAlmostEqual(info['duration'], 13, delta=0.3)
            self.assertTrue(info['has_audio'])
            self.assertEqual(splits._size(out), (1280, 720))


@unittest.skipUnless(HAS_API, 'fastapi/httpx not available')
class Api(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        with unittest.mock.patch.dict(os.environ, {'WORKER_DATA_DIR': folder.name, 'WORKER_TOKEN': 't' * 32}):
            sys.modules.pop('review_worker.app', None)
            self.app = importlib.import_module('review_worker.app')
        from fastapi.testclient import TestClient
        self.http = TestClient(self.app.app)
        self.http.headers['Authorization'] = 'Bearer ' + 't' * 32

    def test_upload_start_and_seek_in_the_preview(self):
        base, data = '/v1/splits/' + KEY, b'0123456789'
        body = {'parts': [part(1, data)]}
        self.assertEqual(self.http.put(base, json={'parts': []}).status_code, 422)
        self.assertEqual(self.http.put(base, json=body).status_code, 200)
        self.assertEqual(self.http.put(base + '/parts/1', content=data,
                                       headers={'Content-Range': 'bytes 0-9/10'}).json()['parts']['1']['verified'], True)
        self.assertEqual(self.http.post(base + '/start').json()['state'], 'queued')
        self.assertEqual(self.http.get(base + '/previews/1').status_code, 404)
        self.app.split_store.preview_path(KEY, 1).write_bytes(b'mp4-bytes')
        self.app.split_store.finish(KEY, [{'number': 1, 'state': 'done', 'error': None}], 14)
        answer = self.http.get(base + '/previews/1', headers={'Range': 'bytes=4-'})
        self.assertEqual((answer.status_code, answer.content), (206, b'bytes'))
        self.assertEqual(self.http.get(base + '/previews/1', headers={'Authorization': 'x'}).status_code, 401)
        self.assertEqual(self.http.get('/v1/clips/' + KEY).status_code, 404)    # separate from highlight clips
        self.assertEqual(self.http.post(base + '/propose').json()['state'], 'queued')
        self.assertEqual(self.http.get(base + '/previews/1').status_code, 206)   # still served while proposing
        self.assertEqual(self.http.post(base + '/propose').json()['state'], 'queued')    # asked twice

    def test_cut_routes(self):
        base, data = '/v1/splits/' + KEY, b'0123456789'
        self.http.put(base, json={'parts': [part(1, data)]})
        self.http.put(base + '/parts/1', content=data, headers={'Content-Range': 'bytes 0-9/10'})
        self.http.post(base + '/start')
        cut = {'id': 'a' * 16, 'start_part': 1, 'start': 0, 'end_part': 1, 'end': 9}
        self.app.split_store.claim_next()
        self.assertEqual(self.http.post(base + '/cuts', json={'cuts': [cut]}).status_code, 409)     # running
        self.app.split_store.finish(KEY, [{'number': 1, 'state': 'done', 'error': None}], 14)
        self.assertEqual(self.http.post(base + '/cuts', json={'cuts': [dict(cut, start_part=2)]}).status_code, 422)
        self.assertEqual(self.http.post(base + '/cuts', json=[]).status_code, 422)
        self.assertEqual(self.http.post(base + '/cuts', json={'cuts': [cut]}).json()['state'], 'queued')
        self.assertEqual(self.http.get(base + '/cuts/' + 'a' * 16).status_code, 404)
        self.app.split_store.cut_path(KEY, 'a' * 16).write_bytes(b'cut-bytes')
        self.assertEqual(self.http.get(base + '/cuts/' + 'a' * 16).content, b'cut-bytes')
        self.assertEqual(self.http.get(base + '/cuts/..%2Fx').status_code, 404)
        self.assertEqual(self.http.get(base + '/cuts/' + 'A' * 16).status_code, 400)
        self.assertEqual(self.http.post('/v1/splits/split-1-0000000000000000/cuts', json={'cuts': [cut]}).status_code, 404)


if __name__ == '__main__':
    unittest.main()
