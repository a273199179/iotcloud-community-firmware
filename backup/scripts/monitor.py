#!/usr/bin/env python3
"""Monitor GitHub Actions run until completion; print status changes."""
import sys, time, gh_build

repo = gh_build.myrepo()
rid = sys.argv[1] if len(sys.argv) > 1 else '49558847353'
max_wait = int(sys.argv[2]) if len(sys.argv) > 2 else 1800  # seconds
interval = 20

last = {}
t0 = time.time()
while time.time() - t0 < max_wait:
    try:
        run = gh_build.api('GET', '/repos/%s/actions/runs/%s' % (repo, rid))
        status = run.get('status')
        conclusion = run.get('conclusion')
        jobs = gh_build.api('GET', '/repos/%s/actions/runs/%s/jobs?per_page=100' % (repo, rid))
        cur = {}
        for j in jobs.get('jobs', []):
            cur[j['id']] = (j['name'], j['status'], j['conclusion'])
        changed = []
        for jid, (name, st, cc) in cur.items():
            if jid not in last or last[jid] != (st, cc):
                changed.append('    [%s] %s -> %s%s' % (name, st, cc or '', ''))
        if changed:
            print('=== t=%ds run=%s conclusion=%s ===' % (int(time.time()-t0), status, conclusion), flush=True)
            for c in changed:
                print(c, flush=True)
        last = {jid: (st, cc) for jid, (_, st, cc) in cur.items()}
        if status == 'completed':
            print('RUN_COMPLETED conclusion=%s' % conclusion, flush=True)
            break
    except SystemExit as e:
        print('api error, retry', flush=True)
    time.sleep(interval)
else:
    print('MONITOR_TIMEOUT', flush=True)
