"""Offline Vietnamese → English filter. Input/output is JSON on private pipes."""
import json
import os
import re
import sys
from pathlib import Path

RUNTIME = Path('/var/lib/odoo/vi-en-v1')
HEADINGS = {
    'Nội dung bài dạy': 'Content',
    'Hướng dẫn và sửa lỗi': 'Instruction and correction',
    'Tương tác với học sinh': 'Student interaction',
    'Tổ chức và thời gian': 'Organisation and time management',
}


def segments(text):
    for line in text.split('\n'):
        line = line.strip()
        label, sep, value = line.partition(' — ')
        if label in HEADINGS and sep:
            yield False, HEADINGS[label] + sep + value.replace('2,5', '2.5').replace(
                'Chưa đủ dữ liệu', 'Insufficient data')
        elif re.fullmatch(r'(?:Phần \d+ [0-9:]+–[0-9:]+(?:; )?)+', line):
            yield False, line.replace('Phần ', 'Part ')
        else:
            for i, sentence in enumerate(re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-Ỹ])', line)):
                if i:
                    yield False, ' '
                yield bool(sentence), sentence
        yield False, '\n'


def translate(texts):
    sys.path.insert(0, str(RUNTIME / 'lib'))
    import ctranslate2
    import sentencepiece
    tokenizer = sentencepiece.SentencePieceProcessor(model_file=str(RUNTIME / 'opus/sentencepiece.model'))
    model = ctranslate2.Translator(str(RUNTIME / 'opus/model'), device='cpu', compute_type='int8',
                                   intra_threads=1, inter_threads=1)
    groups = [list(segments(t)) for t in texts]
    sentences = list(dict.fromkeys(t for group in groups for trans, t in group if trans))
    tokens = [tokenizer.encode(t, out_type=str) for t in sentences]
    pieces = [s[i:i+180] for s in tokens for i in range(0, len(s), 180)]
    outputs = iter(model.translate_batch(pieces, max_batch_size=24, beam_size=2,
                                         max_decoding_length=320, no_repeat_ngram_size=5))
    lookup = {}
    for sentence, source in zip(sentences, tokens):
        parts = [''.join(next(outputs).hypotheses[0]).replace('▁', ' ').strip()
                 for _ in range(0, len(source), 180)]
        lookup[sentence] = ' '.join(parts).strip()
        if not lookup[sentence]:
            raise ValueError('Empty translation')
    return [''.join(lookup[t] if trans else t for trans, t in group).strip() for group in groups]


if __name__ == '__main__':
    os.nice(10)
    json.dump(translate(json.load(sys.stdin)), sys.stdout)
