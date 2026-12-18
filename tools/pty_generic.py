#!/usr/bin/env python3
"""Запуск консольной программы в pty, автоподача ответов по приглашению и транскрипт.

Использование:
  pty_generic.py --cmd "venv/bin/python -u app.py" --cwd DIR --questions "q1|q2" \
      --prompt-regex "Ваш вопрос:" --out raw.txt [--answers-json times.json] [--exit-cmd exit]
Время ответа считается от отправки вопроса до следующей строки-приглашения (появления prompt-regex).
"""
import argparse, json, os, pty, re, select, subprocess, sys, time

ap = argparse.ArgumentParser()
ap.add_argument("--cmd", required=True)
ap.add_argument("--cwd", default=".")
ap.add_argument("--questions", default="")
ap.add_argument("--prompt-regex", default="")
ap.add_argument("--out", required=True)
ap.add_argument("--times", default="")
ap.add_argument("--exit-cmd", default="")
ap.add_argument("--timeout", type=int, default=600)
args = ap.parse_args()

cmd = args.cmd.split()
if not os.path.isabs(cmd[0]) and "/" in cmd[0]:
    cmd[0] = os.path.join(os.path.abspath(args.cwd), cmd[0])
questions = [q for q in args.questions.split("|") if q != ""] if args.questions else []
prompt_re = re.compile(args.prompt_regex) if args.prompt_regex else None

master, slave = pty.openpty()
env = dict(os.environ, PYTHONIOENCODING="utf-8", TERM="dumb", COLUMNS="120", LINES="2000")
p = subprocess.Popen(cmd, stdin=slave, stdout=slave, stderr=slave, cwd=args.cwd, env=env,
                     preexec_fn=os.setsid, close_fds=True)
os.close(slave)

buf = b""
lines = []
t0 = time.monotonic()
cur = None
times = []
state = "run"


def pump(timeout=0.05):
    global buf
    r, _, _ = select.select([master], [], [], timeout)
    if not r:
        return
    try:
        data = os.read(master, 65536)
    except OSError:
        return
    if not data:
        return
    buf += data
    while b"\n" in buf:
        ln, buf = buf.split(b"\n", 1)
        lines.append((time.monotonic(), ln.decode("utf-8", "replace").rstrip("\r")))


def send(s):
    os.write(master, (s + "\n").encode())


deadline = time.monotonic() + args.timeout
while time.monotonic() < deadline:
    pump()
    txt = buf.decode("utf-8", "replace")
    if prompt_re and prompt_re.search(txt) and state in ("run", "await"):
        if state == "await":
            cur["t_end"] = time.monotonic() - t0
            cur["seconds"] = round(cur["t_end"] - cur["t_send"], 3)
            cur.pop("_ts")
            times.append(cur)
            cur = None
        if questions:
            q = questions.pop(0)
            cur = {"question": q, "t_send": time.monotonic() - t0, "_ts": time.monotonic()}
            state = "await"
            send(q)
            buf = b""
            continue
        elif args.exit_cmd:
            send(args.exit_cmd)
            state = "closing"
            buf = b""
            continue
        else:
            state = "closing"
            buf = b""
            continue
    if p.poll() is not None:
        break
    time.sleep(0.02)

try:
    p.wait(timeout=20)
except Exception:
    p.kill()

if buf:
    lines.append((time.monotonic(), buf.decode("utf-8", "replace")))
out = "\n".join(ln for _, ln in lines)
open(args.out, "w", encoding="utf-8").write(out)
if args.times:
    json.dump(times, open(args.times, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(times, ensure_ascii=False, indent=2))
print("transcript:", args.out)
