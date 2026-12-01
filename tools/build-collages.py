#!/usr/bin/env python3
"""
카페 정면 콜라주 → 홈페이지 '시공 단지' 갤러리 자산 생성기

사용법:
    python3 work/gh-pages-deploy/tools/build-collages.py

하는 일:
  1) downloads/cafe-front-collages/manifest.csv 를 읽어
  2) 380장(또는 그 이상)을 가로 720px · JPEG 품질 82로 줄여
     work/gh-pages-deploy/assets/cafe-collages/gumi-window-NNN.jpg 로 저장하고
  3) 아파트명 가나다순으로 정렬한 목록을 assets/cafe-collages/data.js 로 만든다.

새 콜라주가 생기면 manifest.csv 에 행을 추가하고 다시 실행한 뒤,
index.html 의 '380'·'328' 등 숫자와 아카이브 문구만 맞춰 주면 된다.
"""
import csv, json, os
from multiprocessing import Pool

from PIL import Image, ImageOps

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))  # /workspace
SRC = os.path.join(ROOT, 'downloads', 'cafe-front-collages')
OUT = os.path.join(ROOT, 'work', 'gh-pages-deploy', 'assets', 'cafe-collages')

WIDTH = 720
QUALITY = 82
HANGUL_BASE = 0xAC00


def outname(no):
    return f'gumi-window-{int(no):03d}.jpg'


def convert(row):
    src = os.path.join(SRC, row['file'])
    dst = os.path.join(OUT, outname(row['no']))
    im = Image.open(src)
    im = ImageOps.exif_transpose(im).convert('RGB')
    h = round(im.height * WIDTH / im.width)
    im = im.resize((WIDTH, h), Image.LANCZOS)
    im.save(dst, 'JPEG', quality=QUALITY, optimize=True, progressive=True)
    return os.path.getsize(dst)


def sort_key(name):
    """한글 가나다순(띄어쓰기 무시, 숫자는 수로 비교, e편한세상은 이편한세상으로)."""
    s = name.strip()
    if s[:1] in ('e', 'E'):
        s = '이' + s[1:]
    out, i = [], 0
    while i < len(s):
        ch = s[i]
        o = ord(ch)
        if HANGUL_BASE <= o <= HANGUL_BASE + 11171:
            k = o - HANGUL_BASE
            out.append((2, k // 588, (k % 588) // 28, k % 28, ''))
            i += 1
        elif ch.isdigit():
            j = i
            while j < len(s) and s[j].isdigit():
                j += 1
            out.append((0, int(s[i:j]), '', '', ''))
            i = j
        elif ch.isalpha():
            out.append((1, 0, '', '', ch.lower()))
            i += 1
        elif ch in ' \u00a0':
            i += 1
        else:
            out.append((4, 0, '', '', ch))
            i += 1
    return out


CHIPS = [
    ('아이파크', ['아이파크']), ('푸르지오', ['푸르지오']), ('중흥S클래스', ['중흥']),
    ('우미린', ['우미린']), ('현진', ['현진']), ('힐스테이트', ['힐스테이트']),
    ('e편한세상', ['e편한세상', '이편한세상', '이편한']), ('세영리첼', ['세영리첼']),
    ('코오롱하늘채', ['하늘채']), ('효성', ['효성']), ('부영', ['부영']), ('호반베르디움', ['호반']),
    ('롯데캐슬', ['롯데캐']), ('한신', ['한신']), ('금호', ['금호']),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(SRC, 'manifest.csv'), encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))

    with Pool(8) as p:
        sizes = p.map(convert, rows, chunksize=8)

    items = []
    for r in sorted(rows, key=lambda r: sort_key(r['name'])):
        no = int(r['no'])
        items.append({
            'n': r['name'].strip(),
            'f': f'assets/cafe-collages/{outname(no)}',
            'd': r['post_date'].strip(),
            'u': r['url'].strip(),
            't': r['subject'].strip(),
            'i': no,
        })

    chips = []
    for label, keys in CHIPS:
        c = sum(1 for it in items if any(k in it['n'] for k in keys))
        if c:
            chips.append({'label': label, 'keys': keys, 'count': c})

    dates = [it['d'] for it in items if it['d']]
    data = {'items': items, 'chips': chips, 'total': len(items),
            'unique': len({it['n'] for it in items}),
            'first': min(dates), 'last': max(dates)}

    with open(os.path.join(OUT, 'data.js'), 'w', encoding='utf-8') as f:
        f.write('/* 윤이나는창 · 카페 정면 콜라주 (자동 생성, manifest.csv 기준) */\n')
        f.write('window.YNC_ARCHIVE=')
        f.write(json.dumps(data, ensure_ascii=False, separators=(',', ':')))
        f.write(';\n')

    print(f'이미지 {len(sizes)}장 · 합계 {sum(sizes)/1024/1024:.1f}MB '
          f'(평균 {sum(sizes)/len(sizes)/1024:.1f}KB)')
    print(f'목록 {len(items)}건 · 단지명 {data["unique"]}개 · {data["first"]} ~ {data["last"]}')
    print('data.js 크기', round(os.path.getsize(os.path.join(OUT, 'data.js')) / 1024, 1), 'KB')


if __name__ == '__main__':
    main()
