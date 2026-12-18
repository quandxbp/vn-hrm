"""Speaking Test split (approved 15/12/2026): a light preview of every Drive part for the editor in Odoo.

Giáo vụ marks one segment per student while watching the preview. The source parts stay next to the
previews until the job expires, so cutting the segments later needs no second upload. Own folder, database and runner
thread (data_dir/splits), apart from reviews and clips.

AI proposal (16/12/2026, spec 'propose'): after the previews, Whisper + diarization find one segment per student
(split_ai). The previews are served while it runs; it waits for pipeline.HEAVY so it never runs beside a review.
A failed proposal leaves the previews usable. POST .../propose asks again on a finished job (sources still here).

Cut (step 2, 18/12/2026, POST .../cuts): one MP4 per student segment, cut from the sources kept here. A segment that
runs over the end of a part is joined with the start of the next one into one video. Each cut is named by the
id Odoo gives it (a hash of its marks), so asking again for the same marks reuses the file. Odoo fetches the
file and publishes it on YouTube; nothing leaves this machine on its own.
"""
import json
import logging
import math
import os
import re
import shutil
import subprocess
import time

from . import clips, diarize, media, pipeline, split_ai
from .store import Store, validate_parts

_logger = logging.getLogger('review_worker')
PREVIEW_HEIGHT = 480
TRIES = 2
MAX_CUTS, MIN_CUT, MAX_CUT = 200, 5, 30 * 60
CUT_ID = re.compile(r'[0-9a-f]{16}')


def _seconds(value):
    return type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 6 * 3600


def validate_cuts(cuts, numbers):
    """[{id, start_part, start, end_part, end}]: parts in the job, in order, start before end."""
    if not isinstance(cuts, list) or not 1 <= len(cuts) <= MAX_CUTS:
        raise ValueError('cuts')
    order = {number: index for index, number in enumerate(numbers)}
    for cut in cuts:
        if (not isinstance(cut, dict) or set(cut) != {'id', 'start_part', 'start', 'end_part', 'end'}
                or not isinstance(cut['id'], str) or not CUT_ID.fullmatch(cut['id'])
                or cut['start_part'] not in order or cut['end_part'] not in order
                or type(cut['start_part']) is not int or type(cut['end_part']) is not int
                or not _seconds(cut['start']) or not _seconds(cut['end'])
                or (order[cut['start_part']], cut['start']) >= (order[cut['end_part']], cut['end'])):
            raise ValueError('cut')
    if len({cut['id'] for cut in cuts}) != len(cuts):
        raise ValueError('cut')
    return cuts


def validate_split_spec(spec):
    if not isinstance(spec, dict) or 'parts' not in spec or not set(spec) <= {'parts', 'propose', 'cuts'} or (
            'propose' in spec and not isinstance(spec['propose'], bool)):
        raise ValueError('spec')
    numbers = validate_parts(spec['parts'])
    if 'cuts' in spec:
        validate_cuts(spec['cuts'], numbers)
    return spec


class SplitStore(Store):
    validate = staticmethod(validate_split_spec)

    def preview_path(self, key, number):
        return self.job_dir(key) / ('preview-%02d.mp4' % number)

    def cut_path(self, key, cut_id):
        return self.job_dir(key) / ('cut-%s.mp4' % cut_id)

    def finish(self, key, previews, retention_days, proposal=None, cuts=None):
        now = time.time()
        done = all(item['state'] == 'done' for item in previews)
        failed = next((item['error'] for item in previews if item['state'] != 'done'), None)
        # A job asked again (proposal, cuts) keeps the deadline of its first finish: the sources go on time.
        before = json.loads(self.row(key)['result'] or 'null') or {}
        result = {'previews': previews, 'expires': before.get('expires') or now + retention_days * 86400}
        if proposal is not None:
            result['proposal'] = proposal
        if cuts:
            result['cuts'] = cuts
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
            self._requeue(db, key, spec, drop='proposal')
        return True

    def request_cuts(self, key, cuts):
        """Queue a finished job to cut these segments (the cuts asked before are kept). 'busy' while it runs,
        False when its sources are gone. Raises ValueError for a bad list."""
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT state, purged, spec FROM jobs WHERE key=?', (key,)).fetchone()
            if not row or row['purged'] or row['state'] not in ('done', 'queued', 'running'):
                db.execute('ROLLBACK')
                return False
            spec = json.loads(row['spec'])
            try:
                validate_cuts(cuts, [part['number'] for part in spec['parts']])
            except ValueError:
                db.execute('ROLLBACK')
                raise
            known = {cut['id']: cut for cut in spec.get('cuts') or []}
            if all(cut['id'] in known for cut in cuts) and row['state'] != 'done':
                db.execute('ROLLBACK')
                return True     # asked again after a lost answer: already on its way
            if row['state'] == 'running':
                db.execute('ROLLBACK')
                return 'busy'   # the runner read the spec already; Odoo asks again in a minute
            known.update((cut['id'], cut) for cut in cuts)
            if len(known) > MAX_CUTS:
                db.execute('ROLLBACK')
                raise ValueError('cuts')
            spec['cuts'] = list(known.values())
            if row['state'] == 'queued':
                db.execute('UPDATE jobs SET spec=?, updated=? WHERE key=?', (json.dumps(spec), time.time(), key))
                db.execute('COMMIT')
            else:
                self._requeue(db, key, spec)
        return True

    @staticmethod
    def _requeue(db, key, spec, drop=None):
        """Inside BEGIN IMMEDIATE: back to the queue with this spec. `drop` removes a result key to redo it."""
        result = db.execute('SELECT result FROM jobs WHERE key=?', (key,)).fetchone()['result']
        result = json.loads(result) if result else None
        if result and drop:
            result.pop(drop, None)
        # 'created' restarts the 72-hour limit for unfinished jobs (ClipStore.expire).
        db.execute("UPDATE jobs SET state='queued', stage='queued', spec=?, result=?, finished=NULL, attempts=0, "
                   "created=?, updated=? WHERE key=?", (json.dumps(spec), json.dumps(result) if result else None,
                                                        time.time(), time.time(), key))
        db.execute('COMMIT')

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
    spec = store.spec(key)
    numbers = [part['number'] for part in spec['parts']]
    before = json.loads(store.row(key)['result'] or 'null') or {}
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
    ready = all(item['state'] == 'done' for item in results)
    cuts = make_cuts(store, settings, key, spec, results) if ready and spec.get('cuts') else None
    proposal = before.get('proposal')
    if spec.get('propose') and ready and (proposal or {}).get('state') in (None, 'running'):
        # Previews first: Odoo lets giáo vụ watch while the proposal runs (the job stays 'running').
        result = {'previews': results, 'expires': before.get('expires') or time.time()
                  + settings.split_retention_days * 86400, 'proposal': {'state': 'running'}}
        if cuts:
            result['cuts'] = cuts
        store.update(key, stage='propose_wait', progress=0, result=result)
        proposal = propose(store, settings, key, numbers)
    store.finish(key, results, settings.split_retention_days, proposal, cuts)


def pieces(cut, order, durations):
    """[(part, start, end)] of one segment over the parts in order; a middle part is taken whole."""
    first, last = order.index(cut['start_part']), order.index(cut['end_part'])
    out = []
    for index in range(first, last + 1):
        number = order[index]
        start = cut['start'] if index == first else 0
        end = min(cut['end'] if index == last else durations[number], durations[number])
        if end - start >= 0.5:      # a sliver at a joint is dropped
            out.append((number, start, end))
    return out


def _size(video):
    out = subprocess.run([media.BIN['ffprobe'], '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                          'stream=width,height', '-of', 'json', str(video)],
                         capture_output=True, text=True, timeout=120, check=True)
    stream = json.loads(out.stdout)['streams'][0]
    return int(stream['width']) // 2 * 2, int(stream['height']) // 2 * 2


def join(sources, out, threads):
    """Cut several (video, start, end, has_audio) pieces and join them into one MP4. Every piece is scaled into
    the frame of the first one; a piece without sound gets silence, so the sound stays in step."""
    width, height = _size(sources[0][0])
    tmp = out.with_suffix('.tmp')
    tmp.unlink(missing_ok=True)
    command, graph, labels = [media.BIN['ffmpeg'], '-nostdin', '-v', 'error', '-y'], [], ''
    for index, (video, start, end, has_audio) in enumerate(sources):
        command += ['-ss', str(start), '-t', str(end - start), '-i', str(video)]
        graph.append('[%d:v:0]scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2,'
                     'setsar=1,fps=30,setpts=PTS-STARTPTS[v%d]' % (index, width, height, width, height, index))
        if has_audio:
            graph.append('[%d:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a%d]'
                         % (index, index))
        else:
            graph.append('anullsrc=channel_layout=stereo:sample_rate=48000,atrim=duration=%s[a%d]'
                         % (end - start, index))
        labels += '[v%d][a%d]' % (index, index)
    graph.append('%sconcat=n=%d:v=1:a=1[v][a]' % (labels, len(sources)))
    command += ['-filter_complex', ';'.join(graph), '-map', '[v]', '-map', '[a]', '-map_metadata', '-1',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-threads', str(threads),
                '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', '-f', 'mp4', str(tmp)]
    subprocess.run(command, timeout=3600, check=True, stderr=subprocess.DEVNULL)
    os.replace(tmp, out)


def _cut_one(store, settings, key, cut, order, info):
    out = store.cut_path(key, cut['id'])
    if not out.exists():        # cut before a restart, or the same marks asked again
        for number in order:
            if number not in info:
                info[number] = media.probe(store.part_path(key, number))
        durations = {number: info[number]['duration'] for number in info}
        if cut['end'] > durations[cut['end_part']] + 1:
            return {'state': 'failed', 'error': 'outside_video'}
        found = pieces(cut, order, durations)
        length = sum(end - start for _number, start, end in found)
        if not MIN_CUT <= length <= MAX_CUT + 1:
            return {'state': 'failed', 'error': 'bad_length'}
        if len(found) == 1:
            number, start, end = found[0]
            clips.cut(store.part_path(key, number), out, start, end, settings.clip_threads)
        else:
            join([(store.part_path(key, number), start, end, info[number]['has_audio'])
                  for number, start, end in found], out, settings.clip_threads)
    return {'state': 'done', 'error': None, 'size': out.stat().st_size, 'duration': media.probe(out)['duration']}


def make_cuts(store, settings, key, spec, previews):
    """[{id, state, error, size, duration}] for every cut in the spec; a failed one does not stop the others."""
    order, info, results = [part['number'] for part in spec['parts']], {}, []
    for index, cut in enumerate(spec['cuts']):
        store.update(key, stage='cutting', progress=index / len(spec['cuts']))
        result = {'state': 'failed', 'error': 'cut_failed'}
        for _ in range(TRIES):
            try:
                result = _cut_one(store, settings, key, cut, order, info)
                break
            except (subprocess.SubprocessError, OSError, RuntimeError, ValueError, KeyError, IndexError) as exc:
                _logger.warning('split job %s cut %s failed: %s', key, cut['id'], type(exc).__name__)
                store.cut_path(key, cut['id']).unlink(missing_ok=True)
                if shutil.disk_usage(store.root).free < 1024 ** 3:
                    result = {'state': 'failed', 'error': 'disk'}
        results.append(dict(result, id=cut['id']))
    return results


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

