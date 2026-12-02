"""Debate mode: two members, one motion, three rounds, no winner.

  python3 -m kc.debate "Debt is a tool, not a sin" --a benjamin-franklin --b nikola-tesla
Each side quotes only its own library. Openings are independent; rebuttal and closing receive the other side's
issued quote inside a fenced claim. The record lists what each side said and who stayed silent. It never names a winner.
"""
import argparse

from .ask import Cabinet, render
from .llm import ChatClient


def fence(turn):
    if not turn or turn["status"] != "answer":
        return "NO APPLICABLE DATA on the other side's previous turn; address the motion only."
    return f'{turn["member"]} [{turn["fit"]}]: "{turn["quote"]}" [{turn["citation"]["title"]}]'


def run(cab: Cabinet, motion: str, a: str, b: str, rounds=("Opening", "Rebuttal", "Closing")):
    record, last = [], {a: None, b: None}
    for n, name in enumerate(rounds):
        turn = {}
        for side, other in ((a, b), (b, a)):
            claim = fence(last[other]) if n > 0 else None
            turn[side] = cab.answer(side, motion, claim=claim)
        last = turn
        record.append((name, turn))
    return record


def render_record(motion, a, b, record, cab):
    out = ["DEBATE RECORD", f"motion: {motion}", f"side A: {cab.members[a]['name']}", f"side B: {cab.members[b]['name']}", ""]
    tally = {a: 0, b: 0}
    for name, turn in record:
        out.append(name.upper())
        for side in (a, b):
            t = turn[side]
            if t["status"] == "answer":
                tally[side] += 1
                out.append(f'{t["member"]} [{t["fit"]}]: "{t["quote"]}"  [{t["citation"]["title"]}, {t["citation"]["year"]}]')
                out.append(f"  Clerk's note (not {t['member']}'s words): {t['framing']}")
            else:
                out.append(f'{t["member"]}: NO APPLICABLE DATA ({t["reason"]})')
        out.append("")
    out.append(f"SCOREBOARD  {cab.members[a]['name']}: answered {tally[a]} of {len(record)}.  {cab.members[b]['name']}: answered {tally[b]} of {len(record)}.")
    out.append("The moderator declares no winner. The reader decides.")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("motion")
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--model")
    ap.add_argument("--base-url")
    x = ap.parse_args(argv)
    cab = Cabinet(llm=ChatClient(base_url=x.base_url, model=x.model))
    for s in (x.a, x.b):
        if s not in cab.members:
            raise SystemExit(f"Unknown member: {s}")
    print(render_record(x.motion, x.a, x.b, run(cab, x.motion, x.a, x.b), cab))


if __name__ == "__main__":
    main()
