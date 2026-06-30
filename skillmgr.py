#!/usr/bin/env python
"""skillmgr - python skillmgr.py [search <词>|stats|md|json]"""
import os, sys, json

SK = r"C:\Users\llc85\.agents\skills"

def parse(d):
    f = os.path.join(d, "SKILL.md")
    if not os.path.exists(f): return None
    t = open(f, encoding="utf-8").read()
    desc = ""
    if t.startswith("---"):
        e = t.find("---", 3)
        if e > 0:
            for l in t[3:e].split("\n"):
                if l.strip().startswith("description:"):
                    desc = l.split(":",1)[1].strip().strip('"')
    return {"name": os.path.basename(d), "desc": desc[:100]}

def scan():
    out = []
    for item in sorted(os.listdir(SK)):
        p = os.path.join(SK, item)
        if os.path.isdir(p):
            info = parse(p)
            if info:
                out.append(info)
    return out

def main():
    s = scan()
    a = sys.argv[1:]
    if not a:
        for i in s: print(f"  {i['name']:<30} {i['desc']}")
        print(f"\n  {len(s)} skills")
        return
    c = a[0]
    if c == "stats":
        print(f"{len(s)} skills in {SK}")
    elif c == "search":
        q = " ".join(a[1:]).lower()
        r = [i for i in s if q in i["name"].lower() or q in i["desc"].lower()]
        for i in r: print(f"  {i['name']:<30} {i['desc']}")
        print(f"  {len(r)}/{len(s)} matched")
    elif c == "md":
        with open("skills.md","w",encoding="utf-8") as f:
            for i in s: f.write(f"- **{i['name']}** | {i['desc']}\n")
        print(f"skills.md ({len(s)} skills)")
    elif c == "json":
        json.dump(s, open("skills.json","w",encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"skills.json ({len(s)} skills)")

if __name__ == "__main__":
    main()
