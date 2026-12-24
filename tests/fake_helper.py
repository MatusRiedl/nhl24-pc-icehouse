"""Stands in for icehouse-engine.exe: the same JSON lines. save asks first, then writes slowly."""
import json
import sys
import threading
import time

out, answers = threading.Lock(), {}
sys.stdin.reconfigure(encoding="utf-8")


def send(m):
    with out:
        sys.stdout.write(json.dumps(m) + "\n")
        sys.stdout.flush()


def push(writing=False, **slices):
    send({"seq": 1, "writing": writing, "slices": slices})


def work(m):
    name, args = m["call"], m["args"]
    if name == "die":
        sys.stderr.write("boom\n")
        sys.stderr.flush()
        import os
        os._exit(3)
    if name == "bad":
        return send({"id": m["id"], "error": "No such player."})
    if name == "edit":
        push(save={"edits_count": args[0]})
    if name == "save":
        answers["q"] = threading.Event()
        push(question={"id": 7, "title": "Save?"})
        answers["q"].wait()
        push(True, question=None)
        time.sleep(1)
        open(sys.argv[1], "w").write("saved")
        push(False, save={"edits_count": 0})
    if name == "answer":
        answers["q"].set()
    send({"id": m["id"], "result": [name, args]})


send({"ready": True})
push(rail={"rows": ["EDM é"]})
busy = []
for line in sys.stdin:
    t = threading.Thread(target=work, args=(json.loads(line),), daemon=True)
    t.start()
    busy.append((t, line))
for t, line in busy:                 # like the real one: a write that has begun is finished
    if '"save"' in line:
        t.join(5)
