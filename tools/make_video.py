"""Render /tmp/chat.json (real model replies) as a chat-style video. Usage: make_video.py chat.json outdir"""
import html, json, os, re, subprocess, sys

chat = json.load(open(sys.argv[1]))
out = sys.argv[2]
os.makedirs(out, exist_ok=True)


def md(t):
    t = html.escape(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    lines, res, ul = t.split("\n"), [], False
    for l in lines:
        if l.strip().startswith("- "):
            if not ul: res.append("<ul>"); ul = True
            res.append("<li>" + l.strip()[2:] + "</li>")
        else:
            if ul: res.append("</ul>"); ul = False
            res.append(l + "<br>" if l.strip() else "")
    if ul: res.append("</ul>")
    return "".join(res)


CSS = """
body{margin:0;width:1280px;height:720px;font-family:Helvetica,Arial,sans-serif;background:linear-gradient(135deg,#1f2a44,#3b2f63);color:#fff;overflow:hidden}
.wrap{display:flex;height:720px}
.side{width:420px;padding:48px 36px;box-sizing:border-box}
.logo{font-size:34px;font-weight:700}.sub{opacity:.8;margin-top:8px;font-size:18px;line-height:1.35}
.cap{margin-top:34px;font-size:22px;line-height:1.35;background:rgba(255,255,255,.12);border-radius:14px;padding:18px}
.owner{margin-top:26px}.note{background:#fff;color:#223;border-radius:12px;padding:12px 14px;font-size:17px;margin-top:10px;border-left:6px solid #35c07a}
.phone{width:760px;margin:24px 40px 24px 0;background:#e9eef5;border-radius:26px;color:#1b2430;display:flex;flex-direction:column;overflow:hidden}
.top{background:#2a7be4;color:#fff;padding:16px 22px;font-size:21px;font-weight:600}
.msgs{flex:1;padding:16px 20px;display:flex;flex-direction:column;justify-content:flex-end;gap:10px}
.m{max-width:78%;padding:10px 14px;border-radius:16px;font-size:19px;line-height:1.3}
.u{align-self:flex-end;background:#d3ecff;border-bottom-right-radius:4px}.b{align-self:flex-start;background:#fff;border-bottom-left-radius:4px}
.m ul{margin:4px 0 4px 18px;padding:0}
"""


def page(msgs, notes, cap, title):
    ms = "".join(f'<div class="m {k}">{md(t)}</div>' for k, t in msgs)
    ns = "".join(f'<div class="note">{html.escape(n)}</div>' for n in notes)
    own = f'<div class="owner"><b>Owner\'s Telegram</b>{ns}</div>' if notes else ""
    return f"""<html><head><meta charset=utf-8><style>{CSS}</style></head><body><div class=wrap>
<div class=side><div class=logo>ChairFlow</div><div class=sub>AI booking assistant for barbershops<br>Nebius Token Factory, GLM-5.4</div>
<div class=cap>{html.escape(cap)}</div>{own}</div>
<div class=phone><div class=top>{html.escape(title)}</div><div class=msgs>{ms}</div></div></div></body></html>"""


def card(lines):
    b = "".join(f"<p style='font-size:{s}px;margin:12px 0'>{html.escape(t)}</p>" for s, t in lines)
    return f"<html><head><meta charset=utf-8><style>{CSS}</style></head><body><div style='padding:200px 120px'>{b}</div></body></html>"


frames = []  # (html, seconds)
frames.append((card([(60, "ChairFlow"), (30, "A Telegram assistant that books appointments for small barbershops."),
                     (24, "Real replies from GLM-5.4 on Nebius Token Factory. Nothing here is scripted.")]), 6))
caps = {"A": ["The customer asks for services. Prices come from a tool, not from the model's memory.",
              "The assistant checks free slots and summarises the booking before acting.",
              "Code rule: a booking is created only after the customer says yes."],
        "B": ["A second customer, in Dutch. 14:00 is already taken, so the assistant offers other times.",
              "The customer picks 14:30 and the assistant asks for a yes.",
              "Booked. The owner gets a notification. Double booking is blocked in code."]}
shown, notes, idx = {}, [], {"A": 0, "B": 0}
for step in chat:
    c = step["chat"]
    msgs = shown.setdefault(c, [])
    ttl = "Customer A (English)" if c == "A" else "Customer B (Nederlands)"
    msgs.append(("u", step["user"]))
    cap = caps[c][idx[c]]
    frames.append((page(msgs, notes, cap, ttl), 3))
    msgs.append(("b", step["bot"]))
    notes += step["notify"]
    secs = max(5, min(9, len(step["bot"]) // 18))
    frames.append((page(msgs, notes, cap, ttl), secs))
    idx[c] += 1
frames.append((card([(48, "Cost: about 10 thousand tokens for this whole demo."), (28, "Code: github.com/niki4on/chairflow (MIT)"),
                     (24, "9 tests, double-booking and yes-before-booking rules enforced in code.")]), 6))
NARRATION = [
    "ChairFlow is a booking assistant for small barbershops. It runs on Nebius Token Factory, with the open model GLM five point four. These are real replies from the model.",
    "A customer asks what the shop offers.",
    "The model calls a tool to read the services. Prices come from the shop's file, not from the model's memory.",
    "The customer wants a haircut tomorrow afternoon.",
    "The model checks free slots through a second tool, then summarises the booking and asks for a yes.",
    "The customer says yes.",
    "Only now is the booking created. The code enforces this rule, not the prompt. The owner gets a notification.",
    "A second customer writes in Dutch and asks for the same time.",
    "That time is taken. Double booking is blocked in code, so the model offers the free times instead.",
    "The customer picks half past two.",
    "The model summarises in Dutch and asks for confirmation.",
    "The customer confirms.",
    "The booking is created and the owner is notified again.",
    "The whole demo used about ten thousand tokens. The code is open source under the MIT licence, with nine tests. Thank you.",
]
assert len(NARRATION) == len(frames), (len(NARRATION), len(frames))
durs = []
for i, (h, s) in enumerate(frames):
    subprocess.run(["flite", "-voice", "slt", "-t", NARRATION[i], "-o", f"{out}/n{i:02d}.wav"], check=True, capture_output=True)
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{out}/n{i:02d}.wav"],
                             capture_output=True, text=True).stdout)
    durs.append(max(s, d + 0.8))
frames = [(h, durs[i]) for i, (h, _) in enumerate(frames)]
for i, (h, s) in enumerate(frames):
    open(f"{out}/f{i:02d}.html", "w").write(h)
    subprocess.run(["google-chrome", "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--window-size=1280,720",
                    f"--screenshot={out}/f{i:02d}.png", f"file://{out}/f{i:02d}.html"], check=True, capture_output=True)
with open(f"{out}/list.txt", "w") as f:
    for i, (_, s) in enumerate(frames):
        f.write(f"file 'f{i:02d}.png'\nduration {s}\n")
    f.write(f"file 'f{len(frames)-1:02d}.png'\n")
with open(f"{out}/alist.txt", "w") as f:
    for i, (_, sec) in enumerate(frames):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out}/n{i:02d}.wav", "-af", f"apad=whole_dur={sec}", "-ar", "44100", f"{out}/p{i:02d}.wav"], check=True)
        f.write(f"file 'p{i:02d}.wav'\n")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{out}/alist.txt", "-c:a", "aac", f"{out}/audio.m4a"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{out}/list.txt", "-vf", "fps=15,format=yuv420p",
                "-c:v", "libx264", "-crf", "26", f"{out}/video_only.mp4"], check=True)
print(sum(s for _, s in frames), "seconds,", len(frames), "frames")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{out}/video_only.mp4", "-i", f"{out}/audio.m4a", "-c:v", "copy", "-c:a", "copy", "-shortest", f"{out}/chairflow_demo.mp4"], check=True)
