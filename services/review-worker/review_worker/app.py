"""HTTP API for Odoo. Every call is idempotent and keyed by the job key Odoo checkpoints first.

PUT    /v1/jobs/{key}                 create (same spec -> same job; other spec -> 409)
GET    /v1/jobs/{key}                 state, progress, per-part received bytes, result when done
PUT    /v1/jobs/{key}/parts/{n}       append bytes; header Content-Range: bytes a-b/total, a must equal received
POST   /v1/jobs/{key}/start           queue once all parts are verified (idempotent)
POST   /v1/jobs/{key}/ack             Odoo stored the result: purge files, keep receipt
DELETE /v1/jobs/{key}                 cancel and purge
PUT/GET/parts/start on /v1/clips/{key} work the same for highlight clips (spec: parts + clips);
GET    /v1/clips/{key}/files/{id}     one cut MP4, until it expires
PUT/GET/parts/start on /v1/splits/{key} the same for a Speaking Test split (spec: parts, optional propose);
GET    /v1/splits/{key}/previews/{n}  480p preview of part n for the editor, until it expires
POST   /v1/splits/{key}/propose       run the AI segment proposal on a finished split (previews reused)
POST   /v1/splits/{key}/cuts          cut these segments ({'cuts': [...]}) from the sources kept by the split
GET    /v1/splits/{key}/cuts/{id}     one cut MP4 (one student), until the split expires
GET    /healthz                       liveness, no auth
"""
import hashlib
import hmac
import logging
import re
import shutil
import threading
import time
from datetime import datetime

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse

from . import PIPELINE_VERSION, clips, splits
from .config import load
from .pipeline import HEAVY, Cancelled, Pipeline, after_failure, quota_until
from .store import KEY, Conflict, Store

_logger = logging.getLogger('review_worker')
RANGE = re.compile(r'bytes ([0-9]+)-([0-9]+)/([0-9]+)')
MAX_CHUNK = 64 * 1024 ** 2

settings = load()
store = Store(settings.data_dir)
clip_store = clips.ClipStore(settings.data_dir / 'clips')
split_store = splits.SplitStore(settings.data_dir / 'splits')
app = FastAPI(title='Kim review worker', docs_url=None, redoc_url=None, openapi_url=None)
upload_lock = threading.Lock()


def auth(authorization: str = Header(default='')):
    expected = 'Bearer ' + settings.token
    if not settings.token or not hmac.compare_digest(authorization.encode(), expected.encode()):
        raise HTTPException(401, 'unauthorized')


def job_or_404(key, where=store):
    if not KEY.fullmatch(key):
        raise HTTPException(400, 'key')
    job = where.get(key)
    if not job:
        raise HTTPException(404, 'not_found')
    return job


@app.get('/healthz')
def health():
    return {'ok': True, 'pipeline_version': PIPELINE_VERSION, 'backend': settings.synth_backend}


async def create_job(where, key, request):
    try:
        return where.create(key, await request.json())
    except Conflict as exc:
        raise HTTPException(409, str(exc))
    except ValueError as exc:
        raise HTTPException(422, str(exc))


async def receive(where, key, number, request, content_range):
    job = job_or_404(key, where)
    if job['state'] != 'receiving':
        raise HTTPException(409, 'not_receiving')
    part = next((p for p in where.spec(key)['parts'] if p['number'] == number), None)
    if not part:
        raise HTTPException(404, 'part')
    if job['parts'][str(number)]['verified']:
        return job  # retried final chunk after a lost response
    match = RANGE.fullmatch(content_range)
    if not match:
        raise HTTPException(400, 'content_range')
    start, end, total = map(int, match.groups())
    if total != part['size'] or end < start or end >= total or end - start + 1 > MAX_CHUNK:
        raise HTTPException(400, 'content_range')
    # Read the body before taking the lock: waiting for the network while holding it would block the
    # event loop for good as soon as a review and a clip job upload at the same time.
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > end - start + 1:
            raise HTTPException(400, 'length')
    if len(data) != end - start + 1:
        raise HTTPException(400, 'length')
    return await run_in_threadpool(append, where, key, part, start, end, data)


def append(where, key, part, start, end, data):
    number = part['number']
    path = where.part_path(key, number)
    with upload_lock:
        received = path.stat().st_size if path.exists() else 0
        if start != received:
            # Client resumes from GET .../parts[n].received
            return JSONResponse({'error': 'offset', 'received': received}, status_code=409)
        if shutil.disk_usage(path.parent).free < len(data) + 2 * 1024 ** 3:
            raise HTTPException(507, 'disk')
        with path.open('ab') as output:
            output.write(data)
        if end + 1 == part['size']:
            digest = hashlib.md5()
            with path.open('rb') as source:
                for block in iter(lambda: source.read(8 * 1024 ** 2), b''):
                    digest.update(block)
            if digest.hexdigest() != part['md5']:
                path.unlink(missing_ok=True)
                raise HTTPException(422, 'md5')
            where.mark_verified(key, number)
    return where.get(key)


def start_job(where, key):
    job_or_404(key, where)
    try:
        return where.start(key)
    except Conflict as exc:
        raise HTTPException(409, str(exc))


@app.put('/v1/jobs/{key}', dependencies=[Depends(auth)])
async def create(key: str, request: Request):
    return await create_job(store, key, request)


@app.get('/v1/jobs/{key}', dependencies=[Depends(auth)])
def status(key: str):
    return job_or_404(key)


@app.put('/v1/jobs/{key}/parts/{number}', dependencies=[Depends(auth)])
async def upload(key: str, number: int, request: Request, content_range: str = Header(default='')):
    return await receive(store, key, number, request, content_range)


@app.post('/v1/jobs/{key}/start', dependencies=[Depends(auth)])
def start(key: str):
    return start_job(store, key)


# ----------------------------------------------------------------- highlight clips
@app.put('/v1/clips/{key}', dependencies=[Depends(auth)])
async def clip_create(key: str, request: Request):
    return await create_job(clip_store, key, request)


@app.get('/v1/clips/{key}', dependencies=[Depends(auth)])
def clip_status(key: str):
    return job_or_404(key, clip_store)


@app.put('/v1/clips/{key}/parts/{number}', dependencies=[Depends(auth)])
async def clip_upload(key: str, number: int, request: Request, content_range: str = Header(default='')):
    return await receive(clip_store, key, number, request, content_range)


@app.post('/v1/clips/{key}/start', dependencies=[Depends(auth)])
def clip_start(key: str):
    return start_job(clip_store, key)


@app.get('/v1/clips/{key}/files/{clip_id}', dependencies=[Depends(auth)])
def clip_file(key: str, clip_id: int):
    job = job_or_404(key, clip_store)
    path = clip_store.clip_path(key, clip_id)
    if job['state'] != 'done' or job['purged'] or not path.exists():
        raise HTTPException(404, 'clip')
    return FileResponse(path, media_type='video/mp4')


# ----------------------------------------------------------------- speaking test split
@app.put('/v1/splits/{key}', dependencies=[Depends(auth)])
async def split_create(key: str, request: Request):
    return await create_job(split_store, key, request)


@app.get('/v1/splits/{key}', dependencies=[Depends(auth)])
def split_status(key: str):
    return job_or_404(key, split_store)


@app.put('/v1/splits/{key}/parts/{number}', dependencies=[Depends(auth)])
async def split_upload(key: str, number: int, request: Request, content_range: str = Header(default='')):
    return await receive(split_store, key, number, request, content_range)


@app.post('/v1/splits/{key}/start', dependencies=[Depends(auth)])
def split_start(key: str):
    return start_job(split_store, key)


@app.get('/v1/splits/{key}/previews/{number}', dependencies=[Depends(auth)])
def split_preview(key: str, number: int):
    job = job_or_404(key, split_store)
    path = split_store.preview_path(key, number)
    # While the AI proposal runs the job is 'running' (or 'queued' when asked again); previews are atomic files.
    if job['state'] not in ('done', 'running', 'queued') or job['purged'] or not path.exists():
        raise HTTPException(404, 'preview')
    return FileResponse(path, media_type='video/mp4')


@app.post('/v1/splits/{key}/propose', dependencies=[Depends(auth)])
def split_propose(key: str):
    job = job_or_404(key, split_store)
    if job['state'] in ('queued', 'running'):     # asked twice (a lost answer): it is on its way
        return job
    if not split_store.propose_again(key):
        raise HTTPException(409, 'not_done')
    return split_store.get(key)


@app.post('/v1/splits/{key}/cuts', dependencies=[Depends(auth)])
async def split_cuts(key: str, request: Request):
    job_or_404(key, split_store)
    try:
        body = await request.json()
        answer = split_store.request_cuts(key, body.get('cuts') if isinstance(body, dict) else None)
    except ValueError as exc:
        raise HTTPException(422, str(exc) or 'cuts')
    if answer == 'busy':
        raise HTTPException(409, 'busy')
    if not answer:
        raise HTTPException(409, 'not_done')
    return split_store.get(key)


@app.get('/v1/splits/{key}/cuts/{cut_id}', dependencies=[Depends(auth)])
def split_cut(key: str, cut_id: str):
    job = job_or_404(key, split_store)
    if not splits.CUT_ID.fullmatch(cut_id):
        raise HTTPException(400, 'cut')
    path = split_store.cut_path(key, cut_id)
    if job['purged'] or not path.exists():      # files are written whole (tmp + rename)
        raise HTTPException(404, 'cut')
    return FileResponse(path, media_type='video/mp4')


@app.post('/v1/jobs/{key}/ack', dependencies=[Depends(auth)])
def ack(key: str):
    job_or_404(key)
    job = store.ack(key)
    if not job:
        raise HTTPException(409, 'not_done')
    return job


@app.delete('/v1/jobs/{key}', dependencies=[Depends(auth)])
def cancel(key: str):
    job_or_404(key)
    return store.cancel(key)


# ----------------------------------------------------------------- sequential runner
def in_window(now=None):
    if not settings.run_window:
        return True
    start, end = (datetime.strptime(v, '%H:%M').time() for v in settings.run_window.split('-'))
    now = (now or datetime.now()).time()
    return start <= now < end if start < end else now >= start or now < end


def runner():
    pipeline = Pipeline(store, settings)
    last_expire = 0
    while True:
        try:
            if time.time() - last_expire > 600:
                store.expire(settings.retention_hours)
                last_expire = time.time()
            # Every Gemini model out of quota: run nothing (the parked job keeps its transcript) until reset.
            key = store.claim_next() if in_window() and not quota_until(settings) else None
            if not key:
                time.sleep(15)
                continue
            row = store.row(key)
            if row['attempts'] > settings.max_attempts:
                store.update(key, state='failed', error=row['error'] or 'attempts', finished=time.time())
                store.drop_media(key)
                continue
            try:
                with HEAVY:     # a Speaking Test split proposal waits for this review, and the other way round
                    pipeline.run(key)
            except Cancelled:
                pass
            except Exception as exc:  # noqa: BLE001 - keep only a short code, never transcript text
                code = str(exc)[:200] if isinstance(exc, RuntimeError) else type(exc).__name__
                _logger.warning('job %s attempt %s failed: %s', key, row['attempts'], code)
                time.sleep(after_failure(store, settings, key, row['attempts'], code))
        except Exception:  # noqa: BLE001
            _logger.exception('runner loop error')
            time.sleep(30)


@app.on_event('startup')
def boot():
    logging.basicConfig(level=logging.INFO)
    if not settings.token or len(settings.token) < 32:
        raise RuntimeError('WORKER_TOKEN must be set (32+ chars)')
    threading.Thread(target=runner, name='runner', daemon=True).start()
    threading.Thread(target=clips.runner, args=(clip_store, settings), name='clips', daemon=True).start()
    threading.Thread(target=splits.runner, args=(split_store, settings), name='splits', daemon=True).start()
