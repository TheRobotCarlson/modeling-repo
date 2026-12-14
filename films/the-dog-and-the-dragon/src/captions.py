import json, re, math, itertools
import soundfile as sf, numpy as np

script = json.load(open("build/plan.json"))["lines"]
wave = sf.read("build/dry.wav", dtype="f")[0]
vol = np.sqrt(np.mean(wave.reshape(-1, 240) ** 2, axis=1))


def norm(x):
    return re.sub("[^a-z]", "", x.lower())


def unit(words, i):
    if not 0 < i < len(words):
        return 0
    l = words[i - 1].strip("”").lower()
    r = norm(words[i])
    w = 0.0
    if l[-1] in ".?!":
        w -= 3.4
    if l[-1] in ",…":
        w -= 2
    if r in "because then but and so while when as where if that yet until who which".split():
        w -= 1.18
    if r in "he she the his they her how each for to on in of a an with by where what".split():
        w -= 0.34
    if (
        l
        in "a the on of into with to from by his he she her in for as very any all and or that out him their your they my its was would had i we did have could me not you is at so".split()
    ):
        w += 2.9
    return w


def wrap(words):
    s = " ".join(words)
    if len(s) <= 41:
        return s
    opts = []
    for i in range(1, len(words)):
        a = " ".join(words[:i])
        b = " ".join(words[i:])
        if max(len(a), len(b)) > 43:
            continue
        cost = (abs(len(a) - len(b)) / 13) ** 1.8 + unit(words, i) + (0 if len(a) <= len(b) else 0.3)
        opts.append((cost, a + "\n" + b))
    if not opts:
        return ""
    return min(opts)[1]


def splitcue(tokens):
    ln = len(" ".join(tokens))
    if ln <= 80 and wrap(tokens):
        return [0, len(tokens)]
    for n in (2, 3, 4):
        opts = []
        for cuts in itertools.combinations(range(2, len(tokens) - 1), n - 1):
            cuts = [0] + list(cuts) + [len(tokens)]
            cost = 0
            for i, j in zip(cuts, cuts[1:]):
                txt = " ".join(tokens[i:j])
                if len(txt) < 18 or len(txt) > 82 or not wrap(tokens[i:j]):
                    break
                cost += ((len(txt) - ln / n) / 17) ** 2 + 1.65 * unit(tokens, i)
            else:
                opts.append((cost, cuts))
        if opts:
            return min(opts)[1]
    raise ValueError(tokens)


def ms(t):
    ts = round(t * 1e3)
    return "%02d:%02d:%02d,%03d" % (ts // 3600000, ts // 60000 % 60, ts // 1000 % 60, ts % 1000)


chunks = []
for k, q in script.items():
    tokens = q["cap"].split()
    start, end = q["t"], q["stop"]
    cuts = splitcue(tokens)
    ts = [start - 0.066]
    for i in cuts[1:-1]:
        exp = start + (end - start) * (
            0.47 * (i / len(tokens)) + 0.53 * len(" ".join(tokens[:i])) / len(q["cap"])
        )
        r = exp

        # Boundaries at the nearest short pause
        j = round(r * 100)
        frame = np.arange(max(j - 21, 0), j + 20)
        quiet = frame[np.argmin(7.5 * vol[frame] + ((frame - j) * 0.038) ** 2)] / 100
        ts.append(quiet - 0.04)
    ts.append(end + min(0.42, q["p"] * 0.62))
    for j, (a, b) in enumerate(zip(cuts, cuts[1:])):
        chunks.append([ts[j], ts[j + 1], wrap(tokens[a:b]), k])
for i, c in enumerate(chunks):
    if i + 1 < len(chunks):
        c[1] = min(c[1], chunks[i + 1][0] - 0.042)
assert "".join("".join(z[2].split()) for z in chunks) == "".join(
    "".join(q["cap"].split()) for q in script.values()
)
with open("build/english.srt", "w") as f:
    for i, (a, b, s, k) in enumerate(chunks, 1):
        assert b - a >= 0.48, (s, b - a)
        if len(s) / (b - a) > 23:
            print(k, round(len(s) / (b - a), 1), "cps", s)
        f.write(f"{i}\n{ms(a)} --> {ms(b)}\n{s}\n\n")
print(
    len(chunks),
    "cues.",
    round(np.mean([len(s) / (b - a) for a, b, s, k in chunks]), 1),
    "characters per second",
)
