#!/usr/bin/env python3
"""Find and download the m1-full-firmware artifact from a completed run."""
import sys, os, io, zipfile, gh_build

repo = gh_build.myrepo()
rid = sys.argv[1] if len(sys.argv) > 1 else '49558847353'
outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'built_firmware')
os.makedirs(outdir, exist_ok=True)

# list artifacts
d = gh_build.api('GET', '/repos/%s/actions/runs/%s/artifacts?per_page=100' % (repo, rid))
arts = d.get('artifacts', [])
print('artifacts 总数:', d.get('total_count'))
for a in arts:
    print('  ', a['id'], a['name'], a.get('size_in_bytes', a.get('size', '?')), 'bytes')

target = [a for a in arts if a['name'] == 'm1-full-firmware']
if not target:
    print('未找到 m1-full-firmware, 尝试模糊匹配...')
    target = [a for a in arts if 'm1' in a['name'].lower() and 'firmware' in a['name'].lower()]
if not target:
    print('NO_M1_ARTIFACT'); sys.exit(2)

a = target[0]
print('选定 artifact:', a['name'], 'id=', a['id'])
# download zip via API (returns redirect to signed URL)
import subprocess
url = '%s/repos/%s/actions/artifacts/%s/zip' % (gh_build.API, repo, a['id'])
zpath = os.path.join(outdir, '_artifact.zip')
cmd = ['curl', '-fL', '--max-time', '300', '-H', 'Authorization: Bearer ' + gh_build.token(),
       '-H', 'Accept: application/vnd.github+json', '-H', 'User-Agent: m1-bemfa-builder',
       '-o', zpath, url]
subprocess.run(cmd, check=True)
data = open(zpath, 'rb').read()
print('下载 zip:', len(data), 'bytes')
with zipfile.ZipFile(io.BytesIO(data)) as z:
    for info in z.infolist():
        print('  解压:', info.filename, info.file_size)
        z.extract(info, outdir)
print('解压完成 ->', outdir)
print('文件列表:')
for f in os.listdir(outdir):
    p = os.path.join(outdir, f)
    print('  ', f, os.path.getsize(p), 'bytes')
