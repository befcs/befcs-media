#!/usr/bin/env python3
"""share_videos.json의 조회수를 유튜브에서 읽어 갱신하고, 새 쇼츠를 목록에 더함.
사용: python3 tools/update_views.py share_videos.json
- 유튜브 채널 공개 목록(RSS, 열쇠 불필요, 최근 15편, 15분 단위로 갱신)에서 조회수·새 쇼츠를 읽음.
- RSS(최근 15편)에서 밀려난 오래된 영상은 마지막 값을 그대로 둠(영상 페이지 읽기는 다른 영상 숫자가 잡히고 요청이 막혀 쓰지 않음, 12/2 확인). 그런 영상은 토요일 벤치마킹 때 vidIQ로 적음.
- 새 쇼츠(주소에 /shorts/)는 제목 낱말 규칙으로 분류를 정해 맨 아래에 더함. 맞지 않으면 파일에서 cat을 고침.
- 목록 파일 값이 달라질 때만 파일을 씀. 어떤 읽기가 실패해도 기존 값은 지우지 않음.
"""
import json, re, sys, urllib.request

CHANNEL = 'UCKoiYvG0m_7f2o-j8yTY-LQ'
FEED = 'https://www.youtube.com/feeds/videos.xml?channel_id=' + CHANNEL
UA = {'User-Agent': 'Mozilla/5.0 (compatible; befcs-views/1.0)', 'Accept-Language': 'ko-KR,ko;q=0.9'}
RULES = [('수료생 이야기', r'수료생'),
         ('부부', r'부부|아내|남편|결혼|신혼'),
         ('부모·자녀', r'엄마|아빠|아들|딸|자녀|부모|사춘기|아이|양말'),
         ('감정·화', r'화[가를는나낼날난]|분노|슬픔|감정|애도|뇌|욱|불안|우울|속상|서운|외로|두려|놓친|아른')]
DEFAULT_CAT = '부모·자녀'


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


def parse_feed(xml):
    out = {}
    for e in re.findall(r'<entry>(.*?)</entry>', xml, flags=re.S):
        vid = re.search(r'<yt:videoId>(.*?)</yt:videoId>', e).group(1)
        link = re.search(r'rel="alternate" href="([^"]*)"', e).group(1)
        views = re.search(r'<media:statistics views="(\d+)"', e)
        title = re.search(r'<title>(.*?)</title>', e, flags=re.S).group(1)
        title = title.replace('&amp;', '&').replace('&quot;', '"').replace('&#39;', "'").replace('&lt;', '<').replace('&gt;', '>')
        out[vid] = {'short': '/shorts/' in link, 'views': int(views.group(1)) if views else None, 'title': title}
    return out


def classify(title):
    for cat, pat in RULES:
        if re.search(pat, title):
            return cat
    return DEFAULT_CAT


def clean_title(t):
    """제목에서 목록에 쓸 말만 남김: 「인물 | 제목」은 제목, 「제목 | 수업 · 강사」는 제목, 뒤의 #해시태그는 뺌."""
    parts = [p.strip() for p in t.split('|')]
    parts = [p for p in parts if not re.search(r'수업|강사', p)] or parts
    if len(parts) > 1 and len(parts[0]) <= 8:
        parts = parts[1:]
    return re.split(r'\s*#', parts[0])[0].strip()


def main(path):
    data = json.load(open(path, encoding='utf-8'))
    feed = parse_feed(get(FEED))
    changed = []
    have = {v['id']: v for v in data['videos']}
    for vid, v in have.items():
        n = feed[vid]['views'] if vid in feed else None   # 목록(RSS)에서 밀려난 영상은 마지막 값을 그대로 둠
        if n is not None and n != v.get('views'):
            changed.append('%s %s→%s' % (vid, v.get('views'), n)); v['views'] = n
    for vid, f in feed.items():
        if vid in have or not f['short']:
            continue
        data['videos'].append({'id': vid, 'views': f['views'] or 0, 'text': clean_title(f['title']), 'cat': classify(clean_title(f['title'])),
                               'image': 'https://i.ytimg.com/vi/%s/hqdefault.jpg' % vid})
        changed.append('새 쇼츠 ' + vid)
    if changed:
        json.dump(data, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        open(path, 'a', encoding='utf-8').write('\n')
    print('변경 %d건' % len(changed)); [print(' ', c) for c in changed]


if __name__ == '__main__':
    main(sys.argv[1])
