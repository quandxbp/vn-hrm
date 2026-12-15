"""Speaking Test split (approved 15/12/2026): a light preview of every Drive part for the editor in Odoo.

Giáo vụ marks one segment per student while watching the preview. The source parts stay next to the
previews until the job expires, so cutting the segments later needs no second upload. No AI here,
only ffmpeg. Own folder, database and runner thread (data_dir/splits), apart from reviews and clips.
"""
import logging
import os
import shutil
import subprocess
import time

from . import clips, media
from .store import Store, validate_parts

_logger = logging.getLogger('review_worker')
PREVIEW_HEIGHT = 480
TRIES = 2


def validate_split_spec(spec):
    if not isinstance(spec, dict) or set(spec) != {'parts'}:
        raise ValueError('spec')
    validate_parts(spec['parts'])
    return spec


class SplitStore(Store):
    validate = staticmethod(validate_split_spec)

    def preview_path(self, key, number):
        return self.job_dir(key) / ('preview-%02d.mp4' % number)

    def finish(self, key, previews, retention_days):
        now = time.time()
        done = all(item['state'] == 'done' for item in previews)
        failed = next((item['error'] for item in previews if item['state'] != 'done'), None)
        self.update(key, state='done' if done else 'failed', stage='done', progress=1, finished=now, error=failed,
                    result={'previews': previews, 'expires': now + retention_days * 86400})
        if not done:        # the editor needs every part; nothing is kept from a half result
            self.purge(key, keep_result=True)

    expire = clips.ClipStore.expire


def preview(video, out, threads):
    """Small H.264/AAC MP4 that every browser plays and seeks (faststart). Never taller than the source."""
    tmp = out.with_suffix('.tmp')
    tmp.unlink(missing_ok=True)
    subprocess.run([media.BIN['ffmpeg'], '-nostdin', '-v', 'error', '-y', '-i', str(video),
                    '-map', '0:v:0', '-map', '0:a:0?', '-map_metadata', '-1',
                    '-vf', "scale=-2:'min(%d,trunc(ih/2)*2)'" % PREVIEW_HEIGHT, '-c:v', 'libx264', '-preset', 'veryfast',
                    '-crf', '30', '-g', '50', '-pix_fmt', 'yuv420p', '-threads', str(threads),
                    '-c:a', 'aac', '-b:a', '64k', '-ac', '1', '-movflags', '+faststart', '-f', 'mp4', str(tmp)],
                   timeout=4 * 3600, check=True, stderr=subprocess.DEVNULL)
    os.replace(tmp, out)


def _one(store, settings, key, number):
    out = store.preview_path(key, number)
    if not out.exists():     # a preview finished before a restart is reused
        media.probe(store.part_path(key, number))
        preview(store.part_path(key, number), out, settings.clip_threads)
    return {'state': 'done', 'error': None, 'size': out.stat().st_size, 'duration': media.probe(out)['duration']}


def run(store, settings, key):
    numbers = [part['number'] for part in store.spec(key)['parts']]
    results = []
    for index, number in enumerate(numbers):
        store.update(key, stage='preview', progress=index / len(numbers))
        result = {'state': 'failed', 'error': 'preview_failed'}
        for _ in range(TRIES):
            try:
                result = _one(store, settings, key, number)
                break
            except (subprocess.SubprocessError, OSError, RuntimeError, ValueError) as exc:
                _logger.warning('split job %s part %s failed: %s', key, number, type(exc).__name__)
                store.preview_path(key, number).unlink(missing_ok=True)
                if shutil.disk_usage(store.root).free < 1024 ** 3:
                    result = {'state': 'failed', 'error': 'disk'}
        results.append(dict(result, number=number))
        if result['state'] != 'done':
            break
    store.finish(key, results, settings.split_retention_days)


def runner(store, settings):
    clips.runner(store, settings, job=run)

