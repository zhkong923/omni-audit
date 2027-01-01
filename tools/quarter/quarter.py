"""Offline paired quarter localization, matching OmniAudit rqx_time_confirm_v1."""
import argparse
import hashlib
import io
import itertools
import json
import math
import random
import wave
from pathlib import Path

import numpy as np

SEED = 26122701
RATE = 16000
ARMS = ("duration", "boundaries")
LETTERS = "ABCD"
WORDS = ("first", "second", "third", "fourth")


def design():
    """Preserve the order of random draws in the frozen v1 generator."""
    rng = random.Random(SEED)
    pool = []
    for quarter, key in itertools.product(range(4), repeat=2):
        orders = [x for x in itertools.permutations(range(4)) if x[key] == quarter]
        rng.shuffle(orders)
        for d, near in itertools.product(range(3), range(2)):
            sec = 6 + 2*d
            side = {0: 1, 3: 0}[quarter] if quarter in (0, 3) else rng.randrange(2)
            ms = rng.randint(300, 420) if near else rng.randint(600, 720)
            center = (quarter+side)*sec*RATE//4 + (1-2*side)*16*ms
            pool.append((sec, center, rng.randint(400, 1100), orders.pop(),
                         (quarter+key+d+near) % 2, key))
    rng.shuffle(pool)
    return pool


def render(sec, center, hz):
    pcm = np.zeros(sec*RATE, dtype="<i2")
    tone = 6000*np.sin(2*np.pi*hz*np.arange(6400)/RATE)
    fade = np.linspace(0, 1, 160)
    tone[:160] *= fade
    tone[-160:] *= fade[::-1]
    pcm[center-3200:center+3200] = tone.round().astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", ""))
        out.writeframes(pcm.tobytes())
    return buf.getvalue()


def manifest(folder=None, write=False):
    rows = []
    hashes = set()
    for j, (sec, center, hz, order, first, key) in enumerate(design()):
        data = render(sec, center, hz)
        name = f"tone{j:03}.wav"
        if folder is not None:
            path = folder/name
            if write:
                with path.open("xb") as f:
                    f.write(data)
            if path.read_bytes() != data:
                raise ValueError(f"Changed audio: {name}")
        digest = hashlib.sha256(data).hexdigest()
        if digest in hashes:
            raise ValueError("Duplicate waveform")
        hashes.add(digest)
        with wave.open(io.BytesIO(data), "rb") as f:
            samples = np.frombuffer(f.readframes(f.getnframes()), "<i2")
        active = np.flatnonzero(np.any(samples.reshape(4, -1), axis=1))
        if active.tolist() != [order[key]]:
            raise ValueError("Audio and gold disagree")
        for arm in [first, 1-first]:
            labels = [WORDS[q] + (f" ({q*sec/4:.1f} to {(q+1)*sec/4:.1f} seconds)"
                                  if arm else "") for q in order]
            prompt = (f"The audio lasts {sec:.1f} seconds. In which quarter of the clip "
                      "does the beep occur?\n")
            prompt += "".join(f"{a}. {label}\n" for a, label in zip(LETTERS, labels))
            rows.append(dict(id=f"t{j:03}-{arm}", audio=name, sha256=digest,
                             condition=ARMS[arm], prompt=prompt+"Answer with only the option letter.",
                             gold=LETTERS[key], quarter=order[key]+1, order=[q+1 for q in order]))
    return rows


def write_rows(path, rows):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        for row in rows:
            print(json.dumps(row, sort_keys=True), file=out)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def read_rows(path):
    with path.open(encoding="utf-8-sig") as f:
        rows = []
        for number, line in enumerate(f, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line, object_pairs_hook=unique_object))
                except ValueError as exc:
                    raise ValueError(f"Invalid JSON on line {number}: {exc}") from exc
        return rows


def inputs(rows):
    return [{k: row[k] for k in ("id", "audio", "sha256", "condition", "prompt")} for row in rows]


def export(folder):
    folder.mkdir(parents=True, exist_ok=False)
    rows = manifest(folder, write=True)
    write_rows(folder/"inputs.jsonl", inputs(rows))
    write_rows(folder/"key.jsonl", [{k: r[k] for k in ("id", "gold", "quarter", "order")} for r in rows])
    write_rows(folder/"mock.jsonl", [dict(id=r["id"], answer="A") for r in rows])


def score(rows, answers):
    by_id = {}
    for r in answers:
        if not isinstance(r, dict) or set(r) != {"id", "answer"} or not isinstance(r["id"], str):
            raise ValueError("Expected id and answer")
        if r["id"] in by_id or r["answer"] not in (*LETTERS, None):
            raise ValueError("Duplicate ID or invalid normalized answer")
        by_id[r["id"]] = r["answer"]
    if len(rows) != 192 or len(by_id) != 192 or set(by_id) != {r["id"] for r in rows}:
        raise ValueError("Expected all 192 distinct IDs, use null for failed calls")
    pairs = {}
    for r in rows:
        pair = pairs.setdefault(r["sha256"], {})
        if r["condition"] in pair:
            raise ValueError("Duplicate arm")
        pair[r["condition"]] = r
    if len(pairs) != 96:
        raise ValueError("Expected 96 pairs")
    changes = []
    for pair in pairs.values():
        a, b = (pair[c] for c in ARMS)
        if any(a[k] != b[k] for k in ("order", "gold", "quarter", "audio")):
            raise ValueError("Misaligned pair")
        changes.append([a["quarter"], *[int(by_id[r["id"]] == r["gold"]) for r in (a,b)],
                        *[int(by_id[r["id"]] is None) for r in (a,b)]])
    q, a, b, ia, ib = np.array(changes).T
    delta = b-a
    gain, loss = int(sum(delta > 0)), int(sum(delta < 0))
    n = gain+loss
    p = min(1., 2*sum(math.comb(n, k) for k in range(min(gain, loss)+1))/2**n)
    boot = np.random.default_rng(SEED).integers(96, size=(20000, 96))
    complete = (ia+ib == 0)
    return dict(pairs=96, correct=[int(sum(a)), int(sum(b))], invalid=[int(sum(ia)), int(sum(ib))],
                improved=gain, regressed=loss, net_pp=float(delta.mean()*100),
                ci95_pp=(100*np.quantile(delta[boot].mean(1), [.025,.975])).tolist(),
                exact_p=p, complete_pairs=int(sum(complete)),
                complete_pp=float(delta[complete].mean()*100) if complete.any() else None,
                by_quarter=[dict(quarter=i, pairs=int(sum(q==i)), initial_errors=int(sum(1-a[q==i])),
                                 net=int(sum(delta[q==i]))) for i in range(1,5)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    commands.add_parser("export").add_argument("folder", type=Path)
    sc = commands.add_parser("score")
    sc.add_argument("folder", type=Path)
    sc.add_argument("answers", type=Path)
    args = parser.parse_args()
    if args.cmd == "export":
        export(args.folder)
    else:
        rows = manifest(args.folder)
        if inputs(rows) != read_rows(args.folder/"inputs.jsonl"):
            raise ValueError("Input drift")
        print(json.dumps(score(rows, read_rows(args.answers)), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
