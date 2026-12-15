"""Cut the clips a manager picked in Odoo ("Tạo Video Highlight"). No AI here, only ffmpeg.

Kept apart from the review jobs: own folder and database (data_dir/clips), own runner thread, so a
two-minute clip never waits for a 40-minute review. The source video is deleted as soon as the clips
are cut; the clips stay for `clip_retention_days` and are then removed by expire().
"""
import json
import logging
import os
import shutil
import subprocess
import time

from . import media
from .store import Store, validate_parts

_logger = logging.getLogger('review_worker')
MAX_CLIPS, MIN_SECONDS, MAX_SECONDS = 5, 5, 600
UNFINISHED_HOURS = 72
TRIES = 2


def validate_clip_spec(spec):
    if not isinstance(spec, dict) or set(spec) != {'parts', 'clips'}:
        raise ValueError('spec')
    numbers = validate_parts(spec['parts'])
    clips = spec['clips']
    if not isinstance(clips, list) or not 1 <= len(clips) <= MAX_CLIPS:
        raise ValueError('clips')
    for clip in clips:
        if (not isinstance(clip, dict) or set(clip) != {'id', 'part', 'start', 'end'}
                or any(type(value) is not int for value in clip.values())
                or not 1 <= clip['id'] <= 99 or clip['part'] not in numbers or clip['start'] < 0
                or not MIN_SECONDS <= clip['end'] - clip['start'] <= MAX_SECONDS):
            raise ValueError('clip')
    if len({clip['id'] for clip in clips}) != len(clips):
        raise ValueError('clip')
    return spec


class ClipStore(Store):
    validate = staticmethod(validate_clip_spec)

    def clip_path(self, key, clip_id):
        return self.job_dir(key) / ('clip-%02d.mp4' % clip_id)

    def finish(self, key, clips, retention_days):
        now = time.time()
        done = any(clip['state'] == 'done' for clip in clips)
        self.update(key, state='done' if done else 'failed', stage='done', progress=1, finished=now,
                    error=None if done else clips[0]['error'],
                    result={'clips': clips, 'expires': now + retention_days * 86400})
        self.drop_media(key)
        if not done:
            self.purge(key, keep_result=True)

    def expire(self, *_args):
        now = time.time()
        with self.db() as db:
            rows = db.execute('SELECT key, state, created, result FROM jobs WHERE purged=0').fetchall()
        count = 0
        for row in rows:
            if row['state'] == 'done':
                old = now >= json.loads(row['result'])['expires']
            else:
                old = row['created'] < now - UNFINISHED_HOURS * 3600
                if old and row['state'] in ('receiving', 'queued', 'running'):
                    self.update(row['key'], state='failed', error='expired', finished=now)
            if old:
                shutil.rmtree(self.job_dir(row['key']), ignore_errors=True)
                if self.job_dir(row['key']).exists():
                    continue    # Windows: a manager is downloading it right now; next round
                self.purge(row['key'])
                count += 1
        return count


def cut(video, out, start, end, threads):
    """Re-encode so the clip starts and ends on the requested second, not on the nearest key frame."""
    tmp = out.with_suffix('.tmp')
    tmp.unlink(missing_ok=True)
    subprocess.run([media.BIN['ffmpeg'], '-nostdin', '-v', 'error', '-y', '-ss', str(start), '-i', str(video),
                    '-t', str(end - start), '-map', '0:v:0', '-map', '0:a:0?', '-map_metadata', '-1',
                    '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                    '-pix_fmt', 'yuv420p', '-threads', str(threads), '-c:a', 'aac', '-b:a', '128k',
                    '-movflags', '+faststart', '-f', 'mp4', str(tmp)],
                   timeout=3600, check=True, stderr=subprocess.DEVNULL)
    os.replace(tmp, out)


def _one(store, settings, key, clip, durations):
    """(state fields) of one clip. A clip already cut before a restart is reused."""
    out = store.clip_path(key, clip['id'])
    video = store.part_path(key, clip['part'])
    if not out.exists():
        if clip['part'] not in durations:
            durations[clip['part']] = media.probe(video)['duration']
        if clip['end'] > durations[clip['part']] + 1:
            return {'state': 'failed', 'error': 'outside_video'}
        cut(video, out, clip['start'], clip['end'], settings.clip_threads)
    return {'state': 'done', 'error': None, 'size': out.stat().st_size, 'duration': media.probe(out)['duration']}


def run(store, settings, key):
    spec, durations, results = store.spec(key), {}, []
    for index, clip in enumerate(spec['clips']):
        store.update(key, stage='cutting', progress=index / len(spec['clips']))
        result = {'state': 'failed', 'error': 'cut_failed'}
        for _ in range(TRIES):
            try:
                result = _one(store, settings, key, clip, durations)
                break
            except (subprocess.SubprocessError, OSError, RuntimeError, ValueError) as exc:
                _logger.warning('clip job %s clip %s failed: %s', key, clip['id'], type(exc).__name__)
                store.clip_path(key, clip['id']).unlink(missing_ok=True)
                if shutil.disk_usage(store.root).free < 1024 ** 3:
                    result = {'state': 'failed', 'error': 'disk'}
        results.append(dict(result, id=clip['id']))
    store.finish(key, results, settings.clip_retention_days)


def runner(store, settings, job=None):
    """Sequential runner for one store; `job` is the step function (default: cut highlight clips)."""
    job = job or run
    last_expire = 0
    while True:
        try:
            if time.time() - last_expire > 600:
                store.expire()
                last_expire = time.time()
            key = store.claim_next()
            if not key:
                time.sleep(5)
            elif store.row(key)['attempts'] > settings.max_attempts:     # the process died on it repeatedly
                store.update(key, state='failed', error='attempts', finished=time.time())
                store.purge(key)
            else:
                job(store, settings, key)
        except Exception:  # noqa: BLE001
            _logger.exception('%s runner loop error', store.root.name)
            time.sleep(30)
