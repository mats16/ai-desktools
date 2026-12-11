#!/usr/bin/env python3
"""usage: check.py [<skills のフォルダ>]   （--selftest で自己確認。プラグインの skills/ も確かめる）
スキルの形を確かめる（AGENTS.md の「Rules for changes」）: frontmatter が 1 行に 1 つの「キー: 値」で、値に引用符なしの「: 」などがない（pi は YAML として読めないスキルを黙って飛ばす。YAML の検査器ではない）、SKILL.md の name がフォルダの名前、description が 1,000 字以内、
本文が約 5,000 トークン以内（コンパクションのあと Claude Code が付け直すのは先頭の 5,000 トークン）、スキルのフォルダの直下の md がみな
SKILL.md から指されている（ほかのファイルからしか届かないファイルは、一部だけ読まれやすい）、md がみな 50 KB・2,000 行未満（pi の read はそこで切れ、続きを読まないモデルがいる。mats16/ai-desktools#38）、
md がほかのスキルの中のファイルを指さない（ほかのスキルは名前で呼び、その SKILL.md の表から開く。2026-10-31。前のパスを今のパスへ書き換える desk-migrate は除く）、スクリプトがほかのスキルの中か lib/ を指すパスを組まない、共有のスクリプトの写しが持ち主と同じ中身（2026-11-02。--sync で写す）、「`<スキル>` → <場面>」で指した場面が、そのスキルの SKILL.md の表の太字の見出しか # の見出しにある、ほかのスキルのファイルを名前だけで指さない。desk-kaizen の open も、変えるバージョンでこれを回す。標準ライブラリだけ。"""
import ast, fnmatch, json, re, shutil, sys, tempfile
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / "skills"
sys.path.insert(0, str(SKILLS / "desk-init" / "scripts"))
import desk  # noqa: E402  写しの表（desk.SHARED・desk.COPIES）は desk.py にだけ書く（ledger.py も同じ表で、写しの中の決まりの ID を数えない）

# スキルのあいだで同じ中身を持つもの（AGENTS.md の「Shared code」。2026-11-02）。SHARED はスクリプトの名前 → 持ち主のスキル、FILES はスクリプトでない写し → 持ち主。
# 直すのは持ち主だけ。ほかのスキルの scripts/ の同じ名前のファイルは写しで、--sync が持ち主から写し、点検が同じ中身かを見る。写しを足すときは、一度 cp してから --sync
SHARED, FILES = desk.SHARED, desk.COPIES
VENDOR = SKILLS.parent / "vendor" / "yomiyasu"  # 上流の yomiyasu（git subtree。中は直さない）。スキルには、動かすのに要るものだけを scripts/yomiyasu/ に写す
VENDOR_FILES = ("LICENSE", "UNICODE-LICENSE.txt", "scripts/markdown_visibility.py", "scripts/yomiyasu_lint.py", "scripts/yomiyasu_diff.py", "references/lists/*.txt")
KUMU = SKILLS.parent / "vendor" / "kumu"
KUMU_SKILLS = ("kumu-slides", "kumu-slides-composers")


def kumu_files(vendor=KUMU):
    """上流の写し。導入の文だけ、同梱した CLI のバージョンを先に確かめる案内を足す。"""
    meta = json.loads((vendor / "source.json").read_text())
    version = meta["version"]
    setup = (f"## Bundled CLI version\n\nThis skill is bundled from kumu v{version}. Before following any commands, check `kumu --version`. "
             f"Use it only if it reports exactly {version}. If it is missing or differs, preserve it and use the native binary from the pinned GitHub Release. "
             "Package registries can lag behind releases, so use this installer before the upstream package-manager examples. "
             f"First check `~/.kumu/versions/{version}/kumu --version`; reuse it if it reports exactly {version}. Otherwise install into that version-specific folder:\n\n"
             "```sh\n(\n  kumu_installer=$(mktemp) || exit\n  trap 'rm -f \"$kumu_installer\"' EXIT\n"
             f"  curl -fsSL -o \"$kumu_installer\" https://github.com/mats16/kumu/releases/download/v{version}/install.sh &&\n"
             f"    KUMU_DOWNLOAD_URL= KUMU_VERSION={version} KUMU_INSTALL_DIR=\"$HOME/.kumu/versions/{version}\" sh \"$kumu_installer\"\n)\n```\n\n"
             f"The installer selects the host's native binary and checks SHA256SUMS. Check `~/.kumu/versions/{version}/kumu --version` after installation, "
             f"then use that absolute executable path instead of `kumu` for every command. No Node, Bun or Python package install is needed. "
             "If the host is unsupported or the download fails, report the error instead of silently switching versions or package registries. "
             "See references/install.md for platform support and settings. Do not install extra skill copies with `kumu skills`; these skills are already bundled.\n\n")
    out = {}
    for name in KUMU_SKILLS:
        for f in (vendor / name).rglob("*"):
            if f.is_file():
                data = f.read_bytes()
                if f.name == "SKILL.md" and f.parent.name == name:
                    text = data.decode()
                    end = text.index("\n---\n", 4) + 5
                    notice = setup if name == "kumu-slides" else setup.replace("references/install.md", "the kumu-slides skill installation reference")
                    data = (text[:end] + "\n" + notice + text[end:]).encode()
                elif f.relative_to(vendor / name).as_posix() == "references/install.md":
                    data = (setup + data.decode().replace("Read this only when `kumu --version` fails.", "Read this when kumu is missing or differs from the bundled CLI version. Use the pinned commands above before the general installation examples below.")).encode()
                out[f"{name}/{f.relative_to(vendor / name).as_posix()}"] = data
        out[f"{name}/LICENSE"] = (vendor / "LICENSE").read_bytes()
    return out


def kumu_problems(skills=SKILLS, vendor=KUMU):
    want = kumu_files(vendor)
    have = {f.relative_to(skills).as_posix() for name in KUMU_SKILLS for f in (skills / name).rglob("*") if f.is_file() and "__pycache__" not in f.parts}
    bad = sorted(have ^ set(want)) + sorted(k for k in have & set(want) if (skills / k).read_bytes() != want[k])
    out = [f"{k}: kumu の同梱元と違う（check.py --sync で写す）" for k in bad]
    if json.loads((vendor / "source.json").read_text())["version"] != desk.KUMU_VERSION:
        out.append("desk.KUMU_VERSION と vendor/kumu/source.json が違う")
    return out


MAX_TOKENS, MAX_DESC, MAX_BYTES, MAX_LINES = 5000, 1000, 50 * 1024, 2000
OPEN = ("desk-migrate",)  # ほかのスキルのファイルを名前で書いてよいスキル（前のバージョンのパスを今のパスへ書き換える表を持つ）
REPO = ("desk-kaizen",)  # スクリプトが、リポジトリの clone の中をリポジトリの形（skills/<スキル>/…）で読むスキル（入れたほかのスキルは読まない）
WORKSPACE_FILES = Path("desk-init", "templates")  # ワークスペースに写す雛形（ワークスペースのファイルなので、プラグインのパスを書いてよい）
COMMON = {"SKILL.md", "README.md"}  # どのスキルにもある名前（名前だけで書いても、ほかのスキルのファイルとは言えない）
GONE = {"visual.md", "visual_doc.md", "workflow.md", "rules.md"}  # 2026-10-31 の組み直しでなくなった名前（名前だけで残ると、どこも指さない。今の名前はスキルと場面で指す）
GONE_SKILLS = {"build-slides", "deck-practices", "deck-comments", "slides-template", "desk-recipes", "deck-research"}  # 2026-10-31 になくなったスキルの名前（「`deck-practices` → start」はどこも指さない）
A = r"A-Za-z0-9_-"  # 名前の区切り（Python の \w は和文の字にも当たるので、英数字だけを見る。migrate.py の B と同じ）


def labels(text):
    """SKILL.md の表の行頭の太字（| **Writing pages:** …）と、# の見出し。ほかのスキルが「`<スキル>` → <場面>」で指す名前。行の中のほかの太字は見出しでない。"""
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)  # frontmatter の # の行は見出しでない
    text = re.sub(r"(?ms)^[ \t]*(`{3,}|~{3,})(?:.*?^[ \t]*\1|.*\Z)", "", text)  # 閉じていない囲みは終わりまで  # コードの囲み（``` と ~~~、字下げしたものも）の中の # の行は見出しでない
    return {m.group(1).strip().rstrip(":").lower() for m in re.finditer(r"(?m)^\|\s*\*\*([^*\n]+?)\*\*", text)} | {re.sub(r"^#+\s*", "", x).lower() for x in text.splitlines() if x.startswith("#")}


def unknown_topics(heads, text):
    """text の「`<スキル>` → <場面>」のうち、場面がそのスキルの見出し（heads: スキル → labels）のどれでも始まらないもの。
    ponytail: 見るのは、見出しの語で始まり、語の切れ目で切れるかだけ。後ろに続く文（「running, step 4h」）は読まないので、見出しの後ろに語を足したもの
    （「the flow of …」）は通る。指し方を「`<スキル>` → <見出し>」のあとを § か句読点で区切る形に決めたら、そこで切れることまで見る"""
    out = []
    for m in re.finditer(r"`([\w-]+)`\s*→\s*([^\n|`]+)", text):  # 次の `…` の前まで（1 行に指す先が 2 つあっても、1 つずつ見る）
        if m.group(1) in GONE_SKILLS:
            out.append(f"`{m.group(1)}`（なくなったスキル） → {m.group(2)[:30]}")
            continue
        if m.group(1) not in heads:
            continue
        rest = m.group(2).lower()
        if not any(x and re.match(re.escape(x) + r"(?=$|[\s§(（,;.)、。:）」*])", rest) for x in heads[m.group(1)]):  # 見出しとちょうど同じ語で、そこで切れる（sli・the のような頭だけは通さない）
            out.append(f"`{m.group(1)}` → {m.group(2)[:40]}")
    return out


def foreign(skills, name, text):
    """text の中の、ほかのスキルの中のファイルへのパス（<スキル>/SKILL.md と、スキルの名前だけは除く）。"""
    others = sorted((s for s in skills if s != name), key=len, reverse=True)
    if not others:
        return []
    pat = re.compile(rf"(?<![{A}])(?<!(?<![{A}])rules/)(?<!(?<![{A}])recipes/)(" + "|".join(map(re.escape, others)) + rf")/(?!SKILL\.md(?![/{A}]|\.[{A}]))[./{A}]*")  # パスのどこにあっても（../・skills/・<plugin>/・$VAR/ のあと）。ワークスペースの rules/・recipes/ の下は除く
    return [m.group(0) for m in pat.finditer(text)]


def bare(files, name, text, qualified=False):
    """text の中の、自分のスキルにない、ほかのスキルのファイルの名前だけ（content.md §6、content*.md など。どのスキルのものか読み手に分からない）。
    files: スキル → 直下の md の名前。glob は、自分のスキルのどれにも当たらず、ほかのスキルのどれかに当たるとき。"""
    theirs = (set().union(*(v for k, v in files.items() if k != name)) | GONE) - files[name] - COMMON
    out = []
    for m in re.finditer(rf"(?<![./{A}])([*.{A}]+\.md)(?![/{A}])", text):
        x = m.group(1)
        if qualified and (named := re.findall(r"`([\w-]+)`", text[text.rfind("\n", 0, m.start()) + 1:m.start()])) and x in files.get(named[-1], ()):
            continue  # 雛形は「スキル `desk-feedback` の `routing.md`」と、スキルを名指ししてからファイルを書いてよい
        if x in theirs or "*" in x and not fnmatch.filter(files[name], x) and fnmatch.filter(theirs, x):
            out.append(x)
    return out


def copies(skills=SKILLS):
    """[(写し, 持ち主のファイル)]。写しは、ほかのスキルの scripts/ にある同じ名前のファイル。"""
    out = []
    for f, src in FILES.items():  # 表に書いた写しは、なくなっても出す（--sync が作る）
        if (skills / src).is_dir():  # フォルダは、持ち主のファイルをみな
            out += [(skills / f / x.relative_to(skills / src), x) for x in sorted((skills / src).rglob("*")) if x.is_file()]
        elif (skills / src).is_file():
            out.append((skills / f, skills / src))
    for name, owner in SHARED.items():
        src = skills / owner / "scripts" / name
        for f in sorted(skills.glob(f"*/scripts/{name}")):
            if f.is_file() and f != src:
                out.append((f, src))
    return out


def vendored(vendor=VENDOR):
    """yomiyasu の写しにするファイル {scripts/yomiyasu/ からのパス: 上流のファイル}。"""
    return {f.relative_to(vendor).as_posix(): f for g in VENDOR_FILES for f in sorted(vendor.glob(g)) if f.is_file()}


def copy_problems(skills=SKILLS, vendor=VENDOR):
    """写しが持ち主・上流と同じ中身か。違えば、持ち主を直して --sync する。"""
    out = [f"{f.relative_to(skills.parent)}: {src.relative_to(skills.parent)} の写しと中身が違う（直すのは持ち主だけ。check.py --sync で写す）"
           for f, src in copies(skills) if not src.is_file() or not f.is_file() or f.read_bytes() != src.read_bytes()]
    for f, src in FILES.items():  # 持ち主にないファイルが写しのフォルダに残っている
        if (skills / src).is_dir() and (skills / f).is_dir():  # 持ち主にないものは消す
            out += [f"{x.relative_to(skills.parent)}: 持ち主の {src} にない（check.py --sync で消す）" for x in sorted((skills / f).rglob("*"))
                    if x.is_file() and not (skills / src / x.relative_to(skills / f)).is_file()]
    want = vendored(vendor)
    for d in sorted(skills.glob("*/scripts/yomiyasu")):
        have = {f.relative_to(d).as_posix() for f in d.rglob("*") if f.is_file() and "__pycache__" not in f.parts}
        bad = sorted(have ^ set(want)) + sorted(k for k in have & set(want) if (d / k).read_bytes() != want[k].read_bytes())
        if bad:
            out.append(f"{d.relative_to(skills.parent)}: vendor/yomiyasu の写しと違う（{'・'.join(bad[:5])}。check.py --sync で写す）")
    return out


def sync(skills=SKILLS, vendor=VENDOR):
    """持ち主のスクリプトを写しへ、上流の yomiyasu を scripts/yomiyasu/ へ写す。写したファイルを返す。"""
    done = []
    for f, src in copies(skills):
        if not src.is_file():  # 持ち主にない（名前を替えた・消した）。写せないので、check.py が出す
            continue
        if not f.is_file() or f.read_bytes() != src.read_bytes():
            f.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, f)
            done.append(f)
    for f, src in FILES.items():
        if (skills / src).is_dir() and (skills / f).is_dir():
            for x in [x for x in (skills / f).rglob("*") if x.is_file() and not (skills / src / x.relative_to(skills / f)).is_file()]:
                x.unlink()
                done.append(x)
    want = vendored(vendor)
    for d in sorted(skills.glob("*/scripts/yomiyasu")):
        for f in [f for f in d.rglob("*") if f.is_file() and f.relative_to(d).as_posix() not in want]:
            f.unlink()
            done.append(f)
        for k, src in want.items():
            if not (d / k).is_file() or (d / k).read_bytes() != src.read_bytes():
                (d / k).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, d / k)
                done.append(d / k)
    if skills == SKILLS:
        want = kumu_files()
        for name in KUMU_SKILLS:
            for f in (skills / name).rglob("*"):
                if f.is_file() and f.relative_to(skills).as_posix() not in want:
                    f.unlink()
                    done.append(f)
        for key, data in want.items():
            f = skills / key
            if not f.is_file() or f.read_bytes() != data:
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(data)
                done.append(f)
    return done


GONE_1102 = re.compile(rf"(?<![{A}])(?<!rules/)(?:slides-build|docs-build|vids-build)(?![{A}])|(?<![{A}])(?:(?<=desk-tools:)|(?<=/skill:)|(?<!:))(?<!rules/)(?:google-slides|google-docs|google-vids)(?![{A}])|(?<![{A}])(?<!rules/)(?:vids-voice|desk-doctor)(?![{A}])"  # 決まりの ID（vids-voice-004・vids-voice-ja-002）は後ろの - で外れる
                       rf"|(?<![.{A}])(?:(?:<plugin>|<プラグインのフォルダ>|\$[A-Za-z_]+)/|(?:\.\./)+)lib(?![{A}])|(?<![./{A}])lib/(?:desk|gapi|brand|textlint|sheet|ledger|refs|yomiyasu)(?![{A}])")
# 2026-11-02 になくした名前（slides-build・docs-build・vids-build・スキルの vids-voice）と lib/、2026-11-05 になくした desk-doctor（desk-init に入れた）、2026-11-04 になくした名前（google-slides・google-docs・google-vids。ほかのプラグインの接頭辞のあと〔fe-google-tools:google-slides〕は、そのスキルのことなので通す。desk-tools: と pi の /skill: のあとは止める）。決まりの ID（vids-voice-004）と、前のワークスペースの rules/<名前>/ は除く


def gone(text):
    """text の中の、2026-11-02・2026-11-04・2026-11-05 になくしたスキルの名前と lib/ のパス。前の名前を書くのは、前のパスを今のパスへ書き換える desk-migrate だけ（OPEN）。"""
    return GONE_1102.findall(text) + re.findall(r"(?<![A-Za-z0-9_/-])(?:build-slides|build_slides\.py|check_slides\.py)(?![A-Za-z0-9_-])", text)


FOLDER = r"<(?:this skill's folder|(?P<skill>[a-z][a-z-]*) folder)>/scripts"  # md がスクリプトのフォルダを書く形（<this skill's folder>/scripts、<build-slides folder>/scripts）


def commands(root, skills, name, texts):
    """スキル name の md（texts）が動かす、ないスクリプト。「<X folder>/scripts/<ファイル>」と、「V=<X folder>/scripts」と決めた $V の「$V/<ファイル>」。
    変数は、そのスキルの md のどれかで決めたもの（SKILL.md で決めて fix.md で使う）を見る。"""
    var = {}
    for t in texts:
        for m in re.finditer(rf"(?m)^\s*([A-Z])={FOLDER}\s", t):
            var[m.group(1)] = m.group("skill") or name
    out = []
    for t in texts:
        refs = [(m.group("skill") or name, m.group("f")) for m in re.finditer(rf"{FOLDER}/(?P<f>[\w./-]+\.(?:py|sh|js))", t)]
        refs += [(var[m.group(1)], m.group(2)) for m in re.finditer(r"\$\{?([A-Z])\}?/([\w./-]+\.(?:py|sh|js))", t) if m.group(1) in var]
        out += [f"{s}/scripts/{f}" for s, f in refs if s in skills and not (root / s / "scripts" / f).is_file()]
    return out


def tests_of(text):
    """selftest で始まる名前の関数の行（仮のプラグインやワークスペースを組むので、ほかのスキルの名前のパスを書いてよい）。読めなければ空。"""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return set()
    return {i for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("selftest") for i in range(n.lineno, (n.end_lineno or n.lineno) + 1)}


def reach(skills, name, text):
    """スクリプトの中の、ほかのスキルの中か lib/ を組み立てるパス（"<スキル>" / …、…/ "<スキル>"、../<スキル>/、"lib"）。ほかのスキルは名前で呼ぶ（md から）。
    コメントと selftest の関数の中は見ない。"""
    skip = tests_of(text)
    others = "|".join(map(re.escape, sorted((s for s in skills if s != name), key=len, reverse=True)))
    pats = [rf"/\s*[\"'](?:{others})[\"']", rf"[\"'](?:{others})[\"']\s*/", rf"[\"'][^\"'\n]*\.\./(?:{others})/", r"/\s*[\"']lib[\"']", r"[\"'][^\"'\n]*\.\./lib[\"'/]"] if others else [r"/\s*[\"']lib[\"']"]
    return [m.group(0) for p in pats for i, line in enumerate(text.splitlines(), 1) if i not in skip and not line.lstrip().startswith("#") for m in re.finditer(p, line.split("  #")[0])]


def tokens(text):
    """ponytail: 見積もり。ASCII は 4 字で 1、ほかは 1 字で 1 トークンと数える。4,500 を超えたら、API の数え方で確かめ直す"""
    a = sum(c.isascii() for c in text)
    return round(a / 4 + len(text) - a)


def problems(skills=SKILLS):
    out, names = [], {p.parent.name for p in skills.glob("*/SKILL.md")}
    heads = {n: labels((skills / n / "SKILL.md").read_text(encoding="utf-8", errors="ignore")) for n in names}
    files = {n: {f.name for f in (skills / n).glob("*.md")} for n in names}  # 直下の md だけ。下のフォルダの md は、ワークスペースの雛形（recipes/README.md など）と README.md で、ほかのスキルもワークスペースのファイルとして名指しする
    for s in sorted(skills.glob("*/SKILL.md")):
        name = s.parent.name
        if name in KUMU_SKILLS:
            continue  # 上流の形は変えない。中身は kumu_problems で確かめる
        for f in sorted(s.parent.rglob("*.md")):  # frontmatter がなくても見る
            try:
                text = f.read_text(encoding="utf-8")
                size, lines = f.stat().st_size, text.count("\n") + (bool(text) and not text.endswith("\n"))  # pi と同じく \n で数える
            except UnicodeDecodeError:
                out.append(f"{name}/{f.relative_to(s.parent)}: UTF-8 で読めない")
                continue
            if size >= MAX_BYTES or lines >= MAX_LINES:
                out.append(f"{name}/{f.relative_to(s.parent)}: {size:,} バイト・{lines:,} 行（{MAX_BYTES:,} バイト・{MAX_LINES:,} 行未満。read が切れる。場面ごとのファイルに分ける）")
            if name not in OPEN:
                for ref in [] if f.relative_to(skills).is_relative_to(WORKSPACE_FILES) else sorted(set(foreign(names, name, text))):  # 雛形はプラグインのパスを書いてよい（ほかの点検はかける）
                    out.append(f"{name}/{f.relative_to(s.parent)}: ほかのスキルのファイル {ref} を指している（スキルの名前で呼び、そのスキルの SKILL.md の表にある場面の名前と節で指す）")
                for ref in sorted(set(bare(files, name, text, f.relative_to(skills).is_relative_to(WORKSPACE_FILES)))):
                    out.append(f"{name}/{f.relative_to(s.parent)}: ほかのスキルのファイルを名前だけ（{ref}）で指している（どのスキルのものか分からない。スキルの名前と場面で指す）")
                for ref in unknown_topics(heads, text):
                    out.append(f"{name}/{f.relative_to(s.parent)}: {ref} の場面が、そのスキルの SKILL.md の表の見出しにない（表の行頭に **<場面>:** を置くか、指す語を見出しにそろえる）")
        t = s.read_text(encoding="utf-8")
        m = re.match(r"---\n(.*?)\n---\n", t, re.S)
        if not m:
            out.append(f"{name}: SKILL.md の先頭に frontmatter がない")
            continue
        # pi は YAML として読めない frontmatter のスキルを黙って読み飛ばす。YAML の検査器ではなく、1 行に 1 つの「キー: 値」の形と、
        # 値の起こりやすい間違い（引用符なしの「: 」「 #」、先頭の記号、description が文字列でない）を止める。囲んだ形は中に " も \ もないものだけ通し、字数を YAML の読む値と合わせる
        keys = [re.fullmatch(r"([A-Za-z][\w-]*):[ \t]+(\S.*?)[ \t]*", x) for x in m.group(1).split("\n")]
        if not all(keys) or len({k[1] for k in keys}) < len(keys) or re.search("[\x00-\x08\x0b-\x1f\x7f-\x9f\u2028\u2029\ufeff\ufffe\uffff]", m.group(1)):
            out.append(f"{name}: frontmatter は 1 行に 1 つの「キー: 値」にし、キーを重ねない（字下げの続き、> や |、空行、コメント、制御文字は使わない）")
        head = {}
        for k in filter(None, keys):  # 1 つのキーでも読めなければ、frontmatter ごと読めない
            v = k[2]
            if re.fullmatch(r'"[^"\\]*"', v):
                v = v[1:-1]
            elif not re.match(r"[A-Za-z]|[^\x00-\x7f]", v) or re.search(r":([ \t]|$)|[ \t]#", v):
                out.append(f"{name}: frontmatter の {k[1]} が YAML でそのまま読めない（引用符なしの「: 」「 #」か先頭の記号。1 行の \"...\" で囲む。中に \" と \\ を入れない）")
            elif k[1] == "description" and re.fullmatch(r"(?i)null|true|false|yes|no|on|off|y|n", v):
                out.append(f"{name}: frontmatter の description が YAML で文字列に読めない（1 行の \"...\" で囲む）")
            head[k[1]] = v
        if "description" not in head:
            out.append(f"{name}: frontmatter に description がない")
        if head.get("name") != name:
            out.append(f"{name}: name が「{head.get('name', '')}」（フォルダの名前にする）")
        if len(head.get("description", "")) > MAX_DESC:
            out.append(f"{name}: description が {len(head['description'])} 字（{MAX_DESC} 字まで）")
        if (n := tokens(t[m.end():])) > MAX_TOKENS:
            out.append(f"{name}: SKILL.md の本文が約 {n:,} トークン（{MAX_TOKENS:,} まで。場面でしか要らない節は、表から 1 段で指すファイルに出す）")
        for f in sorted(s.parent.glob("*.md")):
            own = rf"(?:(?<![\w./-])|(?<![\w.-]){re.escape(name)}/)"  # 名前だけか <このスキル>/名前。prompt_run.md や ../ほかのスキル/run.md では指したことにしない
            if f.name != "SKILL.md" and not re.search(own + re.escape(f.name), t):
                out.append(f"{name}/{f.name}: SKILL.md から指されていない（SKILL.md の表に足す）")
    for n in sorted(names - set(KUMU_SKILLS)):  # md が動かすスクリプトが、そのフォルダにある（写しを持たないスキルが、持ち主のスクリプトを自分のフォルダで動かさない）
        texts = [f.read_text(encoding="utf-8", errors="ignore") for f in sorted((skills / n).rglob("*.md")) if "yomiyasu" not in f.parts]
        out += [f"{n}: md が動かす {x} がない（そのスクリプトのあるスキルのフォルダで書く。写しなら持ち主から写す）" for x in sorted(set(commands(skills, names, n, texts)))]
    for f in sorted(x for x in [*skills.glob("*/**/*.md"), *skills.glob("*/scripts/*.js"), *skills.glob("*/scripts/*.sh")] if "yomiyasu" not in x.parts):
        name = f.relative_to(skills).parts[0]
        if name not in OPEN + KUMU_SKILLS and name in names:
            for ref in sorted(set(gone(f.read_text(encoding="utf-8", errors="ignore")))):
                out.append(f"{f.relative_to(skills)}: なくした名前かパス {ref}（道具のスキルは 2026-11-04 に build-slides・build-docs・build-vids にし、2026-11-02 に lib/ をやめた。今の名前と、持ち主のスキルの scripts/ で書く）")
    for f in sorted([*skills.glob("*/scripts/*.py"), *skills.glob("*/scripts/*.sh")]):
        name = f.parent.parent.name
        if name not in OPEN + REPO + KUMU_SKILLS and name in names:
            for ref in sorted(set(reach(names, name, f.read_text(encoding="utf-8", errors="ignore")))):
                out.append(f"{name}/scripts/{f.name}: ほかのスキルの中か lib/ を組み立てるパス {ref}（スクリプトは自分のスキルの中だけを読む。共有の部品は写しを持つ。SHARED）")
    return out + copy_problems(skills) + (kumu_problems(skills) if skills == SKILLS else [])


def selftest():
    import os, subprocess

    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp)
        for key, data in kumu_files().items():
            p = target / key
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        assert kumu_problems(target) == []
        p = target / "kumu-slides" / "SKILL.md"
        version = json.loads((KUMU / "source.json").read_text())["version"]
        notice = p.read_text().split("## Bundled CLI version", 1)[1].split("\n# ", 1)[0]
        assert "preserve it" in notice and f"releases/download/v{version}/install.sh" in notice
        assert f'KUMU_DOWNLOAD_URL= KUMU_VERSION={version} KUMU_INSTALL_DIR="$HOME/.kumu/versions/{version}"' in notice
        assert "uvx" not in notice and "npx" not in notice and "SHA256SUMS" in notice
        installer = target / "record installer.sh"
        installer.write_text('printf "%s\\n" "$KUMU_DOWNLOAD_URL" "$KUMU_VERSION" "$KUMU_INSTALL_DIR"\n')
        env = dict(os.environ, HOME=str(target), kumu_installer=str(installer),
                   KUMU_DOWNLOAD_URL="https://example.invalid/v0.6.0", KUMU_VERSION="0.6.0", KUMU_INSTALL_DIR="elsewhere")
        command = next(line.strip() for line in notice.splitlines() if 'sh "$kumu_installer"' in line)
        for override in ("", "https://example.invalid/v0.6.0"):
            env["KUMU_DOWNLOAD_URL"] = override
            result = subprocess.run(["sh", "-c", command], env=env, capture_output=True, text=True, check=True)
            assert result.stdout.splitlines() == ["", version, str(target / ".kumu" / "versions" / version)]
            assert env["KUMU_DOWNLOAD_URL"] == override
        p.write_bytes(p.read_bytes() + b"changed")
        assert len(kumu_problems(target)) == 1
        p.unlink()
        assert len(kumu_problems(target)) == 1
        (target / "kumu-slides/extra.txt").write_text("x")
        assert len(kumu_problems(target)) == 2
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "a").mkdir()
        (root / "a" / "SKILL.md").write_text("---\nname: a\ndescription: x\n---\n\n| 場面 | [run.md](run.md) |\n")
        (root / "a" / "run.md").write_text("x")
        assert problems(root) == []
        (root / "a" / "deep.md").write_text("run.md からだけ指す")
        (root / "b").mkdir()
        (root / "b" / "SKILL.md").write_text(f"---\nname: c\ndescription: {'x' * (MAX_DESC + 1)}\n---\n" + "word " * 4100)
        got = problems(root)
        assert len(got) == 4 and got[0].startswith("a/deep.md") and "name が「c」" in got[1] and "description" in got[2] and "トークン" in got[3], got
        (root / "c").mkdir()
        (root / "c" / "SKILL.md").write_text("# 頭がない\n")
        assert problems(root)[-1] == "c: SKILL.md の先頭に frontmatter がない"
        (root / "c" / "big.md").write_text("x" * MAX_BYTES)
        assert any(x.startswith("c/big.md: ") for x in problems(root))  # frontmatter がなくても大きさは見る
        (root / "c" / "big.md").write_bytes(b"\xff\xfe")
        assert "c/big.md: UTF-8 で読めない" in problems(root)
        (root / "c" / "big.md").unlink()
        (root / "d").mkdir()
        (root / "d" / "SKILL.md").write_text(f"---\nname: d\ndescription: \"{'x' * (MAX_DESC + 1)}\"\n---\n\n[prompt_run.md](prompt_run.md)、`../e/run.md`\n")
        (root / "d" / "run.md").write_text("x")
        (root / "d" / "prompt_run.md").write_text("x")
        got = [x for x in problems(root) if x.startswith("d")]
        assert len(got) == 2 and "description" in got[0] and got[1].startswith("d/run.md"), got  # 囲んだ description は引用符を除いて数え、名前の一部・ほかのスキルの同じ名前は指したことにしない
        (root / "d" / "SKILL.md").write_text(f"---\nname: d\ndescription: {'x' * 600}\n  {'y' * 600}\n---\n\n`d/run.md` と [prompt_run.md](prompt_run.md)\n")
        got = [x for x in problems(root) if x.startswith("d")]
        assert len(got) == 1 and "1 行に 1 つ" in got[0], got  # 字下げの続きは止め、<このスキル>/名前 は指したことにする
        for desc, bad in [("Use it: now", "そのまま読めない"), ("a #b", "そのまま読めない"), ("ends:", "そのまま読めない"), ("a:\tb", "そのまま読めない"), ("`x` → y", "そのまま読めない"), ("@x", "そのまま読めない"), ("[x] y", "そのまま読めない"),
                          ("&x y", "そのまま読めない"), ("true", "文字列に読めない"), ("3", "そのまま読めない"), ("'a: b'", "そのまま読めない"), ('"a" b', "そのまま読めない"), ('"C:\\q"', "そのまま読めない"),
                          ("", "1 行に 1 つ"), ("Use it\n  when asked: foo", "1 行に 1 つ"), ("Use it\n\n  when asked: foo", "1 行に 1 つ"), ("Use it\n\twhen", "1 行に 1 つ"), (">\n  Use it", "1 行に 1 つ"),
                          ("a\n# x", "1 行に 1 つ"), ("a\ndescription: b", "1 行に 1 つ"), ('"a\n  b"', "1 行に 1 つ"),
                          (f"\"Use it: {'x' * (MAX_DESC - 11)} #x\"", None), ("e-mail a:b, 「x」", None), ("「字幕」で使う", None), ("Truest", None),
                          ("x\ncompatibility: Requires: uv", "compatibility が"), ("x\nlicense: \"MIT", "license が"), ("Use it\rnow", "1 行に 1 つ"), ("\t x", None), ("Use it\u2028when: x", "1 行に 1 つ"), ("a\x0cb", "1 行に 1 つ"), ("x\n---x: y", "1 行に 1 つ"),
                          ("x\ndisable-model-invocation: true", None), ("y", "文字列に読めない")]:
            (root / "d" / "SKILL.md").write_text(f"---\nname: d\ndescription: {desc}\n---\n\n[prompt_run.md](prompt_run.md)、`d/run.md`\n")
            got = [x for x in problems(root) if x.startswith("d:")]
            assert (got == [] if bad is None else len(got) >= 1 and bad in got[0]), (desc, got)  # 1 行の「キー: 値」で、値に起こりやすい間違いがないものだけ通し、引用符は字数に入れない
        (root / "d" / "SKILL.md").write_text("---\nname: d\n---\n\n[prompt_run.md](prompt_run.md)、`d/run.md`\n")
        assert [x for x in problems(root) if x.startswith("d:")] == ["d: frontmatter に description がない"], problems(root)
        (root / "d" / "run.md").write_text("x" * MAX_BYTES)
        assert any(x.startswith(f"d/run.md: {MAX_BYTES:,} バイト・1 行") for x in problems(root))  # 50 KB ちょうどから止める
        (root / "d" / "run.md").write_text("x\n" * (MAX_LINES - 1) + "x")  # 最後の行に改行がなくても 2,000 行と数える
        assert any(x.startswith(f"d/run.md: {MAX_LINES * 2 - 1:,} バイト・{MAX_LINES:,} 行") for x in problems(root))  # 2,000 行でも止める（pi の read はどちらかで切れる）
        (root / "d" / "ref").mkdir()
        (root / "d" / "ref" / "deep.md").write_text("x" * MAX_BYTES)
        assert any(x.startswith("d/ref/deep.md: ") for x in problems(root))  # スキルのフォルダの下の深い md も見る
        (root / "e").mkdir()
        (root / "e" / "SKILL.md").write_text("---\nname: e\ndescription: x\n---\n\nsee d/SKILL.md. `d` と `../d/SKILL.md`、d/SKILL.md、<d folder>/x、rules/d/x.md、./rules/d/x.md、$WS/rules/d/x.md、Customers/x/recipes/d/y.md\n")
        assert not (_e := [x for x in problems(root) if x.startswith("e")]), _e  # スキルの名前、その SKILL.md、ワークスペースの前のバージョンの rules/ は指してよい
        (root / "e" / "SKILL.md").write_text("---\nname: e\ndescription: x\n---\n\n`../d/run.md` と skills/d/ref/deep.md、d/scripts/x.py、<plugin>/skills/d/a.md、~/p/skills/d/b.md、./d/c.md、<plugin>/d/e.md、$P/d/f.md、../d/、recipes/d/RECIPE.md\n")
        got = [x for x in problems(root) if x.startswith("e")]
        assert len(got) == 9 and all("ほかのスキルのファイル" in x for x in got) and any(" d/run.md " in x for x in got), got
        (root / "f").mkdir()
        (root / "f" / "SKILL.md").write_text("---\nname: f\ndescription: x\n---\n\n# Making f\n\n| **The flow:** x | y |\n| **Writing pages:** x | do **not** edit |\n\n```sh\n# Output\n```\n\n  ~~~\n  # Hidden\n  ~~~\n")
        (root / "g").mkdir()
        (root / "g" / "SKILL.md").write_text("---\nname: g\ndescription: x\n---\n\n`f` → writing pages §2、`f` → the flow、`f` → writing (short)、`f` → pages、`f` → output、`f` → writ、`f` → not edit、`f` → hidden\n")
        got = [x for x in problems(root) if x.startswith("g")]
        assert sorted(x.split(" の場面")[0].split(": ", 1)[1] for x in got) == sorted(["`f` → writing (short)、", "`f` → pages、", "`f` → output、", "`f` → writ、", "`f` → not edit、", "`f` → hidden"]), got  # 見出しとちょうど同じ語で切れるものだけ通す（頭だけ・コードの囲みの中の見出しは通さない）
        (root / "desk-init" / "templates" / "recipes").mkdir(parents=True)
        (root / "desk-init" / "SKILL.md").write_text("---\nname: desk-init\ndescription: x\n---\n")
        (root / "desk-init" / "templates" / "recipes" / "README.md").write_text("スキル `d` の `run.md`、<plugin>/skills/d/run.md、`f` → nothing、prompt_*.md\n")
        got = [x for x in problems(root) if x.startswith("desk-init")]
        assert len(got) == 2 and any("`f` → nothing" in x for x in got) and any("（prompt_*.md）" in x for x in got), got  # 雛形はパスとスキルを名指しした名前を書いてよいが、場面と名前だけの点検はかける  # 見出しで始まるか、見出しの先頭なら通す（f → pages は表にない）
        (root / "h").mkdir()
        (root / "h" / "SKILL.md").write_text("---\nname: h\ndescription: x\n---\n\nmy-rules/d/a.md、スキルd/run.md、run.md §2、`f` →writing pages、`f`→ bold、d/SKILL.md/x\n| `**bold**` | x |\n")
        got = sorted(x for x in problems(root) if x.startswith("h"))
        assert len(got) == 5 and any(" d/a.md " in x for x in got) and any("d/run.md" in x for x in got) and any("（run.md）" in x for x in got) and any("`f` → bold" in x for x in got) and any("d/SKILL.md/x" in x for x in got), got  # 和文に続けたパス、名前だけ、空白のない矢印、コードの中の太字は見出しでない
        (root / "i").mkdir()
        (root / "i" / "SKILL.md").write_text("---\nname: i\ndescription: x\n---\n\nvisual.md §6、`f` → leftover、`deck-practices` → steps 1–5\n")
        (root / "f" / "SKILL.md").write_text((root / "f" / "SKILL.md").read_text() + "\n```\n# Leftover\n")
        got = [x for x in problems(root) if x.startswith("i")]
        assert len(got) == 3 and any("（visual.md）" in x for x in got) and any("`f` → leftover" in x for x in got) and any("なくなったスキル" in x for x in got), got  # なくなった名前と、閉じていない囲みの中の見出し
        (root / "j" / "scripts").mkdir(parents=True)
        (root / "j" / "SKILL.md").write_text("---\nname: j\ndescription: x\n---\n")
        (root / "j" / "scripts" / "x.py").write_text('import sys\nsys.path.insert(0, str(HERE.parents[2] / "lib"))\nP = HERE.parents[1] / "f" / "scripts"\nQ = "../../f/a.md"\n# HERE / "f" はコメント\nR = HERE / "j" / "x"  # "f" / はコメント\n\n\ndef selftest_x():\n    (root / "f" / "SKILL.md").write_text("x")\n')
        got = [x for x in problems(root) if x.startswith("j")]
        (root / "j" / "scripts" / "run.sh").write_text('ROOT=$(python3 "$(dirname "$0")/../../../lib/desk.py")\n')
        got = [x for x in problems(root) if x.startswith("j")]
        assert len(got) == 6 and any("run.sh" in x and "../lib/" in x for x in got) and any("run.sh: なくした名前" in x for x in got), got  # シェルのスクリプトも見る（パスの組み立てと、なくした名前の両方）
        (root / "j" / "scripts" / "run.sh").unlink()
        got = [x for x in problems(root) if x.startswith("j")]
        assert len(got) == 4 and any('/ "lib"' in x for x in got) and any('/ "f"' in x for x in got) and any("../f/" in x for x in got), got  # 自分のスキルの名前とコメントは通す
        (root / "j" / "x.md").write_text("`slides-build` → pages、vids-voice、`google-docs` → api、fe-google-tools:google-slides、/desk-tools:google-vids、desk-doctor、<plugin>/lib/ledger.py、../../lib/desk.py\n- [vids-voice-004] と vids-voice-ja-002、rules/slides-build/a.md\n")
        (root / "j" / "SKILL.md").write_text("---\nname: j\ndescription: x\n---\n[x.md](x.md)\n")
        got = [x for x in problems(root) if x.startswith("j/x.md")]
        assert sorted(x.split("パス ")[1].split("（")[0] for x in got) == ["../../lib", "<plugin>/lib", "desk-doctor", "google-docs", "google-vids", "slides-build", "vids-voice"], got  # 決まりの ID と前の rules/ は通す
        (root / "j" / "x.md").unlink()
        (root / "j" / "SKILL.md").write_text("---\nname: j\ndescription: x\n---\n")
        (root / "m" / "scripts").mkdir(parents=True)
        (root / "m" / "scripts" / "own.py").write_text("")
        (root / "m" / "SKILL.md").write_text("---\nname: m\ndescription: x\n---\n[run.md](run.md)\n```sh\nC=<m folder>/scripts\nK=<j folder>/scripts\n$C/own.py\n```\n")
        (root / "m" / "run.md").write_text("python3 $C/ledger.py review・$K/x.py・$K/nothing.py・<this skill's folder>/scripts/gone.py・<j folder>/scripts/x.py\n")
        got = [x for x in problems(root) if x.startswith("m:")]
        assert sorted(x.split("動かす ")[1].split(" ")[0] for x in got) == ["j/scripts/nothing.py", "m/scripts/gone.py", "m/scripts/ledger.py"], got  # 変数で書いたものも、ほかの md で使ったものも（あるものは通す）
        (root / "k").mkdir()
        (root / "k" / "SKILL.md").write_text("---\nname: k\ndescription: x\n---\n")
        (root / "desk-init" / "scripts").mkdir()
        (root / "desk-init" / "scripts" / "desk.py").write_text("a")
        (root / "k" / "scripts").mkdir()
        (root / "k" / "scripts" / "desk.py").write_text("b")
        assert any("k/scripts/desk.py: " in x for x in copy_problems(root)), copy_problems(root)
        assert any("desk-migrate/templates/recipes/README.md" in x for x in copy_problems(root))  # 表に書いた写しは、なくても出す
        assert root / "k" / "scripts" / "desk.py" in sync(root) and (root / "k" / "scripts" / "desk.py").read_text() == "a" and not copy_problems(root)  # --sync が写し、ない写しも作る
        assert (root / "desk-migrate" / "templates" / "recipes" / "README.md").is_file()
        y = root / "k" / "scripts" / "yomiyasu"
        (y / "old").mkdir(parents=True)
        (y / "old" / "x.py").write_text("x")
        assert copy_problems(root) and sync(root) and not copy_problems(root) and not (y / "old" / "x.py").exists() and (y / "scripts" / "yomiyasu_lint.py").is_file()  # 要らないものを消し、要るものだけ写す
    assert tokens("abcd") == 1 and tokens("和文") == 2
    bad = problems()
    assert not bad, "\n".join(bad)  # プラグインのスキル
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    if a == ["--sync"]:
        print("\n".join(str(f.relative_to(SKILLS.parent)) for f in sync()) or "写し: 変わりなし")
        a = []
    bad = problems(Path(a[0]) if a else SKILLS)
    print("\n".join(bad) or "スキルの形: 問題なし")
    sys.exit(1 if bad else 0)
