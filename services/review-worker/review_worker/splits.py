"""Speaking Test split (approved 15/12/2026): a light preview of every Drive part for the editor in Odoo.

Giáo vụ marks one segment per student while watching the preview. The source parts stay next to the
previews until the job expires, so cutting the segments later needs no second upload. Own folder, database and runner
thread (data_dir/splits), apart from reviews and clips.

AI proposal (16/12/2026, spec 'propose'): after the previews, Whisper + diarization find one segment per student
(split_ai). The previews are served while it runs; it waits for pipeline.HEAVY so it never runs beside a review.
A failed proposal leaves the previews usable. POST .../propose asks again on a finished job (sources still here).
"""
import json
import logging
import os
import shutil
import subprocess
import time

from . import clips, diarize, media, pipeline, split_ai
from .store import Store, validate_parts

_logger = logging.getLogger('review_worker')
PREVIEW_HEIGHT = 480
TRIES = 2


def validate_split_spec(spec):
    if not isinstance(spec, dict) or 'parts' not in spec or not set(spec) <= {'parts', 'propose'} or (
            'propose' in spec and not isinstance(spec['propose'], bool)):
        raise ValueError('spec')
    validate_parts(spec['parts'])
    return spec


class SplitStore(Store):
    validate = staticmethod(validate_split_spec)

    def preview_path(self, key, number):
        return self.job_dir(key) / ('preview-%02d.mp4' % number)

    def finish(self, key, previews, retention_days, proposal=None):
        now = time.time()
        done = all(item['state'] == 'done' for item in previews)
        failed = next((item['error'] for item in previews if item['state'] != 'done'), None)
        result = {'previews': previews, 'expires': now + retention_days * 86400}
        if proposal is not None:
            result['proposal'] = proposal
        self.update(key, state='done' if done else 'failed', stage='done', progress=1, finished=now, error=failed,
                    result=result)
        if not done:        # the editor needs every part; nothing is kept from a half result
            self.purge(key, keep_result=True)

    def propose_again(self, key):
        """Queue a finished job once more with the AI proposal on; previews are reused. False when not possible."""
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT state, purged, spec FROM jobs WHERE key=?', (key,)).fetchone()
            if not row or row['state'] != 'done' or row['purged']:
                db.execute('ROLLBACK')
                return False
            spec = dict(json.loads(row['spec']), propose=True)
            # 'created' restarts the 72-hour limit for unfinished jobs (ClipStore.expire).
            db.execute("UPDATE jobs SET state='queued', stage='queued', spec=?, finished=NULL, attempts=0, created=?, "
                       "updated=? WHERE key=?", (json.dumps(spec), time.time(), time.time(), key))
            db.execute('COMMIT')
        return True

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
    proposal = None
    if store.spec(key).get('propose') and all(item['state'] == 'done' for item in results):
        # Previews first: Odoo lets giáo vụ watch while the proposal runs (the job stays 'running').
        result = {'previews': results, 'expires': time.time() + settings.split_retention_days * 86400,
                  'proposal': {'state': 'running'}}
        store.update(key, stage='propose_wait', progress=0, result=result)
        proposal = propose(store, settings, key, numbers)
    store.finish(key, results, settings.split_retention_days, proposal)


def _asr(wav, out, settings):
    from .asr import transcribe
    media.atomic_json(out, transcribe(wav, settings, None, True))
    return True


def propose(store, settings, key, numbers):
    """{'state': 'done', 'segments': [...], 'voices': bool} or {'state': 'failed', 'error': code}.
    Transcripts are cached in the job folder, so a restart resumes; they go when the job expires."""
    folder = store.job_dir(key)
    try:
        with pipeline.HEAVY:
            store.update(key, stage='propose')
            parts, speakers = {}, {}
            for index, number in enumerate(numbers):
                store.update(key, progress=index / len(numbers))
                video = store.part_path(key, number)
                info = media.probe(video)
                asr_path, speakers_path = folder / ('asr-%02d.json' % number), folder / ('speakers-%02d.json' % number)
                need_diar = diarize.enabled(settings) and not speakers_path.exists()
                if info['has_audio'] and (not asr_path.exists() or need_diar):
                    wav = folder / ('part-%02d.wav' % number)
                    media.extract_audio(video, wav)
                    try:
                        if not asr_path.exists():
                            pipeline.isolated(_asr, wav, asr_path, settings)
                        if need_diar:
                            try:
                                pipeline.isolated(pipeline._diar, wav, speakers_path, settings)
                            except RuntimeError:    # no voices: the teacher's words alone still split the test
                                media.atomic_json(speakers_path, {'speakers': None, 'error': 'diarization_failed'})
                    finally:
                        wav.unlink(missing_ok=True)
                segments = media.read_json(asr_path)['segments'] if asr_path.exists() else []
                parts[number] = {'duration': info['duration'], 'segments': segments}
                speakers[number] = (media.read_json(speakers_path).get('speakers')
                                    if speakers_path.exists() else None)
        if not any(p['segments'] for p in parts.values()):
            return {'state': 'failed', 'error': 'no_speech'}
        found = split_ai.propose(parts, speakers)
        if not found['segments']:
            return {'state': 'failed', 'error': 'no_segments'}
        return dict(found, state='done')
    except (subprocess.SubprocessError, OSError, RuntimeError, ValueError, KeyError) as exc:
        _logger.warning('split job %s proposal failed: %s', key, type(exc).__name__)
        return {'state': 'failed', 'error': 'proposal_failed'}


def runner(store, settings):
    clips.runner(store, settings, job=run)

