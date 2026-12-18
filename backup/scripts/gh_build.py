#!/usr/bin/env python3
"""Automate fork -> patch -> GitHub Actions build -> download firmware.

Token is read from gh_token.txt next to this script (never hardcoded).
Usage:
  python3 gh_build.py check
  python3 gh_build.py fork
  python3 gh_build.py branch
  python3 gh_build.py push
  python3 gh_build.py run
  python3 gh_build.py status [RUN_ID]
  python3 gh_build.py artifacts RUN_ID
"""
import sys, os, json, base64, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
TOKEN_FILE = os.path.join(HERE, "gh_token.txt")
UPSTREAM = "phicomm-io/iotcloud-community-firmware"
API = "https://api.github.com"
BRANCH = "feature/bemfa"  # working branch in the fork (must match branch policy feature/*)
MQTT_LOCAL = os.path.join(HERE, "mqtt.c")


def token():
    if not os.path.exists(TOKEN_FILE):
        print("NO_TOKEN_FILE", file=sys.stderr); sys.exit(2)
    t = open(TOKEN_FILE, encoding="utf-8").read().strip()
    if not t:
        print("EMPTY_TOKEN", file=sys.stderr); sys.exit(2)
    return t


def api(method, path, data=None):
    url = API + path
    headers = {
        "Authorization": "Bearer " + token(),
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "m1-bemfa-builder",
    }
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8", "ignore")
        print("HTTP_ERROR", e.code, err[:800], file=sys.stderr)
        sys.exit(1)


def cmd_check():
    u = api("GET", "/user")
    print("LOGIN", u.get("login"))
    print("NAME", u.get("name"))


def cmd_fork():
    u = api("GET", "/user")["login"]
    try:
        f = api("POST", "/repos/%s/forks" % UPSTREAM, {"name": "iotcloud-community-firmware"})
    except SystemExit:
        print("forkmayalreadyexist", file=sys.stderr)
        f = api("GET", "/repos/%s/iotcloud-community-firmware" % u)
    print("FORK", f.get("full_name"))
    # wait until fork is ready
    for i in range(30):
        d = api("GET", "/repos/%s/iotcloud-community-firmware" % u)
        if d.get("size", 0) > 0:
            print("READY size", d["size"], "default_branch", d.get("default_branch"))
            return
        time.sleep(2)
    print("FORK_NOT_READY", file=sys.stderr); sys.exit(1)


def myrepo():
    return api("GET", "/user")["login"] + "/iotcloud-community-firmware"


def cmd_branch():
    repo = myrepo()
    d = api("GET", "/repos/%s" % repo)
    print("DEFAULT", d.get("default_branch"))
    # create working branch from default if missing
    default = d.get("default_branch", "main")
    sha = api("GET", "/repos/%s/git/ref/heads/%s" % (repo, default))["object"]["sha"]
    try:
        api("POST", "/repos/%s/git/refs" % repo, {"ref": "refs/heads/%s" % BRANCH, "sha": sha})
        print("CREATED_BRANCH", BRANCH)
    except SystemExit:
        print("BRANCH_MAY_EXIST")


def put_file(path, content, message, branch=None):
    branch = branch or BRANCH
    repo = myrepo()
    enc = base64.b64encode(content if isinstance(content, bytes) else content.encode("utf-8")).decode()
    body = {"message": message, "content": enc, "branch": branch}
    try:
        cur = api("GET", "/repos/%s/contents/%s?ref=%s" % (repo, path, branch))
        body["sha"] = cur["sha"]
    except SystemExit:
        pass
    r = api("PUT", "/repos/%s/contents/%s" % (repo, path), body)
    print("COMMITTED", branch, path, "->", r.get("commit", {}).get("sha", "")[:12])


WORKFLOW = """name: Build BEMFA M1 firmware
on:
  workflow_dispatch:
jobs:
  build:
    runs-on: ubuntu-22.04
    steps:
      - uses: actions/checkout@v4
        with:
          ref: feature/bemfa
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          sudo apt-get update
          sudo apt-get install -y build-essential bzip2 curl git perl python3 zlib1g-dev libncurses5 libtinfo5 libc6-i386 qemu-user
          python3 -m pip install -r requirements-build.txt
      - name: Build M1 firmware
        env:
          GH_TOKEN: ${{ github.token }}
          PHICOMM_FIRMWARE_VARIANT: full
        run: ./M1/build.sh
      - name: Collect unsigned OTA
        run: |
          mkdir -p out
          cp build/m1-release/phicomm_m1.ota.bin out/phicomm_m1.ota.bin.raw
          cp build/m1-release/phicomm_m1.all.bin out/ 2>/dev/null || true
          (cd out && sha256sum *.bin *.raw > SHA256SUMS 2>/dev/null || true)
      - uses: actions/upload-artifact@v4
        with:
          name: bemfa-m1-firmware
          path: out/
          if-no-files-found: error
          retention-days: 7
"""


def cmd_push():
    mqtt = open(MQTT_LOCAL, "rb").read()
    put_file("M1/mqtt.c", mqtt, "bemfa: add sensor004 additive uplink")
    put_file(".github/workflows/bemfa-build.yml", WORKFLOW, "bemfa: add minimal build workflow")
    print("PUSH_DONE branch", BRANCH)


def cmd_run():
    repo = myrepo()
    r = api("POST", "/repos/%s/actions/workflows/bemfa-build.yml/dispatches" % repo, {"ref": BRANCH})
    print("DISPATCHED", BRANCH)


def cmd_status(run_id=None):
    repo = myrepo()
    if run_id:
        d = api("GET", "/repos/%s/actions/runs/%s" % (repo, run_id))
        print("RUN", d.get("id"), d.get("status"), d.get("conclusion"))
    else:
        d = api("GET", "/repos/%s/actions/workflows/bemfa-build.yml/runs?per_page=5" % repo)
        for r in d.get("workflow_runs", []):
            print("RUN", r.get("id"), r.get("status"), r.get("conclusion"), r.get("head_branch"))


def cmd_artifacts(run_id):
    repo = myrepo()
    d = api("GET", "/repos/%s/actions/runs/%s/artifacts" % (repo, run_id))
    for a in d.get("artifacts", []):
        print("ARTIFACT", a.get("id"), a.get("name"), a.get("size"), a.get("archive_download_url"))


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    cmd = sys.argv[1]
    {
        "check": cmd_check, "fork": cmd_fork, "branch": cmd_branch,
        "push": cmd_push, "run": cmd_run,
    }.get(cmd, lambda: None)()
    if cmd == "status":
        cmd_status(sys.argv[2] if len(sys.argv) > 2 else None)
    elif cmd == "artifacts":
        cmd_artifacts(sys.argv[2])


if __name__ == "__main__":
    main()
