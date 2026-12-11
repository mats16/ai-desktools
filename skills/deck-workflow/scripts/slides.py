#!/usr/bin/env python3
"""既存の Google Slides を読む、書き出す、複製する。
usage: slides.py pages <URL>
       slides.py text <URL> <出力.md>
       slides.py draft <deck.json> <出力.md>   手元の JSON の文字（レビューと意味の差分用。Google を呼ばない）
       slides.py export <URL> <出力.pptx>
       slides.py keep <URL> <Drive のフォルダ> <名前> <ページ番号 ...>
       slides.py jp <URL> [置き換え.json]
       slides.py --selftest
組版と点検は kumu に任せる。認証は同じスキルの gapi.py。
"""
import contextlib, io, json, os, re, sys
from gapi import DRIVE, PPTX, SLIDES, batch, file_id, folder_id, request, run, slide_ids, trash


def flatten(elements):
    """グループの中も読む。位置はこの操作では使わない。"""
    for e in elements:
        if "elementGroup" in e:
            yield from flatten(e["elementGroup"].get("children", []))
        else:
            yield e, None


def text_of(p):
    """保存した図形・表・ノートの文字を、ページ順で返す。"""
    def text(value):
        raw = "".join(e.get("textRun", {}).get("content", "") for e in (value or {}).get("textElements", []))
        return re.sub(r"(?<=[!-~])\v(?=[!-~])", " ", raw).replace("\v", "").strip()
    out = []
    for n, slide in enumerate(p.get("slides", []), 1):
        out.append(f"## p{n}")
        for e, _ in flatten(slide.get("pageElements", [])):
            if "table" in e:
                out.extend(" | ".join(text(c.get("text")) for c in row.get("tableCells", [])) for row in e["table"].get("tableRows", []))
            elif "shape" in e:
                out.append(text(e["shape"].get("text")))
            elif "image" in e:
                out.append("［画像］")
        notes = slide.get("slideProperties", {}).get("notesPage", {})
        note_id = notes.get("notesProperties", {}).get("speakerNotesObjectId")
        out += ["", "### Notes:"]
        out.extend(text(e.get("shape", {}).get("text")) for e, _ in flatten(notes.get("pageElements", [])) if e.get("objectId") == note_id)
        out.append("")
    return "\n".join(out)


def cmd_text(src, out):
    from pathlib import Path
    p = request("GET", f"{SLIDES}/{file_id(src)}")
    Path(out).write_text(text_of(p) + "\n", encoding="utf-8")
    print(out)


# 文字でない値はキーで外す（本文の SQL・AI などは残す）
NOT_TEXT = {"apiVersion", "kind", "type", "theme", "theme_name", "theme_file", "composer", "icon", "icons", "src", "image", "href", "url",
            "authorNotes", "suppress", "id", "from", "to", "extends", "factIds", "references_file",
            # kumu 0.5.1 の schema で値が選択肢のキー（kumu schema の enum・const）
            "align", "valign", "backgroundColor", "badgePlacement", "borderColor", "borders", "category", "color", "fit", "labelSide",
            "markColor", "numShape", "placement", "route", "rule", "shape", "side", "size", "status", "tone", "w"}


def draft_of(deck):
    """deck.json（入れ子のデッキも）のページの文字を、text_of と同じ形で返す。"""
    from pathlib import Path
    def strings(v, key=None):
        # 数値は位置を表すものも残す（工程表の from/to も意味のある変更なので、見落としを避ける）
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return [str(v)]
        if key in NOT_TEXT or key == "speakerNotes":
            return []
        if isinstance(v, str):
            return [v]
        if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
            return [" | ".join(v)]  # 表の 1 行
        if isinstance(v, list):
            return [t for x in v for t in strings(x)]
        if isinstance(v, dict):
            return [t for k, x in v.items() for t in strings(x, k)]
        return []
    def pages(path):
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        if d.get("kind") != "deck":
            return [d]
        return [q for x in d.get("pages", []) for q in (pages(Path(path).parent / x) if isinstance(x, str) else [x])]
    out = []
    for n, page in enumerate(pages(deck), 1):
        out += [f"## p{n}", *strings(page), "", "### Notes:", *strings(page.get("speakerNotes") or ""), ""]
    return "\n".join(out)


def cmd_draft(deck, out):
    from pathlib import Path
    Path(out).write_text(draft_of(deck) + "\n", encoding="utf-8")
    print(out)


def cmd_pages(src):
    p = request("GET", f"{SLIDES}/{file_id(src)}?fields=slides(objectId,pageElements(shape(text(textElements(textRun(content))))))")
    for n, s in enumerate(p["slides"], 1):
        t = "".join(r.get("textRun", {}).get("content", "") for e in s.get("pageElements", [])
                    for r in e.get("shape", {}).get("text", {}).get("textElements", []))
        t = re.sub(r"(?<=[!-~])\v(?=[!-~])", " ", t).replace("\v", "")  # 文節の切れ目の改行で、和文に空白を出さない（notes.ptext と同じ）
        print(f"p{n}\t{s['objectId']}\t{' '.join(t.split())[:60]}")


def cmd_export(src, out):
    fid = file_id(src)
    meta = request("GET", f"{DRIVE}/files/{fid}?fields=mimeType,name,modifiedTime,exportLinks&supportsAllDrives=true")
    # files.export は 10 MB で止まる。exportLinks からは 65 枚の社内テンプレート（14.6 MB）も書き出せた（2026-10-07）
    url = f"{DRIVE}/files/{fid}?alt=media&supportsAllDrives=true" if meta["mimeType"] == PPTX else meta["exportLinks"][PPTX]
    open(out, "wb").write(request("GET", url, binary=True))
    print(f"{out}\t{os.path.getsize(out)} bytes\t{meta['name']}\t更新 {meta['modifiedTime'][:10]}")


def cmd_keep(src, folder, name, *pages):
    sid = file_id(src)
    n = len(slide_ids(sid))
    if not pages or any(not x.isdigit() or not 1 <= int(x) <= n for x in pages):  # 複製を作る前に確かめる（作ってから失敗すると、空の複製が残る）
        sys.exit(f"ページ番号は 1〜{n} で 1 つ以上: {' '.join(pages) or '（なし）'}")
    pid = request("POST", f"{DRIVE}/files/{sid}/copy?supportsAllDrives=true&fields=id", {"name": name, "parents": [folder_id(folder)]})["id"]
    try:
        ids = slide_ids(pid)
        keep = [ids[int(x) - 1] for x in pages]
        reqs = [{"deleteObject": {"objectId": o}} for o in ids if o not in keep]
        reqs += [{"updateSlidesPosition": {"slideObjectIds": [o], "insertionIndex": k}} for k, o in enumerate(keep)]  # 並べ替えは 1 枚ずつ（まとめると元の順に限られる）
        batch(pid, reqs)
    except BaseException:
        trash(pid)
        raise
    print(f"https://docs.google.com/presentation/d/{pid}/edit\tpages: {' '.join(pages)}")


def cmd_jp(src, pairs=None):
    pid = file_id(src)
    p = request("GET", f"{SLIDES}/{pid}")
    reqs = [{"replaceAllText": {"containsText": {"text": a, "matchCase": True}, "replaceText": b}}
            for a, b in (json.load(open(pairs, encoding="utf-8")) if pairs else [])]
    font = {"style": {"fontFamily": "Noto Sans JP"}, "fields": "fontFamily", "textRange": {"type": "ALL"}}
    for s in p["slides"]:
        for e, _ in flatten(s.get("pageElements", [])):
            if e.get("shape", {}).get("text"):
                reqs.append({"updateTextStyle": {"objectId": e["objectId"], **font}})
            for r, row in enumerate(e.get("table", {}).get("tableRows", [])):
                for c, cell in enumerate(row.get("tableCells", [])):
                    if cell.get("text"):
                        reqs.append({"updateTextStyle": {"objectId": e["objectId"], "cellLocation": {"rowIndex": r, "columnIndex": c}, **font}})
    batch(pid, reqs)
    print(f"{len(reqs)} 件（置き換えと書体）")


def selftest():
    from unittest.mock import patch
    shape = {"objectId": "a", "shape": {"text": {"textElements": [{"textRun": {"content": "Unity\vCatalog"}}]}}}
    cell = {"textElements": [{"textRun": {"content": "表の値\n"}}]}
    saved = {"slides": [{"pageElements": [{"elementGroup": {"children": [shape]}}, {"table": {"tableRows": [{"tableCells": [{"text": cell}]}]}}],
                         "slideProperties": {"notesPage": {"notesProperties": {"speakerNotesObjectId": "note"}, "pageElements": [{"objectId": "note", "shape": {"text": cell}}]}}}]}
    assert text_of(saved).count("表の値") == 2 and "Unity Catalog" in text_of(saved)
    assert list(flatten([{"elementGroup": {"children": [shape]}}])) == [(shape, None)]
    with patch(__name__ + ".request", return_value={"slides": [shape | {"pageElements": [shape]}]}), contextlib.redirect_stdout(io.StringIO()) as out:
        cmd_pages("abc")
    assert "Unity Catalog" in out.getvalue()
    with patch(__name__ + ".slide_ids", return_value=["a", "b"]), patch(__name__ + ".request") as req:
        try:
            cmd_keep("abc", "def", "name", "3")
            assert False
        except SystemExit:
            pass
        req.assert_not_called()
    with patch(__name__ + ".slide_ids", side_effect=[["a", "b"], ["x", "y"]]), patch(__name__ + ".request", return_value={"id": "copy"}), patch(__name__ + ".batch", side_effect=RuntimeError), patch(__name__ + ".trash") as removed:
        try:
            cmd_keep("abc", "def", "name", "2")
            assert False
        except RuntimeError:
            pass
        removed.assert_called_once_with("copy")
    with patch(__name__ + ".request", return_value={"slides": [{"pageElements": [{"elementGroup": {"children": [shape]}}]}]}), patch(__name__ + ".batch") as write, contextlib.redirect_stdout(io.StringIO()):
        cmd_jp("abc")
        assert write.call_args.args[1][0]["updateTextStyle"]["objectId"] == "a"
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        Path(d, "p1.json").write_text(json.dumps({"kind": "page", "title": "見出し", "body": [{"type": "table", "rows": [["a", "b"]], "backgroundColor": "ACCENT"},
                                                  {"type": "card", "icon": "mdi:x", "text": "本文", "color": "ACCENT"}], "speakerNotes": "話すこと", "authorNotes": ["作り手だけ"]}))
        Path(d, "sub.json").write_text(json.dumps({"kind": "deck", "pages": ["p1.json"]}))
        Path(d, "deck.json").write_text(json.dumps({"kind": "deck", "theme_name": "navy", "pages": ["sub.json", {"kind": "page", "title": "二枚目"}]}))
        got = draft_of(Path(d, "deck.json"))
    assert got.startswith("## p1\n見出し\na | b\n本文\n\n### Notes:\n話すこと") and "## p2\n二枚目" in got, got
    assert not any(x in got for x in ("ACCENT", "mdi:x", "作り手だけ", "navy", "table")), got
    with tempfile.TemporaryDirectory() as d:
        p = Path(d, "deck.json")
        p.write_text(json.dumps({"kind": "deck", "references_file": "../references.json", "pages": [{"kind": "page", "title": "SQL", "body": [{"type": "card", "title": "AI", "text": "UC", "color": "ACCENT"}], "speakerNotes": "SQL", "factIds": ["F1"]}]}))
        got = draft_of(p)
        assert got == "## p1\nSQL\nAI\nUC\n\n### Notes:\nSQL\n", got
        page = {"kind": "page", "title": "集計", "body": [
            {"type": "bars", "items": [{"name": "4 月", "value": 48}]},
            {"type": "table", "rows": [["数", 12], ["比率", 0.6]]},
            {"type": "gantt", "rows": [{"bars": [{"from": 1, "to": 2}]}]}], "speakerNotes": "SQL で確認"}
        p.write_text(json.dumps(page))
        before = draft_of(p)
        assert all(x in before.splitlines() for x in ("48", "12", "0.6", "1", "2", "SQL で確認")), before
        page["body"][0]["items"][0]["value"] = 480
        p.write_text(json.dumps(page))
        after = draft_of(p)
        assert before != after and "480" in after.splitlines() and "48" not in after.splitlines(), after
    print("selftest ok")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        selftest()
    elif args and args[0] in {"pages", "text", "draft", "export", "keep", "jp"}:
        fn = globals()["cmd_" + args[0]]
        import inspect
        try:
            inspect.signature(fn).bind(*args[1:])
        except TypeError:
            sys.exit(__doc__)
        run(lambda: fn(*args[1:]))
    else:
        sys.exit(__doc__)
