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


if __name__ == '__main__':
    unittest.main()
