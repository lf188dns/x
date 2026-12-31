#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
咪咕 央视/卫视/少儿 直播源 自抓 -> 推送到 GitHub
Termux 安卓手机版：只用标准库，不需要 pip 装任何东西

用法：python migu_termux.py
"""
import os, json, time, hashlib, base64, traceback
import urllib.request
import concurrent.futures as cf
from collections import Counter

HERE0 = os.path.dirname(os.path.abspath(__file__))


def _load_token():
    t = (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()
    if t:
        return t
    for p in (os.path.join(HERE0, "token.txt"), os.path.expanduser("~/migu-token.txt")):
        try:
            if os.path.exists(p):
                return open(p, encoding="utf-8").read().strip()
        except Exception:
            pass
    return ""


TOKEN = _load_token()
REPO = "https://api.github.com/repos/" + (os.environ.get("CODE_REPO") or "lf188dns/x")
OUT = "live/migu.m3u"
STATUS_FILE = "live/_status.txt"
GROUPS = (os.environ.get("MIGU_GROUPS") or "央视,卫视,少儿").split(",")

SUF = "3ce941cc3cbc40528bfd1c64f9fdf6c0migu0123"
APPV = "26000370"
APIH = {'User-Agent': 'Mozilla/5.0', 'AppVersion': '2600037000', 'TerminalId': 'android',
        'X-UP-CLIENT-CHANNEL-ID': '2600037000-99000-200300220100002'}
UA = {'User-Agent': 'okhttp/3.12.1'}
KEYS = "cdabyzwxkl"
ROOT = "https://program-sc.miguvideo.com/live/v2/tv-data/1ff892f2b5ab4a79be6e25b69d2f5d05"
HEAD = ('#EXTM3U x-tvg-url="https://develop202.github.io/migu_video/playback.xml" '
        'catchup="append" catchup-source="&playbackbegin=${(b)yyyyMMddHHmmss}&playbackend=${(e)yyyyMMddHHmmss}"')

HERE = os.path.dirname(os.path.abspath(__file__))
LOGP = os.path.join(HERE, "migu.log")


def log(msg):
    line = "%s %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line, flush=True)
    try:
        with open(LOGP, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def md5(s):
    return hashlib.md5(s.encode()).hexdigest()


def ddcalc(pu, pid):
    """ddCalcu 字符串重排，缺这一跳咪咕返回 index 661"""
    n = len(pu); out = []
    d = time.strftime('%Y%m%d')[0]
    words = ['v', 'a', '0', 'a']
    for i in range(n // 2):
        out.append(pu[n - i - 1]); out.append(pu[i])
        if i == 1:
            out.append(words[0])
        elif i == 2:
            out.append(KEYS[int(d)])
        elif i == 3:
            out.append(KEYS[int(pid[6])])
        elif i == 4:
            out.append(words[3])
    return ''.join(out)


def fetch(u, h=APIH, t=20):
    return urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=t).read().decode('utf-8', 'ignore')


def _play_once(ch):
    pid = ch['pid']
    ts = int(time.time() * 1000)
    sign = md5(md5(str(ts) + pid + APPV) + SUF)
    u = ("https://play.miguvideo.com/playurl/v1/play/playurl?sign=%s&rateType=3&contId=%s&timestamp=%s"
         "&salt=1230024&flvEnable=true&super4k=true&4kvivid=true&2Kvivid=true&vivid=2") % (sign, pid, ts)
    try:
        raw_txt = fetch(u)
    except Exception as e:
        return None, 'http:' + type(e).__name__
    try:
        d = json.loads(raw_txt)
    except Exception:
        return None, 'json'
    raw = ((d.get('body') or {}).get('urlInfo') or {}).get('url') or ''
    if raw and '&puData=' in raw:
        pu = raw.split('&puData=')[1].split('&')[0]
        return raw + "&ddCalcu=" + ddcalc(pu, pid) + "&sv=10004&ct=android", ''
    code = str(d.get('returnCode') or d.get('code') or '')
    msg = str(d.get('returnMessage') or d.get('message') or '')[:40]
    return None, 'body:' + (code or 'empty') + ('/' + msg if msg else '')


def playurl(ch, tries=4, gap=1.5):
    last = ''
    for i in range(tries):
        u, err = _play_once(ch)
        if u:
            return u, ''
        last = err
        if i + 1 < tries:
            time.sleep(gap)
    return None, last


def alive(u, tries=2):
    for i in range(tries):
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=12)
            if r.status == 200 and r.read(8).startswith(b'#EXTM3U'):
                return True
        except Exception:
            pass
        if i + 1 < tries:
            time.sleep(0.5)
    return False


def gh_get(path):
    h = {'Authorization': 'token ' + TOKEN}
    d = json.loads(urllib.request.urlopen(
        urllib.request.Request(REPO + '/contents/' + path, headers=h), timeout=60).read())
    return base64.b64decode(d['content']).decode('utf-8', 'ignore'), d['sha']


def gh_put(path, text, message):
    h = {'Authorization': 'token ' + TOKEN}
    try:
        _, sha = gh_get(path)
    except Exception:
        sha = None
    payload = {'message': message, 'content': base64.b64encode(text.encode()).decode(), 'branch': 'main'}
    if sha:
        payload['sha'] = sha
    rq = urllib.request.Request(REPO + '/contents/' + path, data=json.dumps(payload).encode(),
                                headers={**h, 'Content-Type': 'application/json'}, method='PUT')
    return json.loads(urllib.request.urlopen(rq, timeout=90).read())['commit']['sha'][:10]


def report(msg):
    try:
        gh_put(STATUS_FILE, msg, 'migu: 运行状态')
        log('[状态] ' + msg.replace('\n', ' | ')[:200])
    except Exception as e:
        log('[状态写回失败] %s' % e)


def run():
    root = json.loads(fetch(ROOT))
    want = set(GROUPS)
    cates = [(c['name'], c['vomsID']) for c in root['body']['liveList'] if c['name'] in want]
    seen, chans = set(), []
    for cname, vid in cates:
        try:
            d = json.loads(fetch(ROOT.rsplit('/', 1)[0] + '/' + vid))
        except Exception:
            continue
        for ch in ((d.get('body') or {}).get('dataList') or []):
            nm, pid = ch.get('name'), ch.get('pID')
            if not pid or not nm or nm in seen:
                continue
            seen.add(nm)
            chans.append({'name': nm, 'pid': pid, 'cate': cname,
                          'logo': (ch.get('pics') or {}).get('highResolutionH') or ''})
    log('[频道] 共 %d 个（分组 %s）' % (len(chans), '/'.join(GROUPS)))
    if len(chans) < 30:
        report('SKIP 频道列表异常: %d 条' % len(chans))
        return 'skip-list-%d' % len(chans)

    t0 = time.time()
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        pairs = list(ex.map(playurl, chans))
    res = [(c, u) for c, (u, e) in zip(chans, pairs) if u]
    errs = Counter(e for c, (u, e) in zip(chans, pairs) if not u)

    failed = [c for c, (u, e) in zip(chans, pairs) if not u]
    if failed:
        time.sleep(3)
        for ch in failed:
            u, e = playurl(ch, tries=2, gap=2)
            if u:
                res.append((ch, u))
            else:
                errs[e] += 1

    # 只抽检 3 条当健康参考，不做全量存活过滤（会误杀机房 IP 拿不到分片的好地址）
    sample = -1
    try:
        with cf.ThreadPoolExecutor(max_workers=3) as ex:
            sample = sum(1 for f in ex.map(lambda x: alive(x[1]), res[:3]) if f)
    except Exception:
        pass

    tail = ' 错误: ' + ', '.join('%s x%d' % (k, v) for k, v in errs.most_common(3)) if errs else ''
    log('[取流] 成功 %d / %d，抽检 %d/3，耗时 %.1fs%s' % (len(res), len(chans), sample, time.time() - t0, tail))

    if len(res) < 30:
        msg = 'SKIP 取到太少: %d / 频道 %d%s' % (len(res), len(chans), tail)
        report(msg)
        return msg

    order = {'央视': 0, '卫视': 1, '少儿': 2}
    res.sort(key=lambda x: order.get(x[0]['cate'], 9))
    out = [HEAD]
    for c, u in res:
        out.append('#EXTINF:-1 svg-id="%s" svg-name="%s" tvg-logo="%s" group-title="%s",%s'
                   % (c['name'], c['name'], c['logo'], c['cate'], c['name']))
        out.append(u)
    body = '\n'.join(out) + '\n'

    try:
        old, _ = gh_get(OUT)
    except Exception:
        old = ''
    if old.strip() == body.strip():
        report('OK 无变化，%d 频道%s' % (len(res), tail))
        return 'unchanged-%d' % len(res)

    sha2 = gh_put(OUT, body, 'migu: 自抓直播源 %d 频道' % len(res))
    report('OK 已更新 %d 频道(取到 %d / 抽检 %d)，commit %s%s' % (len(res), len(chans), sample, sha2, tail))
    return 'ok-%d-%s' % (len(res), sha2)


def main():
    if not TOKEN:
        log('[错误] 没找到 GitHub token：把 token 写进脚本同目录的 token.txt，或设置环境变量 GITHUB_TOKEN')
        return 'no-token'
    try:
        return run()
    except Exception as e:
        log('[异常] ' + traceback.format_exc())
        report('FAIL %s' % e)
        return 'fail'


if __name__ == '__main__':
    r = main()
    log('[完成] %s' % r)
    # 给 Termux 定时脚本判断退出码用
    raise SystemExit(0 if str(r).startswith(('ok', 'unchanged')) else 1)
