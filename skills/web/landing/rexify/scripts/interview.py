#!/usr/bin/env python3
"""The questions rexify asks before it designs: the choices only the project's owner can make.
Each comes with a suggestion read from the facts and the reason for it, and the answers are
kept in landing/answers.json so a later build never has to guess.

    python3 scripts/interview.py start landing/facts.json --out landing/answers.json
    python3 scripts/interview.py ask landing/answers.json            # the questions still open
    python3 scripts/interview.py answer landing/answers.json mode=dark mobile=no
    python3 scripts/interview.py accept landing/answers.json         # take every suggestion
    python3 scripts/interview.py flags landing/answers.json          # the build options they mean

build_page.py --answers landing/answers.json builds from them; a flag given on its command
line wins. Starting again keeps the answers already given.
"""
import argparse
import json
import os
import sys

MOBILE_PLATFORMS = {"ios", "ipados", "android", "watchos"}
MOBILE_LANGUAGES = {"swift", "kotlin", "dart", "objective-c"}
YES_NO = ["yes", "no"]


def values(facts, key):
    return [str(x.get("value")) for x in facts.get(key) or [] if isinstance(x, dict)]


def mobile_evidence(facts):
    """The facts that say the project runs on a phone, if any."""
    found = [p for p in values(facts, "platforms") if p.lower() in MOBILE_PLATFORMS]
    found += [lang for lang in values(facts, "languages") if lang.lower() in MOBILE_LANGUAGES]
    found += values(facts, "mobile")
    return found


def alias_group(facts):
    """The first group of names that run the same command, if any."""
    for a in facts.get("aliases") or []:
        v = a.get("value") if isinstance(a, dict) else None
        if isinstance(v, dict) and len(v.get("names") or []) > 1:
            return v
    return None


def questions(facts):
    name = (values(facts, "name") or ["the project"])[0]
    mobile = mobile_evidence(facts)
    group = alias_group(facts)
    command = [] if not group else [
        {"key": "command", "question": "Which name of the command should the page show after install?",
         "options": list(group["names"]), "suggestion": group["short"],
         "why": f"{' and '.join(group['names'])} run the same command; people type the shortest."}]
    return command + [
        {"key": "audience", "question": "Who is the page for, and what should they do after reading it?",
         "options": None, "suggestion": None,
         "why": "Only you know who you want to reach; the headline and the first button follow from it."},
        {"key": "mode", "question": "Should the page be dark or light when someone first opens it?",
         "options": ["dark", "light"], "suggestion": "dark",
         "why": "Screens of a product read best on a dark page; light suits a calmer, document-like product."},
        {"key": "switch", "question": "Should visitors be able to switch between dark and light?",
         "options": YES_NO, "suggestion": "yes",
         "why": "A switch lets people read in the mode they prefer; the page then needs light versions of its pictures."},
        {"key": "layout", "question": "Should the page be one long column, or a grid of rounded panels?",
         "options": ["stack", "panels"], "suggestion": "panels",
         "why": "Panels give each part of the story its own frame and suit products with screens to show."},
        {"key": "mobile", "question": f"Should the page show {name} on a phone?",
         "options": YES_NO, "suggestion": "yes" if mobile else "no",
         "why": (f"The repo shows a phone version ({', '.join(mobile)})." if mobile else
                 "The repo shows no mobile app, so a phone picture would show something that does not exist.")},
        {"key": "references", "question": "Is there a page whose look you admire and want this one to feel like?",
         "options": None, "suggestion": "none",
         "why": "A reference sets the feel; only its style is borrowed, never its words, pictures or layout."},
        {"key": "loops", "question": "Should the product pictures move (short silent loops), or stay still?",
         "options": YES_NO, "suggestion": "yes",
         "why": "A short loop shows what the product does; stills are lighter and need no video tools."},
        {"key": "single_file", "question": "Do you also want the whole page as one file you can send or upload?",
         "options": YES_NO, "suggestion": "no",
         "why": "One file is easy to share, but every picture and video goes inside it, so it is larger."},
    ]


def load_doc(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_doc(path, doc):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2)
        f.write("\n")


def start(facts, out):
    """Write the questions with fresh suggestions, keeping any answers already given."""
    old = {}
    if os.path.exists(out):
        old = {q["key"]: q.get("answer") for q in load_doc(out).get("questions", [])}
    qs = questions(facts)
    for q in qs:
        q["answer"] = old.get(q["key"])
    doc = {"about": "rexify's questions before it designs; answer with interview.py answer",
           "questions": qs}
    save_doc(out, doc)
    return doc


def answer(path, given):
    doc = load_doc(path)
    by_key = {q["key"]: q for q in doc["questions"]}
    for key, value in given.items():
        if key not in by_key:
            raise SystemExit(f"interview: no question '{key}'; there are {', '.join(by_key)}")
        q = by_key[key]
        value = str(value).strip()
        if value == "suggested":
            value = q["suggestion"]
        if q["options"] and value not in q["options"]:
            raise SystemExit(f"interview: {key} is one of {', '.join(q['options'])}, not '{value}'")
        if not value:
            raise SystemExit(f"interview: {key} needs an answer")
        q["answer"] = value
    save_doc(path, doc)
    return doc


def unanswered(path):
    return [q for q in load_doc(path)["questions"] if q.get("answer") is None]


def accept(path):
    """Take the suggestion for every open question that has one."""
    doc = load_doc(path)
    for q in doc["questions"]:
        if q.get("answer") is None and q.get("suggestion") is not None:
            q["answer"] = q["suggestion"]
    save_doc(path, doc)
    return doc


def chosen(path):
    """{key: answer, or the suggestion when unanswered} and the keys still open."""
    doc = load_doc(path)
    picked, open_ = {}, []
    for q in doc["questions"]:
        if q.get("answer") is None:
            open_.append(q["key"])
            picked[q["key"]] = q.get("suggestion")
        else:
            picked[q["key"]] = q["answer"]
    return picked, open_


def build_options(path):
    """{layout, mode, switch, mobile} for build_page.py, and the questions still open among them."""
    picked, open_ = chosen(path)
    opts = {"layout": picked.get("layout") or "stack", "mode": picked.get("mode") or "dark",
            "switch": picked.get("switch") != "no", "mobile": picked.get("mobile") != "no"}
    return opts, [k for k in open_ if k in ("layout", "mode", "switch", "mobile")]


def command_choice(path):
    """{use, names} when the command has several names, for the lint; else None."""
    doc = load_doc(path)
    for q in doc["questions"]:
        if q["key"] == "command":
            return {"use": q.get("answer") or q.get("suggestion"), "names": q["options"]}
    return None


def flags(path):
    o, _ = build_options(path)
    out = ["--layout", o["layout"], "--mode", o["mode"]]
    if not o["switch"]:
        out.append("--no-switch")
    if not o["mobile"]:
        out.append("--mobile=false")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start", help="write the questions with suggestions from the facts")
    s.add_argument("facts")
    s.add_argument("--out", required=True)
    for name in ("ask", "accept", "flags"):
        sub.add_parser(name).add_argument("answers")
    a = sub.add_parser("answer", help="key=value ... (value 'suggested' takes the suggestion)")
    a.add_argument("answers")
    a.add_argument("pairs", nargs="+")
    args = p.parse_args(argv)

    if args.cmd == "start":
        doc = start(load_doc(args.facts), args.out)
        print(f"wrote {args.out}: {len(doc['questions'])} questions, "
              f"{sum(q['answer'] is None for q in doc['questions'])} to ask")
    elif args.cmd == "ask":
        left = unanswered(args.answers)
        if not left:
            print("Every question is answered.")
        for n, q in enumerate(left, 1):
            print(f"{n}. {q['question']}")
            if q["options"]:
                print(f"   Choices: {' or '.join(q['options'])}.")
            if q["suggestion"] is not None:
                print(f"   Suggested: {q['suggestion']}. {q['why']}")
            else:
                print(f"   {q['why']}")
    elif args.cmd == "answer":
        given = {}
        for pair in args.pairs:
            if "=" not in pair:
                raise SystemExit(f"interview: give key=value, not '{pair}'")
            k, v = pair.split("=", 1)
            given[k.strip()] = v
        answer(args.answers, given)
        print(f"answered {', '.join(given)}; {len(unanswered(args.answers))} still open")
    elif args.cmd == "accept":
        accept(args.answers)
        left = [q["key"] for q in unanswered(args.answers)]
        print("took the suggestions" + (f"; still open: {', '.join(left)}" if left else ""))
    elif args.cmd == "flags":
        print(" ".join(flags(args.answers)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
