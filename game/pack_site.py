"""Puts the website together for its artifact: python game/pack_site.py (from the repository's root), then publish the files that it names.
After that, python game/pack_site.py --published remembers them, so the next time names only what changed.

The files in the repository are the source. dist/site gets only what the page uses. Three things change on the way: source files become .txt
and sounds become .mp3, for an artifact serves those, and the heading font comes from its host, for an artifact can't load it from there."""
import hashlib, json, os, re, shutil, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "dist", "site")
FONT = "https://fonts.cdnfonts.com/s/13662/EuroStyle%20Normal.woff"
at = lambda *p: os.path.join(ROOT, *p)


def place(path):
    path = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def main():
    font = at("dist", "eurostyle.woff")
    os.makedirs(at("dist"), exist_ok=True)
    if not os.path.exists(font):
        with urllib.request.urlopen(urllib.request.Request(FONT, headers={"User-Agent": "Mozilla/5.0"})) as r, open(font, "wb") as f:
            f.write(r.read())
    shutil.rmtree(OUT, ignore_errors=True)
    texts = {p: open(at(p), encoding="utf-8").read() for p in ("index.html", "styles.css", "app.js", "guide.js", "data/site-content.json", "data/guide.json")}
    sources, content = json.load(open(at("data/source-files.json"), encoding="utf-8")), json.loads(texts["data/site-content.json"])
    for s in sources:
        s["text"] = "source/%s.txt" % s["path"].replace("/", "_")
        shutil.copyfile(at(s["path"]), place(s["text"]))
    content["sounds"] = [s for s in content["sounds"] if s["preview"]]
    for s in content["sounds"]:
        to = os.path.splitext(s["path"])[0] + "_" + s["path"].rsplit(".", 1)[1] + ".mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", at(s["path"]), "-map_metadata", "-1", "-b:a", "96k", place(to)], check=True)
        s["path"] = to
    texts["data/site-content.json"], texts["data/source-files.json"] = json.dumps(content, ensure_ascii=False), json.dumps(sources)
    # Of the command icons, those that the page can ask for: a title that app.js or the content names, and number 250, app.js's last resort.
    plain = lambda t: re.sub("[^a-z0-9]+", " ", t.lower()).strip()
    named = {plain(m) for m in re.findall(r"'([^'\n]*)'", texts["app.js"]) + re.findall(r'"([^"\n]*)"', texts["data/site-content.json"])}
    icons = [i for i in json.load(open(at("data/cmdicons.json"), encoding="utf-8")) if plain(i["title"]) in named or i["index"] == 250]
    texts["data/cmdicons.json"] = json.dumps(icons)
    for p, s in texts.items():
        with open(place(p), "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
    shutil.copyfile(font, place("assets/fonts/eurostyle.woff"))
    for p in sorted(set(re.findall(r"assets/[\w./ -]+?\.(?:png|gif|jpg|webp|svg)", "".join(texts.values())))):
        shutil.copyfile(at(p), place(p))
    files = [os.path.join(d, f) for d, _, fs in os.walk(OUT) for f in fs]
    print(len(files), "files,", sum(map(os.path.getsize, files)) // 1024, "KB in dist/site")
    now = {os.path.relpath(f, OUT).replace(os.sep, "/"): hashlib.sha256(open(f, "rb").read()).hexdigest() for f in files}
    seen = at("dist", "published.json")
    if "--published" in sys.argv:
        json.dump(now, open(seen, "w"))
    was = json.load(open(seen)) if os.path.exists(seen) else {}
    print("publish:", *sorted(f for f in now if was.get(f) != now[f]))
    print("remove:", *sorted(f for f in was if f not in now))


if __name__ == "__main__":
    main()
