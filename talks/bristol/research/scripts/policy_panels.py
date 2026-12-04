"""Adapt the colours and point symbols in the submitted figures for projection."""
import argparse
from collections import Counter
from io import BytesIO
from pathlib import Path

import pypdfium2 as pdfium
from pypdf import PdfReader, PdfWriter
from pypdf.generic import FloatObject

OUT = Path(__file__).resolve().parents[1] / 'assets'
TCKF, SYSTEM, PLANNER = '2c3e50', 'e67e22', '568203'
FOCUS = {TCKF: '0072b2', SYSTEM: 'ca5000', PLANNER: 'a14183'}
BENCHMARKS = '7f9bb3 4f6d8a 007ba7 b0b0b0 c04657 e6ab02 56b4e9 b8c0c8 cc79a7 3c9d9b 78c2c4 8f7fb8 b39ddb'.split()


def numbers(values):
    return [FloatObject(v) for v in values]


def colour(hex_code):
    return numbers(v / 255 for v in bytes.fromhex(hex_code))


def point_path(operations, i, stroke):
    """Recognise an original R plotting symbol, including its legend entry."""
    ops = [op for _, op in operations[i:i+7]]
    if stroke == TCKF and ops[:6] == [b'm', b'c', b'c', b'c', b'c', b'S']:
        return operations[i:i+5], 6
    if stroke == SYSTEM and ops[:5] == [b'm', b'l', b'l', b'h', b'S']:
        return operations[i:i+4], 5
    if stroke == PLANNER and ops[:6] == [b'm', b'l', b'S', b'm', b'l', b'S']:
        # The submitted plus consists of a horizontal and a vertical stroke.
        (x1, y), (x2, y_end), (x, y1), (x_end, y2) = [
            list(map(float, operations[i+j][0])) for j in [0, 1, 3, 4]
        ]
        if abs(y-y_end) < .02 and abs(x-x_end) < .02 and abs((x1+x2)/2-x) < .02 and abs((y1+y2)/2-y) < .02:
            # Use the four original tips and centre for the filled diamond.
            points = [(x1,y), (x,y2), (x2,y), (x,y1)]
            return [(numbers(p), b'm' if j == 0 else b'l') for j,p in enumerate(points)] + [([], b'h')], 6
    return [], 0


def render(source, output, mapping, expected=None):
    writer = PdfWriter()
    page = writer.add_page(PdfReader(source).pages[0])
    stream = page.get_contents()
    original = stream.operations
    styled, found = [], Counter()
    i, stroke = 0, None
    while i < len(original):
        args, op = original[i]
        if op in (b'RG', b'SCN', b'rg', b'scn') and len(args) == 3:
            key = bytes(round(float(v)*255) for v in args).hex()
            if op in (b'RG', b'SCN'):
                stroke = key
            if key in mapping:
                args = colour(mapping[key])
        if expected and op == b'm' and stroke in FOCUS:
            path, length = point_path(original, i, stroke)
            if path:
                styled.extend([([], b'q'), (colour(FOCUS[stroke]), b'rg'), *path, ([], b'f'), ([], b'Q')])
                found[stroke] += 1
                i += length
                continue
        styled.append((args, op))
        i += 1
    if expected and dict(found) != expected:
        raise ValueError(f'{source.name}: expected {expected}, found {found}')
    stream.operations = styled
    page.replace_contents(stream)
    buf = BytesIO()
    writer.write(buf)
    doc = pdfium.PdfDocument(buf.getvalue())
    image = doc[0].render(scale=3).to_pil().convert('RGB')
    image.save(OUT / output)
    print(source.name, dict(found))


def main(source):
    palette = {**dict.fromkeys(BENCHMARKS, '959ba2'), **FOCUS}
    policy_files = [
        ('Main-Paper-Figure-04', 'policies-numerical', {TCKF: 9}),
        ('Main-Paper-Figure-05', 'policies-service', dict.fromkeys(FOCUS, 9)),
        ('E-companion-Figure-05', 'policies-unmet', dict.fromkeys(FOCUS, 9)),
        ('Main-Paper-Figure-06', 'policies-access', dict.fromkeys(FOCUS, 9)),
        ('Main-Paper-Figure-07', 'policies-leadtime', dict.fromkeys(FOCUS, 33)),
    ]
    for name, stem, expected in policy_files:
        render(source / (name+'.pdf'), stem+'.png', palette, expected)
    diagnostics = {'2d68c4': '23568b', 'ffb343': '8198ab'}
    for name, stem in [('Main-Paper-Figure-02','regime-diagnostic'), ('E-companion-Figure-07','calibration-sensitivity')]:
        render(source / (name+'.pdf'), stem+'.png', diagnostics)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('final_submission', type=Path)
    main(parser.parse_args().final_submission)
