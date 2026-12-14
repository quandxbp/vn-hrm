"""Highlight clips: spec, retention, isolation from review jobs, API and (when available) a real cut.

The API tests need fastapi + httpx, the real cut needs ffmpeg/ffprobe (FFMPEG_BIN/FFPROBE_BIN or PATH)."""
import hashlib
import importlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from review_worker import clips, media  # noqa: E402
from review_worker.store import Conflict, Store  # noqa: E402

KEY = 'clip-1-0123456789abcdef'
SETTINGS = types.SimpleNamespace(clip_threads=2, clip_retention_days=30, max_attempts=3)
HAS_FFMPEG = bool(shutil.which(media.BIN['ffmpeg']) and shutil.which(media.BIN['ffprobe']))
try:
    import fastapi  # noqa: F401
    import httpx  # noqa: F401
    HAS_API = True
except ImportError:
    HAS_API = False


def spec(data=b'video', **changes):
    return dict({'parts': [{'number': 2, 'size': len(data), 'md5': hashlib.md5(data).hexdigest()}],
                 'clips': [{'id': 1, 'part': 2, 'start': 10, 'end': 70}, {'id': 2, 'part': 2, 'start': 100, 'end': 130}]},
                **changes)


def clip(**changes):
    return dict({'id': 1, 'part': 2, 'start': 10, 'end': 70}, **changes)


class ClipJobs(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.store = clips.ClipStore(self.root / 'clips')

    def queued(self, data=b'video', **changes):
        self.store.create(KEY, spec(data, **changes))
        self.store.part_path(KEY, 2).write_bytes(data)
        self.store.mark_verified(KEY, 2)
        self.store.start(KEY)
        self.assertEqual(self.store.claim_next(), KEY)

    def test_spec_rejects_bad_clips(self):
        self.assertTrue(clips.validate_clip_spec(spec()))
        for bad in ([], [clip(end=12)], [clip(end=10 + 601)], [clip(part=1)], [clip(start=-1)], [clip(start='10')],
                    [clip(), clip()], [clip(id=n) for n in range(1, 7)], [clip(id=True)]):
            with self.assertRaises(ValueError):
                clips.validate_clip_spec(spec(clips=bad))

    def test_one_bad_clip_does_not_lose_the_other_and_the_source_is_deleted(self):
        def cut(video, out, start, end, threads):
            if start == 100:
                raise subprocess.CalledProcessError(1, 'ffmpeg')
            out.write_bytes(b'mp4')
        self.queued()
        with unittest.mock.patch.object(clips, 'cut', side_effect=cut) as cutter, \
                unittest.mock.patch.object(media, 'probe', return_value={'duration': 1800}):
            clips.run(self.store, SETTINGS, KEY)
        job = self.store.get(KEY)
        self.assertEqual([(c['id'], c['state'], c['error']) for c in job['result']['clips']],
                         [(1, 'done', None), (2, 'failed', 'cut_failed')])
        self.assertEqual((job['state'], cutter.call_count), ('done', 3))          # the bad one was tried twice
        self.assertTrue(self.store.clip_path(KEY, 1).exists())
        self.assertFalse(self.store.part_path(KEY, 2).exists())

    def test_clip_outside_the_video_and_total_failure(self):
        self.queued()
        with unittest.mock.patch.object(clips, 'cut') as cutter, \
                unittest.mock.patch.object(media, 'probe', return_value={'duration': 5}):
            clips.run(self.store, SETTINGS, KEY)
        job = self.store.get(KEY)
        self.assertEqual((job['state'], job['error'], cutter.called), ('failed', 'outside_video', False))
        self.assertFalse(self.store.job_dir(KEY).exists())

    def test_restart_reuses_finished_clips(self):
        self.queued()
        self.store.clip_path(KEY, 1).write_bytes(b'mp4')
        with unittest.mock.patch.object(clips, 'cut', side_effect=lambda v, out, *a: out.write_bytes(b'x')) as cutter, \
                unittest.mock.patch.object(media, 'probe', return_value={'duration': 1800}):
            clips.run(self.store, SETTINGS, KEY)
        self.assertEqual(cutter.call_count, 1)

    def test_retention_is_counted_from_the_finished_clip_and_reviews_are_separate(self):
        review = Store(self.root)
        self.assertIsNone(review.row(KEY))
        self.queued()
        self.assertIsNone(review.claim_next())
        self.store.clip_path(KEY, 1).write_bytes(b'mp4')
        self.store.finish(KEY, [{'id': 1, 'state': 'done', 'error': None}], 30)
        self.store.update(KEY, created=time.time() - 20 * 86400)
        review.expire(72)
        self.assertEqual(self.store.expire(), 0)
        self.assertTrue(self.store.clip_path(KEY, 1).exists())
        self.store.update(KEY, result={'clips': [], 'expires': time.time() - 1})
        self.assertEqual(self.store.expire(), 1)
        self.assertFalse(self.store.job_dir(KEY).exists())
        self.assertTrue(self.store.get(KEY)['purged'])
        self.assertEqual(self.store.expire(), 0)

    def test_unfinished_upload_is_dropped_after_three_days(self):
        self.store.create(KEY, spec())
        self.assertEqual(self.store.expire(), 0)
        self.store.update(KEY, created=time.time() - 73 * 3600)
        self.store.expire()
        self.assertEqual((self.store.get(KEY)['state'], self.store.get(KEY)['error']), ('failed', 'expired'))

    def test_same_key_with_other_clips_is_a_conflict(self):
        self.store.create(KEY, spec())
        with self.assertRaises(Conflict):
            self.store.create(KEY, spec(clips=[clip(end=71)]))


@unittest.skipUnless(HAS_FFMPEG, 'ffmpeg/ffprobe not available')
class RealCut(unittest.TestCase):
    def test_clip_keeps_picture_and_sound_and_starts_on_the_requested_second(self):
        with tempfile.TemporaryDirectory() as tmp:
            video, out = Path(tmp) / 'source.mp4', Path(tmp) / 'clip.mp4'
            # Black until 00:37, white afterwards; key frames 25 s apart, so a stream copy would be wrong.
            subprocess.run([media.BIN['ffmpeg'], '-v', 'error', '-f', 'lavfi', '-i',
                            "color=black:s=641x361:r=25:d=90,format=yuv444p,drawbox=c=white:t=fill:enable='gte(t,37)'",
                            '-f', 'lavfi', '-i', 'sine=frequency=440:duration=90', '-c:v', 'libx264', '-g', '625',
                            '-keyint_min', '625', '-sc_threshold', '0', '-c:a', 'aac', str(video)], check=True)
            clips.cut(video, out, 35, 50, 2)
            info = media.probe(out)
            self.assertAlmostEqual(info['duration'], 15, delta=0.1)
            self.assertTrue(info['has_audio'])
            raw = subprocess.run([media.BIN['ffmpeg'], '-v', 'error', '-i', str(out), '-vf', 'scale=1:1', '-f',
                                  'rawvideo', '-pix_fmt', 'gray', '-'], check=True, capture_output=True).stdout
            first_white = next(i for i, value in enumerate(raw) if value > 128)
            self.assertAlmostEqual(first_white / 25, 2, delta=0.05)
            self.assertFalse(out.with_suffix('.tmp').exists())


@unittest.skipUnless(HAS_API, 'fastapi/httpx not available')
class Api(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        with unittest.mock.patch.dict(os.environ, {'WORKER_DATA_DIR': folder.name, 'WORKER_TOKEN': 't' * 32}):
            sys.modules.pop('review_worker.app', None)
            self.app = importlib.import_module('review_worker.app')
        from fastapi.testclient import TestClient
        self.http = TestClient(self.app.app)     # no "with": the runners stay off
        self.http.headers['Authorization'] = 'Bearer ' + 't' * 32

    def send(self, base, data, start=0, end=None):
        end = len(data) if end is None else end
        return self.http.put(base + '/parts/2', content=data[start:end],
                             headers={'Content-Range': 'bytes %d-%d/%d' % (start, end - 1, len(data))})

    def test_upload_start_and_download(self):
        base, data = '/v1/clips/' + KEY, b'0123456789'
        self.assertEqual(self.http.get(base).status_code, 404)
        self.assertEqual(self.http.put(base, json=spec(data, clips=[])).status_code, 422)
        self.assertEqual(self.http.put(base, json=spec(data)).status_code, 200)
        self.assertEqual(self.send(base, data, 0, 4).json()['parts']['2']['received'], 4)
        self.assertEqual(self.send(base, data, 6).json(), {'error': 'offset', 'received': 4})
        self.assertEqual(self.http.post(base + '/start').status_code, 409)
        self.assertTrue(self.send(base, data, 4).json()['parts']['2']['verified'])
        self.assertEqual(self.http.post(base + '/start').json()['state'], 'queued')
        self.assertEqual(self.http.get(base + '/files/1').status_code, 404)
        self.app.clip_store.clip_path(KEY, 1).write_bytes(b'mp4-bytes')
        self.app.clip_store.finish(KEY, [{'id': 1, 'state': 'done', 'error': None}], 30)
        answer = self.http.get(base + '/files/1')
        self.assertEqual((answer.status_code, answer.content), (200, b'mp4-bytes'))
        self.assertEqual(self.http.get(base + '/files/1', headers={'Range': 'bytes=4-'}).content, b'bytes')
        self.assertEqual(self.http.get(base + '/files/2').status_code, 404)
        self.assertEqual(self.http.get(base + '/files/1', headers={'Authorization': 'x'}).status_code, 401)
        self.assertEqual(self.http.get('/v1/jobs/' + KEY).status_code, 404)

    def test_review_and_clip_uploads_do_not_block_each_other(self):
        """Both requests are open at once and their bytes arrive interleaved over a real socket."""
        import socket
        import uvicorn
        data = b'x' * 20
        review = {'roster': [], 'planned_minutes': 30, 'prompt_version': '2.1', 'parts': spec(data)['parts']}
        self.http.put('/v1/clips/' + KEY, json=spec(data))
        self.http.put('/v1/jobs/' + KEY, json=review)
        self.app.app.router.on_startup.clear()
        server = uvicorn.Server(uvicorn.Config(self.app.app, port=0, log_level='error'))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            time.sleep(0.02)
        port = server.servers[0].sockets[0].getsockname()[1]
        socks = []
        for kind in ('jobs', 'clips'):
            sock = socket.create_connection(('127.0.0.1', port), timeout=10)
            sock.sendall(('PUT /v1/%s/%s/parts/2 HTTP/1.1\r\nHost: x\r\nAuthorization: Bearer %s\r\nConnection: close\r\n'
                          'Content-Range: bytes 0-19/20\r\nContent-Length: 20\r\n\r\n' % (kind, KEY, 't' * 32)).encode()
                         + data[:10])
            socks.append(sock)
            time.sleep(0.3)
        for sock in socks:
            sock.sendall(data[10:])
        for sock in socks:
            answer = b''
            while block := sock.recv(65536):
                answer += block
            self.assertIn(b' 200 ', answer.split(b'\r\n')[0])
            self.assertTrue(json.loads(answer.split(b'\r\n\r\n', 1)[1])['parts']['2']['verified'])
            sock.close()
        server.should_exit = True
        thread.join(10)


if __name__ == '__main__':
    unittest.main()
