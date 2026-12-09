"""Who speaks when (speaker diarization), on the VPS only: sherpa-onnx with the pyannote
segmentation-3.0 model and a speaker-embedding model, CPU. The audio never leaves the machine.

Output: {'speakers': [[start, end, speaker], ...]} sorted by start, or {'speakers': None, 'error': code}
when the feature is off or failed. A failure never fails the review; the per-student review is skipped.
"""
import wave
from pathlib import Path


def enabled(settings):
    return bool(getattr(settings, 'diar_segmentation', '') and getattr(settings, 'diar_embedding', '')
                and Path(settings.diar_segmentation).is_file() and Path(settings.diar_embedding).is_file())


def _samples(wav):
    import numpy as np

    with wave.open(str(wav), 'rb') as handle:
        if handle.getframerate() != 16000 or handle.getnchannels() != 1 or handle.getsampwidth() != 2:
            raise ValueError('wav_format')
        data = handle.readframes(handle.getnframes())
    return np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0


def diarize(wav, settings):
    if not enabled(settings):
        return {'speakers': None, 'error': 'diarization_off'}
    try:
        import sherpa_onnx
    except ImportError:
        return {'speakers': None, 'error': 'sherpa_onnx_missing'}
    threads = max(1, int(getattr(settings, 'threads', 4)))
    config = sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(model=settings.diar_segmentation),
            num_threads=threads),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=settings.diar_embedding, num_threads=threads),
        # The number of voices is unknown (absent students, a parent helping): cluster by distance.
        clustering=sherpa_onnx.FastClusteringConfig(num_clusters=-1, threshold=float(settings.diar_threshold)),
        min_duration_on=0.3, min_duration_off=0.5)
    if not config.validate():
        return {'speakers': None, 'error': 'diarization_config'}
    samples = _samples(wav)
    if len(samples) < 16000 * 5:
        return {'speakers': [], 'error': None}
    result = sherpa_onnx.OfflineSpeakerDiarization(config).process(samples).sort_by_start_time()
    return {'speakers': [[round(r.start, 2), round(r.end, 2), int(r.speaker)] for r in result], 'error': None}
