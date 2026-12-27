# -*- coding: utf-8 -*-
"""逐条 HTTP 验证候选公开资源，输出 _scratch/url_check.json。"""
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

import requests

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from candidates import RAW  # noqa: E402

PROXY = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36',
      'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
      'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'}


def check(item):
    name, url = item[0], item[1]
    last = ''
    for method in ('get', 'head'):
        try:
            r = requests.request(method, url, headers=UA, proxies=PROXY, timeout=20,
                                 allow_redirects=True, verify=False)
            last = f'{method}:{r.status_code}'
            if 200 <= r.status_code < 400:
                return {'name': name, 'url': url, 'ok': True, 'status': r.status_code, 'final': r.url}
        except Exception as exc:  # noqa: BLE001
            last = f'{method}:ERR {type(exc).__name__}'
    return {'name': name, 'url': url, 'ok': False, 'status': 0, 'error': last}


def main():
    requests.packages.urllib3.disable_warnings()
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(check, RAW))
    out = HERE / 'url_check.json'
    out.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding='utf-8')
    ok = [r for r in results if r['ok']]
    bad = [r for r in results if not r['ok']]
    print(f'总候选 {len(results)} | 通过 {len(ok)} | 失败 {len(bad)}')
    for r in bad:
        print('  FAIL', r['name'], r['url'], r.get('error'))
    dup = {}
    for r in ok:
        dup.setdefault(r['final'].rstrip('/'), []).append(r['name'])
    for k, v in dup.items():
        if len(v) > 1:
            print('  DUP', k, v)


if __name__ == '__main__':
    main()