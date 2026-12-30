#!/usr/bin/env python3
"""咪咕直播源刷新：拉第三方汇总 -> 过滤 miguvideo -> 并发测活 -> 写 live/migu.txt -> 提交"""
import os, re, json, base64, urllib.request, concurrent.futures as cf

SRC = os.environ.get('MIGU_SRC', 'https://raw.githubusercontent.com/Supprise0901/TVBox_live/main/live.txt')
OUT = 'live/migu.txt'
UA = 'okhttp/3.12.1'
TOKEN = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
API = 'https://api.github.com/repos/' + os.environ.get('GITHUB_REPOSITORY', 'lf188dns/x')

def fetch(u, timeout=20):
    rq = urllib.request.Request(u, headers={'User-Agent': UA})
    return urllib.request.urlopen(rq, timeout=timeout).read().decode('utf-8', 'ignore')

def alive(u):
    try:
        rq = urllib.request.Request(u, headers={'User-Agent': UA})
        r = urllib.request.urlopen(rq, timeout=8)
        head = r.read(16)
        return r.status == 200 and head.startswith(b'#EXTM3U')
    except Exception:
        return False

def main():
    txt = fetch(SRC)
    items, seen, cnt = [], set(), {}
    for line in txt.split('\n'):
        line = line.strip()
        if 'miguvideo' not in line or ',' not in line or line.startswith('#'):
            continue
        name, url = line.split(',', 1)
        name = name.strip()
        if not name or name in seen:
            continue
        seen.add(name); items.append((name, url.strip()))
    if not items:
        print('[migu] 源里没有咪咕行，退出不改'); return
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        flags = list(ex.map(alive, [u for _, u in items]))
    ok = [(n, u) for (n, u), f in zip(items, flags) if f]
    print('[migu] 候选 %d，可用 %d' % (len(items), len(ok)))
    if len(ok) < 20:
        print('[migu] 可用太少，判定源异常，保留旧文件'); return
    body = '#EXTM3U\n咪咕直播,#genre#\n' + '\n'.join('%s,%s' % x for x in ok) + '\n'
    # 读旧文件
    try:
        rq = urllib.request.Request(API + '/contents/' + OUT, headers={'Authorization': 'token ' + TOKEN})
        d = json.loads(urllib.request.urlopen(rq, timeout=60).read())
        old = base64.b64decode(d['content']).decode('utf-8', 'ignore'); sha = d['sha']
    except Exception:
        old, sha = '', None
    if old.strip() == body.strip():
        print('[migu] 内容无变化，跳过提交'); return
    payload = {'message': 'migu: 刷新直播源 %d 频道' % len(ok), 'content': base64.b64encode(body.encode()).decode(), 'branch': 'main'}
    if sha: payload['sha'] = sha
    rq = urllib.request.Request(API + '/contents/' + OUT, data=json.dumps(payload).encode(),
                                headers={'Authorization': 'token ' + TOKEN, 'Content-Type': 'application/json'}, method='PUT')
    print('[migu] 提交', json.loads(urllib.request.urlopen(rq, timeout=90).read())['commit']['sha'][:10])

if __name__ == '__main__':
    main()
