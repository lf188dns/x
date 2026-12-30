#!/usr/bin/env python3
"""咪咕直播源：纯算法自抓（无需账号）。频道列表 -> playurl 签名 -> ddCalcu -> 测活 -> live/migu.m3u"""
import os, json, time, hashlib, base64, urllib.request, concurrent.futures as cf

SUF = "3ce941cc3cbc40528bfd1c64f9fdf6c0migu0123"
APPV = "26000370"
APIH = {'User-Agent': 'Mozilla/5.0', 'AppVersion': '2600037000', 'TerminalId': 'android',
        'X-UP-CLIENT-CHANNEL-ID': '2600037000-99000-200300220100002'}
UA = {'User-Agent': 'okhttp/3.12.1'}
KEYS = "cdabyzwxkl"
ROOT = "https://program-sc.miguvideo.com/live/v2/tv-data/1ff892f2b5ab4a79be6e25b69d2f5d05"
OUT = 'live/migu.m3u'
HEAD = ('#EXTM3U x-tvg-url="https://develop202.github.io/migu_video/playback.xml" '
        'catchup="append" catchup-source="&playbackbegin=${(b)yyyyMMddHHmmss}&playbackend=${(e)yyyyMMddHHmmss}"')
TOKEN = os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN')
REPO = 'https://api.github.com/repos/' + os.environ.get('GITHUB_REPOSITORY', 'lf188dns/x')

def md5(s): return hashlib.md5(s.encode()).hexdigest()

def ddcalc(pu, pid):
    n = len(pu); out = []; d = time.strftime('%Y%m%d')[0]
    words = ['v', 'a', '0', 'a']
    for i in range(n // 2):
        out.append(pu[n - i - 1]); out.append(pu[i])
        if i == 1: out.append(words[0])
        elif i == 2: out.append(KEYS[int(d)])
        elif i == 3: out.append(KEYS[int(pid[6])])
        elif i == 4: out.append(words[3])
    return ''.join(out)

def fetch(u, h=APIH, t=20):
    return urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=t).read().decode('utf-8', 'ignore')

def playurl(ch):
    pid = ch['pid']
    ts = int(time.time() * 1000)
    sign = md5(md5(str(ts) + pid + APPV) + SUF)
    u = ("https://play.miguvideo.com/playurl/v1/play/playurl?sign=%s&rateType=3&contId=%s&timestamp=%s"
         "&salt=1230024&flvEnable=true&super4k=true&4kvivid=true&2Kvivid=true&vivid=2") % (sign, pid, ts)
    try:
        d = json.loads(fetch(u))
        raw = ((d.get('body') or {}).get('urlInfo') or {}).get('url') or ''
        if not raw or '&puData=' not in raw: return None
        pu = raw.split('&puData=')[1].split('&')[0]
        return raw + "&ddCalcu=" + ddcalc(pu, pid) + "&sv=10004&ct=android"
    except Exception:
        return None

def alive(u):
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=10)
        return r.status == 200 and r.read(8).startswith(b'#EXTM3U')
    except Exception:
        return False

def main():
    root = json.loads(fetch(ROOT))
    want = set((os.environ.get('MIGU_GROUPS') or '央视,卫视,少儿').split(','))
    cates = [(c['name'], c['vomsID']) for c in root['body']['liveList'] if c['name'] in want]
    seen, chans = set(), []
    for cname, vid in cates:
        try: d = json.loads(fetch(ROOT.rsplit('/', 1)[0] + '/' + vid))
        except Exception: continue
        for ch in ((d.get('body') or {}).get('dataList') or []):
            nm, pid = ch.get('name'), ch.get('pID')
            if not pid or not nm or nm in seen: continue
            seen.add(nm)
            chans.append({'name': nm, 'pid': pid, 'cate': cname,
                          'logo': (ch.get('pics') or {}).get('highResolutionH') or ''})
    print('[migu] 频道 %d' % len(chans))
    if len(chans) < 30:
        print('[migu] 列表异常，保留旧文件'); report('SKIP 频道列表异常: %d 条' % len(chans)); return
    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        urls = list(ex.map(playurl, chans))
    res = [(c, u) for c, u in zip(chans, urls) if u]
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        ok = list(ex.map(lambda x: alive(x[1]), res))
    good = [(c, u) for (c, u), f in zip(res, ok) if f]
    print('[migu] 取到 %d，可用 %d' % (len(res), len(good)))
    if len(good) < 30:
        msg = 'SKIP 可用太少: 取到 %d / 可用 %d / 频道 %d' % (len(res), len(good), len(chans))
        print('[migu] ' + msg); report(msg); return
    order = {'央视': 0, '卫视': 1, '少儿': 2}
    good.sort(key=lambda x: order.get(x[0]['cate'], 9))
    out = [HEAD]
    for c, u in good:
        out.append('#EXTINF:-1 svg-id="%s" svg-name="%s" tvg-logo="%s" group-title="%s",%s'
                   % (c['name'], c['name'], c['logo'], c['cate'], c['name']))
        out.append(u)
    body = '\n'.join(out) + '\n'
    h = {'Authorization': 'token ' + TOKEN}
    try:
        rq = urllib.request.Request(REPO + '/contents/' + OUT, headers=h)
        d = json.loads(urllib.request.urlopen(rq, timeout=60).read())
        old = base64.b64decode(d['content']).decode('utf-8', 'ignore'); sha = d['sha']
    except Exception:
        old, sha = '', None
    if old.strip() == body.strip():
        print('[migu] 无变化，跳过'); report('OK 无变化，%d 频道' % len(good)); return
    payload = {'message': 'migu: 自抓直播源 %d 频道' % len(good),
               'content': base64.b64encode(body.encode()).decode(), 'branch': 'main'}
    if sha: payload['sha'] = sha
    rq = urllib.request.Request(REPO + '/contents/' + OUT, data=json.dumps(payload).encode(),
                                headers={**h, 'Content-Type': 'application/json'}, method='PUT')
    sha2 = json.loads(urllib.request.urlopen(rq, timeout=90).read())['commit']['sha'][:10]
    print('[migu] 提交', sha2); report('OK 已更新 %d 频道，commit %s' % (len(good), sha2))

def report(msg):
    """把运行状态写回仓库，便于无日志权限时排查"""
    try:
        h = {'Authorization': 'token ' + TOKEN}
        path = 'live/_status.txt'
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(REPO + '/contents/' + path, headers=h), timeout=60).read())
            sha = d['sha']
        except Exception:
            sha = None
        payload = {'message': 'migu: 运行状态', 'content': base64.b64encode(msg.encode()).decode(), 'branch': 'main'}
        if sha: payload['sha'] = sha
        rq = urllib.request.Request(REPO + '/contents/' + path, data=json.dumps(payload).encode(),
                                    headers={**h, 'Content-Type': 'application/json'}, method='PUT')
        urllib.request.urlopen(rq, timeout=90)
        print('[migu] 状态已写回')
    except Exception as e:
        print('[migu] 状态写回失败', e)

if __name__ == '__main__':
    import traceback
    try:
        main()
    except Exception as e:
        report('FAIL %s\n\n%s' % (e, traceback.format_exc()[-1800:]))
        raise
