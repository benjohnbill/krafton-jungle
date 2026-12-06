#!/usr/bin/env python3
"""rec.py -- minimal terminal recorder (asciicast v2), stdlib only.

usage: rec.py OUT.cast [--answer REGEX=TEXT ...] -- CMD [ARGS...]

Runs CMD in a pseudo-terminal, copies its output to stdout, and writes an
asciinema v2 cast (playable with `asciinema play` or asciinema-player).
--answer types TEXT (plus Enter) the first time REGEX appears in the output.
The demo uses it for the approval prompt so the run is reproducible; the
typed keys are echoed by the terminal and appear in the cast. Every
--answer that fired is logged to stderr with its time offset.
"""
import json, os, pty, re, select, sys, time

def main():
    argv = sys.argv[1:]
    out = argv.pop(0)
    answers = []
    while argv and argv[0] == "--answer":
        argv.pop(0)
        pat, _, text = argv.pop(0).partition("=")
        answers.append([re.compile(pat), text, False])
    if argv and argv[0] == "--":
        argv.pop(0)
    cols, rows = 120, 36
    pid, fd = pty.fork()
    if pid == 0:
        os.environ.update(COLUMNS=str(cols), LINES=str(rows), TERM="xterm-256color")
        os.execvp(argv[0], argv)
    import fcntl, struct, termios
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
    t0 = time.time()
    buf = ""
    with open(out, "w") as f:
        f.write(json.dumps({"version": 2, "width": cols, "height": rows, "timestamp": int(t0),
                            "title": os.path.basename(out), "env": {"TERM": "xterm-256color", "SHELL": "/bin/bash"}}) + "\n")
        while True:
            r, _, _ = select.select([fd], [], [], 0.5)
            if not r:
                if os.waitpid(pid, os.WNOHANG)[0]:
                    break
                continue
            try:
                data = os.read(fd, 65536)
            except OSError:
                break
            if not data:
                break
            s = data.decode("utf-8", "replace")
            sys.stdout.write(s); sys.stdout.flush()
            f.write(json.dumps([round(time.time() - t0, 6), "o", s]) + "\n"); f.flush()
            buf = (buf + s)[-4000:]
            for a in answers:
                if not a[2] and a[0].search(buf):
                    a[2] = True
                    time.sleep(1.5)  # leave the prompt on screen for a moment
                    print(f"[rec.py] typed {a[1]!r} at +{time.time()-t0:.1f}s", file=sys.stderr)
                    os.write(fd, (a[1] + "\r").encode())
    _, status = os.waitpid(pid, 0) if not os.WNOHANG else (0, 0)
    sys.exit(0)

if __name__ == "__main__":
    main()
