#!/usr/bin/env python3
"""usage: migrate.py [check]                         前の版のワークスペースで、変えるものを出す（何も変えない）
       migrate.py apply                         控えを .desk/migrate/<時刻>/ に取ってから、rules/ を移し、決まりの ID とパスを書き換え、frontmatter を足し、ワークスペースの決まりの ID を外し、rules/ を recipes/ にする
       migrate.py relink <P-ID> <rules/ のファイル>|--split   分け直しで行き先が決まらない台帳の提案の、行き先を決める（apply の要判断に出る）
       migrate.py relink-id <ws- の ID> <ワークスペースのファイル>|戻さない   ID を外すときにファイルが決まらない ID（2 つのファイルにある・どこにもない）の行き先を決め、ID を外す
       migrate.py to-user                       ワークスペースの desk.toml を個人の設定（~/.desk.toml。DESK_CONFIG があればそのパス）に移し、workspace を足す
       migrate.py kumu [--apply]                kumu のスキルへの参照を確かめる（--apply は控えを取って本文だけ書き換える）
       migrate.py --selftest
ワークスペース（desk.toml か、前の版の factory.toml のあるフォルダ）を、今の版へ移す。2026-10-24 の版で、スキルの名前を slides-・docs- で始め、
プラグインのファイルを読む場面ごとに分け、決まりの ID を主題で付け直した（ids_20261024.json）。ID の表は日付の順に当てる（あとの版で足すときは ids_<日付>.json を置く）。
2026-10-25 の版で、名前を AI Desk Tools にそろえた（factory.toml → desk.toml、.factory/ → .desk/、factory-init・doctor・migrate・kaizen → desk-、
[factory] → [desk]、[drive] factory → [drive] desk）。置き場所は変えない（どれもワークスペースの中）。同じ日に、dreaming を desk-dreaming に、
決まりの ID の factory-dreaming を desk-dreaming にした（ids_20261025.json）。記録のフォルダ .desk/dreaming/ と台帳の by の値 dreaming は替えない。
2026-10-27 の版で、ワークスペースの決まりを frontmatter（description・paths）で出すようにした。前の版の rules/<スキル>/<ファイル>（プラグインの同じパスへの上書き）には、
paths にそのパスを書いた frontmatter を足す（出る場面は前と同じ。ファイルは動かさないので、台帳のファイルへのつながりもそのまま）。
同じ日の次の版で、ワークスペースの決まりから ID（[ws-…]）を外した。ID → 書いてあるファイルの対応を台帳の migrated の記録に残し（ledger.py は前の記録の ID をそのファイルとして読む。
台帳の前の行は書き換えない）、ファイルごとに ID を外す前と後の全文を「移行」の版として残す（ledger.py undo で戻せる）。
2026-10-29 の版で、rules/ を recipes/ にし、決まりのファイルを 1 つずつフォルダにした（rules/<…>/<名前>.md → recipes/<名前>/RECIPE.md）。frontmatter の paths は step にする
（当たるプラグインのファイルがどれも材料を集める作業なら gather、どれも組む作業なら build、ほかは書かない）。paths のなかったものは per_material: true（資料ごとに選ぶ）。
点検の checks.py は recipes/slide_checks/・doc_checks/ に、ドキュメントのテンプレートは recipes/doc_templates/templates/ に移す。台帳・AGENTS.md・CLAUDE.md・顧客の memory.md・
レシピ・構成案の中の前のパスも書き換える。前の段の移しは rules/ の中で済ませてから、最後にこの段を回す。
2026-10-29 の版で、source-scout を desk-crawl にした（決まりの ID は ids_20261029.json）。記録の .desk/scout/<話題>/ は、状態・種類・mode を今の形にして .desk/crawl/<話題>/ に移す。
同じ日に、全体の索引 references_index.md を、手で書くものから refs.py index が台帳（references.md）から作るものにした。手で書いた前の索引は、Drive の節を drive_folders.md に、
作り直した索引に出ない行を Research/references.md に移し、同じ出典が出る行は消して（控えに残す）、作り直す。
2026-10-31 の版で、スキルを中身の種類で組み直した（deck-practices → deck-workflow など。RESTRUCTURE）。本文・台帳の中のプラグインのパスとスキルの名前を書き換え、
ワークスペースの rules/・recipes/ の下のパスと決まりの ID は替えない。
何度回してもよい。標準ライブラリだけ。2026-11-02 のバージョンで、道具のスキルの名前を、動かす先の名前にした（slides-build → google-slides、docs-build → google-docs、vids-build → google-vids。RENAMED_1102）。
2026-11-04 のバージョンで、pi でほかのパッケージの google-slides などと名前がぶつかるので、build-slides・build-docs・build-vids にした（RENAMED_1104。RENAMED_1102 は今の名前へ直に替える）。
google-* はほかのパッケージにもある名前なので、文の中では desk-tools: のあとと <… folder> だけを替え、ほかは替えず知らせもしない（google-* だったのは 2026-11-02〜11-04 だけ）。台帳の変更先は替える。
lib/ をやめ、共有のスクリプトを持ち主のスキルの scripts/ に置いた（lib/ledger.py → desk-feedback/scripts/ledger.py など。LIB_1102）。どれも RESTRUCTURE の最後に当てる。
2026-12-11 のバージョンで、出典と事実の台帳を kumu の references.json（references/v1）にした。資料のフォルダの references.md と構成案の「出典の表」を
references.json にし（前のものは .desk/migrate/references_md_<時刻>/ に控える。前の形の読み方は refs_md.py）、作った索引 references_index.md はやめて消す
（前の出典は references.json を grep で探す）。手で書いた前の索引は、先に 2026-10-29 の段で分けてから移す。
"""
import contextlib, fnmatch, json, os, re, shutil, subprocess, sys, tempfile, time
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[1]  # プラグインの skills/
sys.path.insert(0, str(HERE))  # desk.py・ledger.py は、持ち主（desk-init・desk-feedback）のものの写し。refs_md.py は desk-migrate だけのもの
import desk  # noqa: E402  ワークスペースの探し方
import ledger  # noqa: E402  台帳の提案の状態（state）
import refs_md  # noqa: E402  2026-12-11 より前の台帳（references.md と「出典の表」）。前の段の移しと、references.json への移しが読む
from ledger import TOPICS  # noqa: E402  決まりの ID の主題
MAPS = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(HERE.glob("ids_*.json"))]  # 日付の順。ids: 前の ID → 今の ID、prefixes: 前の接頭辞 → 今の接頭辞（ws- と、もうない ID に使う）
MOVES = [  # rules/ の下の前のパス → 今のパス（上から当てる。フォルダはその下を全部）
    ("deck-practices/visual.md", "slides-build/visual.md"), ("deck-practices/reuse.md", "slides-build/reuse.md"),
    ("deck-practices/visual_doc.md", "docs-build/visual.md"), ("deck-build/slides.md", "slides-build/pages.md"),
    ("deck-build", "slides-build"), ("doc-build", "docs-build"), ("deck-template", "slides-template"),
    ("slides-speaker-notes", "vids-voice"), ("vids-beta", "vids-build"),
    *((f"factory-{s}", f"desk-{s}") for s in ("init", "doctor", "migrate", "kaizen")), ("dreaming", "desk-dreaming"), ("source-scout", "desk-crawl")]
OLD_CONF, OLD_DIR = "factory.toml", ".factory"  # 2026-10-25 より前の設定と記録のフォルダの名前
NAMES = [  # 2026-10-25 の名前の替え。本文・台帳と、設定に当てる（決まりの ID の factory-dreaming は ids_20261025.json で替える。
           # .factory は、パスの頭にあるものだけが記録のフォルダ。~/.factory・${HOME}/.factory・.factory-old はほかのもの）
    (r"(?<![A-Za-z0-9_-])factory-(init|doctor|migrate|kaizen)(?![A-Za-z0-9_-])", r"desk-\1"), (r"(?<![\w-])factory\.toml", "desk.toml"),
    (r"(?<![\w/.~}$-])\.factory(?![\w.-])", ".desk"), (r"\[drive\] factory\b", "[drive] desk"), (r"\bdrive\.factory\b", "drive.desk"), (r"\[factory\] private", "[desk] private")]
SPLIT = {  # 中身を場面ごとに分けたプラグインのファイル。ワークスペースの上書きも、どの節への足しかで分け直す
    "deck-practices/SKILL.md": "deck-practices/SKILL.md・start.md・agents.md・deliver.md・revise.md、slides-build/workflow.md",
    "slides-build/pages.md": "slides-build/pages.md・diagrams.md・commands.md・themes.md・images.md・api.md・legacy.md（前の deck-build/slides.md）",
    "slides-build/SKILL.md": "slides-build/SKILL.md・lint.md、deck-practices/drive.md（前の deck-build/SKILL.md）",
    "docs-build/SKILL.md": "docs-build/SKILL.md・lint.md・api.md・themes.md・templates.md（前の doc-build/SKILL.md）",
    "deck-review/SKILL.md": "deck-review/SKILL.md・ask.md・fix.md・prompt_fix.md、deck-practices/agents.md（サブエージェントの起こし方）",
    "desk-dreaming/SKILL.md": "desk-dreaming/SKILL.md・run.md・apply.md",
    "desk-dreaming/run.md": "desk-dreaming/run.md・prompt_propose.md（4 の a〜d の案の出し方。2026-10-25）",
    "slides-template/SKILL.md": "slides-template/SKILL.md・create.md・dark.md・fonts.md",
    "vids-build/SKILL.md": "vids-build/SKILL.md・avatars.md、vids-build/failures.md（失敗したときの節。2026-11-02）",
    "deck-practices/content.md": "deck-practices/content.md・content_customer.md・content_internal.md・content_explain.md（§1 の資料の種類ごとの決まり）、deck-writing/SKILL.md（§0 のどの資料でも同じこと。2026-10-30）",
    "slides-build/visual.md": "slides-build/visual.md、deck-design/SKILL.md（§3・§4 の色と形のベストプラクティスと、§6 の slides-visual-048・049。2026-10-30）",
    "deck-design/slides.md": "deck-design/slides.md・slides_patterns.md（§5〜8 の表とグラフ・図の型・AI の癖・使わない提案。2026-11-05）",
    "build-vids/SKILL.md": "build-vids/SKILL.md・create_update.md（手順 5〜7 で create と update が中ですること。2026-11-18）",
    "desk-migrate/SKILL.md": "desk-migrate/SKILL.md・apply_lines.md（apply が出す行ごとの意味。2026-11-18）"}
B = "A-Za-z0-9_-"  # ID とスキルの名前の前後の区切り（和文は続けて書いてもよいので、英数字だけを見る）
DREAMING = re.compile(rf"(?<![{B}])(?<!\.desk/)dreaming(?![{B}])(?!/(?:last_run|log|backup)\b)")  # 2026-10-25 より前のスキルの名前。記録のフォルダ .desk/dreaming/（中の last_run・log・backup）は替えない
MOVED_31 = {"deck-practices/rules.md": "desk-feedback/routing.md", **{f"deck-practices/{x}.md": f"deck-writing/{x}.md" for x in ("content", "content_customer", "content_internal", "content_explain")},
            "slides-build/visual.md": "deck-design/slides.md", "docs-build/visual.md": "deck-design/docs.md", "slides-build/workflow.md": "deck-workflow/slides_steps.md",
            "slides-build/prompt_pages.md": "deck-workflow/prompt_pages.md", "slides-build/reuse.md": "deck-workflow/reuse.md", "deck-comments/SKILL.md": "deck-workflow/comments.md",
            "slides-template/SKILL.md": "slides-build/template.md", **{f"slides-template/{x}.md": f"slides-build/template_{x}.md" for x in ("create", "dark", "fonts")},
            "desk-recipes/SKILL.md": "desk-feedback/recipes.md"}  # 2026-10-31 に動かしたファイル（<スキル>/<ファイル>）
LIB_SCRIPT = r"(?!/scripts(?![A-Za-z0-9_-]))(?!`? の `?scripts/)"  # deck-practices/scripts は 1 つのまとまり。スキルの名前だけの替えを、その後ろに当てない（フォルダ・glob・cd の形も。deck-workflow/scripts/ には drive_put.py と comments.py しかない）
OLD_LAYOUT_31 = ('deck-comments/SKILL.md', 'deck-comments/prompt_watch.md', 'deck-practices/SKILL.md', 'deck-practices/agents.md', 'deck-practices/content.md', 'deck-practices/content_customer.md', 'deck-practices/content_explain.md', 'deck-practices/content_internal.md', 'deck-practices/deliver.md', 'deck-practices/drive.md', 'deck-practices/materials.md', 'deck-practices/revise.md', 'deck-practices/rules.md', 'deck-practices/start.md', 'deck-research/SKILL.md', 'deck-research/sources.md', 'desk-recipes/SKILL.md', 'docs-build/SKILL.md', 'docs-build/api.md', 'docs-build/lint.md', 'docs-build/templates.md', 'docs-build/themes.md', 'docs-build/visual.md', 'slides-build/SKILL.md', 'slides-build/api.md', 'slides-build/commands.md', 'slides-build/diagrams.md', 'slides-build/images.md', 'slides-build/legacy.md', 'slides-build/lint.md', 'slides-build/pages.md', 'slides-build/prompt_pages.md', 'slides-build/reuse.md', 'slides-build/themes.md', 'slides-build/visual.md', 'slides-build/workflow.md', 'slides-template/SKILL.md', 'slides-template/create.md', 'slides-template/dark.md', 'slides-template/fonts.md')  # 2026-10-31 の前に、組み直したスキルにあった md（古い glob を、前に実際にあったファイルでだけ当てる）
WS_PATH = r"(?<![A-Za-z0-9_-])[^\s`'\"()（）「」、。・,]*?(?<![A-Za-z0-9_-])(?:rules|recipes)/[^\s`'\"()（）「」、。・,]*"  # ワークスペースのパス（rules/・recipes/ の下は、深さによらず 2026-10-31 の替えを当てない）
RENAMED_31 = {"deck-practices": "deck-workflow", "deck-comments": "deck-workflow", "slides-template": "slides-build", "desk-recipes": "desk-feedback", "deck-research": "desk-research"}  # 2026-10-31 のスキルの名前の替え
LIB_ANCHOR = r"((?:<plugin>|<プラグインのフォルダ>)/|(?<![^\s`'\"(（「・、=:|*])(?:\$[A-Za-z_]+/)?(?:\.\./)+)"  # プラグインの lib/ と分かる前の形（2026-11-02 の替え）
RENAMED_1102 = {"slides-build": "build-slides", "docs-build": "build-docs", "vids-build": "build-vids"}  # vids-voice は google-vids（今の build-vids）に寄せたが、ファイルの名前も替えたので、名前だけは替えない（下の決まった形だけ）  # 2026-11-02 のスキルの名前の替え（道具のスキルを、動かす先の名前に。vids-voice は google-vids に寄せた）。2026-11-04 の名前（build-*）へ直に替える
OLD_LAYOUT_1102 = ('docs-build/SKILL.md', 'docs-build/api.md', 'docs-build/lint.md', 'docs-build/templates.md', 'docs-build/themes.md', 'slides-build/SKILL.md', 'slides-build/api.md',
                   'slides-build/commands.md', 'slides-build/diagrams.md', 'slides-build/images.md', 'slides-build/legacy.md', 'slides-build/lint.md', 'slides-build/pages.md',
                   'slides-build/template.md', 'slides-build/template_create.md', 'slides-build/template_dark.md', 'slides-build/template_fonts.md', 'slides-build/themes.md',
                   'vids-build/SKILL.md', 'vids-build/avatars.md', 'vids-build/internal_api.md', 'vids-voice/SKILL.md', 'vids-voice/en.md', 'vids-voice/ja.md', 'vids-voice/prompt_review.md')  # 2026-11-02 の前の、名前を替えたスキルの md（前のファイルにしか当たらない glob を見分ける）
MOVED_1102 = {"vids-voice/SKILL.md": "build-vids/voice.md", "vids-voice/ja.md": "build-vids/voice_ja.md", "vids-voice/en.md": "build-vids/voice_en.md",
              "vids-voice/prompt_review.md": "build-vids/prompt_voice_review.md"}  # 2026-11-02 に動かしたファイル（名前の替えの前に当てる。決まりの ID の vids-voice-… は替えない）
RENAMED_1104 = {"google-slides": "build-slides", "google-docs": "build-docs", "google-vids": "build-vids"}  # 2026-11-04 のスキルの名前の替え（pi でほかのパッケージと名前がぶつかるため）
G1104 = f"({'|'.join(RENAMED_1104)})"
MOVED_1105 = {"deck-workflow/research.md": "desk-research/SKILL.md"}  # 2026-11-05 に調べものを desk-research の SKILL.md に集めた。前の SKILL.md（調べ直し）は practices.md になったが、その替えは入れない: 今の SKILL.md の表から届くし、入れると 2 回目の apply が新しい SKILL.md まで practices.md にする（rewrite は何度当てても同じ）


LIB_1102 = {"desk": "desk-init", "gapi": "build-docs", "brand": "build-docs", "textlint": "build-docs", "sheet": "build-docs", "ledger": "desk-feedback", "refs": "deck-workflow"}  # 2026-11-02 に lib/ から持ち主のスキルの scripts/ へ移したスクリプト（desk.SHARED と同じ持ち主）


def moved_phrase(m):
    """「`deck-practices` の `rules.md`」のように、スキルとファイルを分けて書いたものを、今のスキルとファイルに（スキルの名前だけ替えると、ないファイルを指す）。
    パスの形（deck-practices/visual.md）に直して、前の版のどの替え（PATHS）も通してから分け直す。替わらなければ、そのまま（あとの名前の替えに任せる）。"""
    old = f"{m.group(2)}/{m.group(4)}"
    new = rewrite(old, ids=False)
    if new == old or new.count("/") != 1:
        return m.group(0)
    skill, file = new.split("/")
    return f"{m.group(1)}{skill}{m.group(1)} の {m.group(3)}{file}{m.group(3)}"


RESTRUCTURE = [  # 2026-10-31: 進め方・知見・道具でスキルを分け直した。決まりの ID は変えない（deck-research-・deck-comments- の ID は、後ろの - で替えない）
    (rf"(?<![.{B}])(`?)(deck-practices|deck-comments|slides-template|desk-recipes|slides-build|docs-build|vids-voice)\1\s*の\s*(`?)([\w.]+\.md)\3", moved_phrase),  # の の前後の空きはあってもなくても
    (r"<スキル deck-practices のフォルダ>/scripts/(desk|gapi|brand|textlint|sheet|ledger|refs)\.py", r"<プラグインのフォルダ>/lib/\1.py"),
    (r"<deck-practices folder>/scripts/(desk|gapi|brand|textlint|sheet|ledger|refs)\.py", r"<plugin>/lib/\1.py"),
    *((rf"(?<![.{B}]){re.escape(a)}(?![{B}])", b) for a, b in MOVED_31.items()),  # 前後がほかの語につながったもの（my-slides-build/visual.md、rules.mdx）は替えない
    (rf"(?<![.{B}])deck-practices/scripts/(drive_put)\.py(?![{B}])", r"deck-workflow/scripts/\1.py"),  # deck-workflow に残ったスクリプト（同じ相対の形のまま替わる）
    *((rf"(?<![.{B}]){a}(?![{B}])" + (LIB_SCRIPT if a == "deck-practices" else ""), b) for a, b in RENAMED_31.items()),
    # 2026-11-02: lib/ をやめ、共有のスクリプトを持ち主のスキルの scripts/ に置いた。道具のスキルの名前を google-slides・google-docs・google-vids にした（上の 10-31 の替えのあとに当てる。今の build-* へ直に替える）
    # lib/ はプラグインの根元で skills/ と並んでいたので、lib/<名前>.py を skills/<持ち主>/scripts/<名前>.py に替えれば、前に付いたものはそのままで同じところを指す。
    # 替えるのは、プラグインのものと分かる形だけ（<plugin>/・<プラグインのフォルダ>/ のあと、語の頭の ../ の並び〔$D/ のあとも〕のあと）。ほかの lib/（顧客のリポジトリの src/lib/ など）は替えない。
    # 台帳の変更先の値（skills/ からのパスの ../lib/<名前>.py）は、文と違うので lib_target が替える
    (LIB_ANCHOR + rf"lib/({'|'.join(LIB_1102)})\.py(?![{B}]|\.[{B}])", lambda m: f"{m.group(1)}skills/{LIB_1102[m.group(2)]}/scripts/{m.group(2)}.py"),
    (LIB_ANCHOR + rf"lib/yomiyasu/(scripts/(?:yomiyasu_lint|yomiyasu_diff|markdown_visibility)\.py|references/lists/[.{B}]+\.txt|LICENSE|UNICODE-LICENSE\.txt)(?![{B}])",
     r"\1skills/build-slides/scripts/yomiyasu/\2"),  # スキルに写した yomiyasu のファイルだけ（build-slides・build-docs・deck-review）
    (rf"(?<![{B}])(`?)vids-voice\1\s*→\s*", "`build-vids` → voiceover scripts: "),  # 「`vids-voice` → steps」も「vids-voice → steps」も
    (rf"(<(?:スキル )?)vids-voice( folder>| のフォルダ>)/({'|'.join(re.escape(k.split('/')[1]) for k in MOVED_1102)})(?![{B}])",
     lambda m: f"{m.group(1)}build-vids{m.group(2)}/{MOVED_1102['vids-voice/' + m.group(3)].split('/')[1]}"),  # <vids-voice folder>/SKILL.md → <build-vids folder>/voice.md  # 前の台本のスキルの場面（「`vids-voice` → steps」）は、build-vids の台本の場面に（前の場面の名前はそのあとに残す）
    *((rf"(?<![.{B}]){re.escape(a)}(?![{B}])", b) for a, b in MOVED_1102.items()),
    (rf"(?<![.{B}])vids-voice/scripts/", "build-vids/scripts/"), (rf"(<(?:スキル )?)vids-voice( folder>| のフォルダ>)/scripts/", r"\1build-vids\2/scripts/"),  # speaker_notes.py は名前のまま
    *((rf"(?<![.{B}])(?<![{B}]`){a}(?![{B}])", b) for a, b in RENAMED_1102.items()),  # ほかの語に `…` でつながったもの（a-`slides-build`）も替えない
    # 2026-11-04: 道具のスキルを build-* にした。google-* はほかのパッケージにもある名前（fe-google-tools の google-slides など）で、文からはどちらのものか決められない
    # （パスの形も、ほかのパッケージの同じ名前のフォルダにありうる）。替えるのは、名前の形でこのプラグインのものと決まる desk-tools: のあとと <… folder> だけ。台帳の変更先の値は lib_target が替える
    (rf"(?<=desk-tools:){G1104}(?![{B}])", lambda m: RENAMED_1104[m.group(1)]),
    (rf"(<(?:スキル )?){G1104}( folder>| のフォルダ>)", lambda m: f"{m.group(1)}{RENAMED_1104[m.group(2)]}{m.group(3)}"),
    *((rf"(?<![.{B}]){re.escape(a)}(?![{B}])", b) for a, b in MOVED_1105.items()),  # 2026-11-05 に動かしたファイル
    # 2026-11-05: desk-doctor を desk-init に入れた（SKILL.md → desk-init/doctor.md。scripts/doctor.py は同じ名前のまま desk-init/scripts/ へ）
    (rf"(?<![.{B}])desk-doctor/SKILL\.md(?![{B}])", "desk-init/doctor.md"), (rf"(?<![.{B}])(?<![{B}]`)desk-doctor(?![{B}])", "desk-init"),
    # 2026-11-18: 作成と保存済み資料の確認を、名前で区別する。旧名の CLI と import は互換の入口で保つ。
    (rf"(?<![{B}])build-slides/scripts/slides\.py(?![{B}])", "build-slides/scripts/build_slides.py"),
    (rf"(?<![{B}])build-slides/scripts/gslides\.py(?![{B}])", "build-slides/scripts/check_slides.py")]
# deck-practices/scripts のほかの形（lib/ へ移したスクリプト、フォルダ、glob、cd）は、どこを指すか文から分からない（$K/・./・.agents/skills/ など）ので、
# 雛形が書く形（上の <… のフォルダ>/scripts/）と台帳の値（skills/ から。rewrite の頭）だけを替え、ほかはどの形も old_scripts が要判断にする
OLD_SKILLS = set(RENAMED_31) | set(RENAMED_1102) | {"vids-voice", "desk-doctor"}  # 2026-10-31・2026-11-02 の前のスキルの名前（前の版の rules/<スキル>/ の上書きを見分ける。google-* のころには rules/ はもうない）
PATHS = [  # 本文の中のパスとスキルの名前（決まりの ID は先に替えるので、deck-build-005 などはもう残っていない）
    (r"deck-practices/visual_doc\.md", "docs-build/visual.md"), (r"deck-practices/visual\.md", "slides-build/visual.md"),
    (r"deck-practices/reuse\.md", "slides-build/reuse.md"), (r"deck-build/slides\.md", "slides-build/pages.md"),
    (r"deck-build/scripts/(docs|doc_layout)\.py", r"docs-build/scripts/\1.py"), (r"deck-build/scripts/(gapi|sheet|drive_put)\.py", r"deck-practices/scripts/\1.py"),
    *((rf"(?<![{B}]){a}(?![{B}])", b) for a, b in (("deck-build", "slides-build"), ("doc-build", "docs-build"), ("deck-template", "slides-template"),
                                                    ("slides-speaker-notes", "vids-voice"), ("vids-beta", "vids-build"))), *NAMES,
    (DREAMING, "desk-dreaming"),  # .factory を .desk にしたあとに当てる
    (rf"(?<![{B}])source-scout(?![{B}])", "desk-crawl"), (rf"(?<![{B}])\.desk/scout(?![{B}])", ".desk/crawl"), (rf"(?<![.{B}])scout\.py(?![{B}])", "crawl.py"),  # 2026-10-29。記録の .desk/scout/ は move_scout が .desk/crawl/ に移す
    ]
OLD_IDS = [re.compile(rf"(?<![{B}])(ws-)?(" + "|".join(sorted(map(re.escape, m["prefixes"]), key=len, reverse=True)) + rf")-(\d{{3}})(?![{B}])") for m in MAPS]
WS_ID = re.compile(r"\[(ws-[\w-]+?-\d{3})\]")
WS_FULL = re.compile(r"ws-[a-z][\w-]*?-\d{3}")  # 台帳の値がまるごとワークスペースの ID
unid = lambda t: re.sub(r"\[ws-[\w-]+?-\d{3}\] ?", "", t)  # ワークスペースの [ID] を外した文（TAGS と同じ外し方）
WS_ANY = re.compile(rf"(?<![{B}])ws-[a-z][\w-]*?-\d{{3}}(?![{B}])")  # ワークスペースの決まりの ID（角括弧のあるなしによらない）
PLUGIN_ID = re.compile(rf"(?<![{B}])(?!ws-)([a-z][\w-]*?)-\d{{3}}(?![{B}])")


def workspace(start="."):
    """今の版（desk.toml）か前の版（factory.toml）のワークスペース。上へたどって見つからなければ ~/.desk.toml の workspace（desk.py）。"""
    d = Path(start).resolve()
    if ws := next((x for x in (d, *d.parents) if (x / "desk.toml").is_file() or (x / OLD_CONF).is_file()), None):
        return ws
    return f[1] if (f := desk.locate(d)) else None


def conf_keys(text):
    """設定のキーを今の名前に: [factory] → [desk]、[drive] の中の factory → desk。行ごとに今のテーブルを見る（[slides.templates] のテーマの名前 factory は替えない）。"""
    table, out = None, []
    for line in text.splitlines(keepends=True):
        if m := re.match(r"\s*\[([^\]]+)\]", line):  # テーブルの見出し（字下げしてもよい）
            table = m.group(1).strip()
            line = re.sub(r"^(\s*)\[factory\]", r"\1[desk]", line)
        elif table == "drive":
            line = re.sub(r"^(\s*)factory(\s*=)", r"\1desk\2", line)
        out.append(line)
    return "".join(out)


def data_moves(ws):
    """2026-10-25 より前の名前で残っているもの: [(前, 今)]。"""
    return [(ws / old, ws / new) for old, new in ((OLD_CONF, "desk.toml"), (OLD_DIR, ".desk")) if (ws / old).exists()]


SCOUT_TIER = {"core": "follow", "muted": "candidate"}  # 2026-10-29: source-scout の状態 → desk-crawl の状態（muted は人が休ませた先。読まない dropped にはしない）
SCOUT_KIND = {"gmail": "gmail-search"}  # 種類の名前の替え（wiki は、どの wiki かが分からないので替えない）
SCOUT_MODE = {"filter": "Busy source: scan the first lines and open only posts that look like an announcement or match a marker note.",
              "index": "Digest source: open the original post of each item you pick, because the summary can be wrong."}  # mode は覚え書きになった


def scout_moves(ws):
    """2026-10-29: source-scout の記録 .desk/scout/<話題>/ → desk-crawl の .desk/crawl/<話題>/ [(前, 今)]。"""
    old = ws / ".desk" / "scout"
    return [(p, ws / ".desk" / "crawl" / p.name) for p in sorted(old.iterdir()) if p.is_dir()] if old.is_dir() else []


def scout_id(sid):
    k, _, ref = sid.partition(":") if isinstance(sid, str) else ("", "", "")
    return f"{SCOUT_KIND[k]}:{ref}" if k in SCOUT_KIND and ref else sid


def move_scout(ws):
    """.desk/scout/ の話題を、今の形（状態・種類・mode）にして .desk/crawl/ に移す。前の中身は .desk/migrate/scout_<時刻>/ に控える。
    移す先がもうあれば、上書きせずに出す（寄せるのは人が決める）。前の回の取りこぼし（misses）は、子の読み方の外れだったので写さない
    （今は、使う側が返したものだけを取りこぼしとして数える）。読み手の反応（feedback）と項目の value も、もう使わないので写さない。"""
    old = ws / ".desk" / "scout"
    if not old.is_dir():
        return []
    out, day, stamp = [], time.strftime("%Y-%m-%d"), time.strftime("%Y%m%d-%H%M%S")
    for src, dst in scout_moves(ws):
        if dst.exists():
            out.append(f"移していない（移す先がもうある。中身を寄せて前のほうを消す）: {src.relative_to(ws)}/ → {dst.relative_to(ws)}/")
            continue
        try:  # 1 つの話題が読めなくても（壊れた JSON、思わない形）、ほかの話題とあとの段は止めない
            reg = json.loads((src / "sources.json").read_text(encoding="utf-8")) if (src / "sources.json").is_file() else {"sources": {}, "notes": [], "next_note": 1}
            lines = [json.loads(l) for l in (src / "runs.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()] if (src / "runs.jsonl").is_file() else []
            n, srcs = reg.get("next_note", 1), {}
            for sid, e in reg.get("sources", {}).items():
                e = {**e, "tier": SCOUT_TIER.get(e.get("tier"), e.get("tier") or "candidate")}
                if text := SCOUT_MODE.get(e.pop("mode", None)):
                    e["notes"] = e.get("notes", []) + [{"id": f"n{n}", "text": text, "added": day, "helpful": 0, "harmful": 0}]
                    n += 1
                srcs[scout_id(sid)] = e
            reg["sources"], reg["next_note"] = srcs, n
            for done in reg.get("applied", {}).values():  # 当てた覚え書きの控え [何回目, 先, 文] の先も替える（記録し直したときに、当てたと分かるように）
                done["lessons"] = [[k[0], scout_id(k[1]), *k[2:]] if isinstance(k, list) and len(k) > 1 else k for k in done.get("lessons", [])]
            rows = []
            # ponytail: 前の読み手の反応（feedback・value 0）は手柄から外さずに捨てる。used を消すと「使われた済み」の印も消えるため。source-scout の記録は 3 日分しかない
            for r in lines:
                r.pop("feedback", None), r.pop("misses", None)
                for x in (x for k in ("reads", "discovered", "lessons") for x in r.get(k, []) if isinstance(x, dict) and "source" in x):
                    x["source"] = scout_id(x["source"])
                for i in r.get("items", []):
                    i.pop("value", None)
                    i["seen_in"] = [scout_id(x) for x in i.get("seen_in", [])]
                    if i.get("origin"):
                        i["origin"] = scout_id(i["origin"])
                rows.append(json.dumps(r, ensure_ascii=False))
        except (OSError, ValueError, TypeError, AttributeError) as e:
            out.append(f"要判断: {src.relative_to(ws)}/ を読めないので移していない（{e}）。直してから apply を回し直すか、要らなければ消す")
            continue
        (backup := ws / ".desk" / "migrate" / f"scout_{stamp}").mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, backup / src.name, dirs_exist_ok=True)  # 移す話題だけを控える（移さないものを回すたびに写さない）
        dst.mkdir(parents=True)
        (dst / "sources.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        if rows:
            (dst / "runs.jsonl").write_text("\n".join(rows) + "\n", encoding="utf-8")
        shutil.rmtree(src)  # plan.json は前の回の読み方なので写さない（次の plan が作る）
        out.append(f"移した: {src.relative_to(ws)}/ → {dst.relative_to(ws)}/（状態・種類・mode を desk-crawl の形にした）")
        if wiki := sorted(x for x in srcs if x.startswith("wiki:")):
            out.append(f"要判断: {dst.relative_to(ws)}/sources.json の {'・'.join(wiki)} は、wiki のサービスの名前（confluence: など）の先にする（desk-crawl の kinds.md）")
    if not any(p.is_dir() for p in old.iterdir()):  # 話題を移し終えたら、残りのファイル（.DS_Store など。話題でないので控えない）ごと消す。残すと crawl.py が止まったままになる
        shutil.rmtree(old)
        out.append("要判断: 定期の集めを前の名前（source-scout）で登録していれば、登録したプロンプトのスキルの名前を desk-crawl に替える（登録はワークスペースの外にあり、ここからは直せない）")
    return out


DRIVE = "drive_folders.md"  # Drive のフォルダと上げた資料（手で持つ）。2026-10-29 まで references_index.md の節
DRIVE_HEAD = re.compile(r"## Google Drive の置き場所(（[^`]*）)?\s*$")  # 前の索引の Drive の節の見出し（説明の文の中の `## Google Drive の置き場所` は見出しでない）
FORMAT = re.compile(r"`[^`]*<[^>`]+>[^`]*`")  # 前の索引の書き方の例（`- [<顧客>: <会議の名前>](…)`）。出典でない


MARK = "<!-- desk-migrate が前の references_index.md から移した。この行を消すと、次の apply でまた移す -->"  # 移しを 1 度だけにする印。足した塊の最後の行
RESEARCH_HEAD = refs_md.HEAD + "資料に結びつかない出典（調べもの・会議）の台帳。足すときは `refs_md.py add Research <URL>`。\n\n"


def index_plan(ws):
    """手で書いた前の形の references_index.md の分け方: (Drive の節の行, {節の見出し: 移す行}, [(節の見出し, 消す行)], 移さない行)。前の形でなければ None。
    URL か会議の ID のある行は、まず消すほうに入れる（作り直した索引に見えるかは settle が確かめ、見えないものは移すほうに回す）。場所のない行
    （使わなかった資料・URL を残していない資料・調べもの）は移す。頭の説明と、前の雛形の書き方の例は移さない（_dropped.md に残す）。"""
    if refs_md.generated(p := ws / refs_md.INDEX):
        return None
    drive, moved, dropped, skipped, sec = [], {}, [], [], None
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("## "):
            sec = DRIVE if DRIVE_HEAD.match(line) else line[3:].strip()
        elif not line.strip():
            if sec == DRIVE:
                drive.append(line)
        elif line.startswith("# "):  # 題と、# で書いた見出し。移さないが、一覧に残す
            skipped.append(line)
        elif not (ks := refs_md.keys(line)) and (sec is None or FORMAT.search(line)):
            skipped.append(line)
        elif sec == DRIVE:
            drive.append(line)
        elif ks:
            dropped.append((sec or "（見出しの前）", line))
        else:
            moved.setdefault(sec, []).append(line)
    return drive, moved, dropped, skipped


def research_block(moved):
    """Research/references.md に足す行。移す行を、前の索引の節の見出しの下に並べる。箇条書きでない行（番号の箇条書き・地の文）は `- ` の箇条書きにする
    （refs_md.py index は箇条書きと表の行しか読まないので、そのままだと索引に出ない）。"""
    bullet = lambda x: x if re.match(r"\s*[-*] |\s*\|", x) else "- " + re.sub(r"^\s*(?:\d+[.)]|\+)\s+", "", x).strip()
    return ([f"## 前の索引から移したもの（{time.strftime('%Y-%m-%d')}）", "", "前の references_index.md（手で書いた形）にあって、作り直した索引に出ない行。見出しは前の索引の節。"]
            + [x for s, ls in moved.items() for x in ("", f"### {s}", "", *map(bullet, ls))])


def settle(ws, moved, dropped, today):
    """消す行のうち、移しを済ませたあとの索引に URL か会議の ID が 1 つでも見えないものを、移す行に回す。(移す行, 消す行, 回せない行)。
    見えるかは、台帳の写しに移しを当てて索引を作り、その文で見る（どの台帳の本文が行に出るか、どこで切るかを当て推量しない）。移すと出る本文が替わるので、
    回すものがなくなるまで繰り返す。移しがもう済んでいる（Research/references.md に印がある）なら、回せない行を返す（前の索引は消さない）。"""
    moved, dropped = {s: list(ls) for s, ls in moved.items()}, list(dropped)
    research = ws / "Research" / "references.md"
    done = research.is_file() and MARK.encode() in research.read_bytes()
    while True:
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for f in refs_md.ledgers(ws):
                (dst := tmp / f.relative_to(ws)).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst)
            if moved and not done:
                (tmp / "Research").mkdir(exist_ok=True)
                append_block(tmp / "Research" / "references.md", RESEARCH_HEAD, research_block(moved))
            fill_uses(tmp, [x for _, x in dropped])
            seen = set(refs_md.keys("\n".join(refs_md.index_lines(tmp, today))))
        bad = [(s, x) for s, x in dropped if not set(refs_md.keys(x)) <= seen]
        dropped = [d for d in dropped if d not in set(bad)]
        if not bad or done:
            return moved, dropped, bad
        for s, x in bad:
            moved.setdefault(s, []).append(x)


def fill_uses(ws, lines):
    """台帳の新しい形の行で使い道が空のものに、同じ出典の前の索引の行の文（名前と URL のあと）を写す。写した [(台帳, ID, 文)]（戻すときに消す）。"""
    text = {}
    for line in lines:
        if ks := refs_md.keys(line):
            text.setdefault(ks[0], re.sub(rf"^\s*-\s*(\[[^\]]*\]\({refs_md.URL.pattern}\))?\s*—?\s*", "", line).strip())  # 頭のリンクを外す（URL の対の括弧も、refs と同じに読む）
    done = []
    for f in refs_md.ledgers(ws):
        try:
            ledger_text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:  # set_cells は読み直して書くので、壊れたバイトのある台帳には写さない（止めると、apply のほかの段も進まない）
            continue
        ch = {}
        for sid, r in refs_md.sources(ledger_text)[1].items():
            if (ks := refs_md.keys(r["場所"])) and ks[0] in text and not r["使い道"].strip():
                ch[sid] = {"使い道": text[ks[0]]}
        if ch:
            refs_md.set_cells(f, ch)
            done += [(f.relative_to(ws).as_posix(), sid, c["使い道"]) for sid, c in ch.items()]
    return done


def append_block(p, head, block):
    """block を、終わりの印（MARK）と一緒に 1 回の書き込みで p の末尾に足す（p がなければ head から作る）。印がもうあれば足さずに False。
    前の中身は読み解かず書き戻さないので、壊れたバイトがあっても止まらない。人が中の行を直しても、印が残る限り二度足さない。"""
    old = p.read_bytes() if p.is_file() else b""
    if MARK.encode() in old:
        return False
    # shortcut: 書き込みの途中で止まると、印のないまま半分が残り、回し直すと二重になる。1 回の書き込みなので、まず起きない。起きたら、印のない塊を手で消す
    with open(p, "ab") as f:
        f.write(((head if not old.strip() else "\n") + "\n".join(block).strip("\n") + "\n" + MARK + "\n").encode("utf-8"))
    return True


def move_index(ws):
    """2026-10-29: 手で書いた references_index.md を分け、refs_md.py index が作るものにする。前のものは .desk/migrate/ に控える。
    Drive の節は drive_folders.md に、作り直した索引に出ない行は節の見出しごと Research/references.md に移す（どちらも、印の付いた塊を 1 度だけ足す）。
    同じ出典が出る行は消し（控えと _dropped.md に残す）、その出典の新しい形の行の使い道が空なら、前の行の文を写す。"""
    if not (plan := index_plan(ws)):
        return []
    drive, moved, dropped, skipped = plan
    today = time.strftime("%Y-%m-%d")
    moved, dropped, stuck = settle(ws, moved, dropped, today)
    if stuck:  # 印のある塊にはもう足せない。消すと見えなくなる行を消さない
        return [f"要判断: references_index.md を分けていない。前の移しの印のある Research/references.md に足せないのに、消すと索引に見えなくなる行が {len(stuck)} 行ある"
                f"（例: {stuck[0][1][:80]}）。前に移した塊を、印の行まで消してから apply を回し直す"]
    p, stamp, n = ws / refs_md.INDEX, time.strftime("%Y%m%d-%H%M%S"), 1
    (bk := ws / ".desk" / "migrate").mkdir(parents=True, exist_ok=True)
    while (bk / f"references_index_{stamp}.md").exists():  # 同じ秒に回し直しても、前の控えと消した行の一覧を上書きしない
        n += 1
        stamp = f"{stamp.split('_')[0]}_{n}"
    shutil.copy2(p, bk / f"references_index_{stamp}.md")
    out = [f"控え: .desk/migrate/references_index_{stamp}.md"]
    unplaced = []  # 印のある塊がもうあって足さなかった行のうち、そのファイルにない行（前の移しのあとに前の索引に足した行など）。一覧に残す
    def move(what, dst, head, block, k):
        if k:
            dst.parent.mkdir(exist_ok=True)
            if append_block(dst, head, block):
                out.append(f"移した: references_index.md の{what} → {dst.relative_to(ws)}（{k} 行）")
                return
            have = set(dst.read_text(encoding="utf-8", errors="replace").splitlines())  # 見るだけ。書き戻さない
            unplaced.extend(x for x in block if x.strip() and not x.startswith("#") and x not in have)  # 見出しは日付が替わるので比べない
            out.append(f"移していない（もう移してある。塊の最後の印の行を消すと、また移す）: references_index.md の{what} → {dst.relative_to(ws)}（{k} 行）")
    move("「Google Drive の置き場所」", ws / DRIVE, (HERE.parent / "templates" / DRIVE).read_text(encoding="utf-8").rstrip("\n") + "\n\n", drive, sum(bool(x.strip()) for x in drive))
    move("作り直した索引に出ない行", ws / "Research" / "references.md", RESEARCH_HEAD, research_block(moved), sum(map(len, moved.values())))
    filled = fill_uses(ws, [x for _, x in dropped])
    if unplaced:
        out.append(f"要判断: 前に移した塊（印のあるもの）になく、どこにも移していない行が {len(unplaced)} 行ある（例: {unplaced[0][:80]}）。"
                   f"_dropped.md の「移していない行」から、drive_folders.md か Research/references.md に手で足す")
    if dropped or skipped or unplaced:
        (bk / f"references_index_{stamp}_dropped.md").write_text(
            "".join(x + "\n" for _, x in dropped)
            + "".join(["\n## 使い道に写した台帳の行（戻すときは、この使い道を消す）\n\n"] * bool(filled) + [f"- {f} {sid}: {u}\n" for f, sid, u in filled])
            + "".join(["\n## 移さなかった行（前の索引の頭の説明と、前の雛形の書き方の例）\n\n"] * bool(skipped) + [x + "\n" for x in skipped])
            + "".join(["\n## 移していない行（前に移した印のある塊にない行。要るものは手で足す）\n\n"] * bool(unplaced) + [x + "\n" for x in unplaced]), encoding="utf-8")
        out.append(f"消した: references_index.md の、作り直した索引に同じ出典が出る行（{len(dropped)} 行）と、頭の説明・書き方の例（{len(skipped)} 行）。"
                   f"一覧は .desk/migrate/references_index_{stamp}_dropped.md。台帳の使い道が空だった {len(filled)} 行には、前の行の文を写した（同じ一覧の末尾）")
    p.unlink()
    out.append(f"作り直した: references_index.md（refs_md.py index。{refs_md.index(ws)} 件。手で直さない）")
    seen = set(refs_md.keys((ws / refs_md.INDEX).read_text(encoding="utf-8", errors="replace")))
    if lost := [x for _, x in dropped if not set(refs_md.keys(x)) <= seen]:  # settle と同じになるはず。違えば知らせる（消した行は控えと一覧にある）
        out.append(f"要判断: 消した行のうち {len(lost)} 行の URL が、作り直した索引に見えない（例: {lost[0][:80]}）。一覧から Research/references.md に写す")
    if hid := [x for ls in moved.values() for x in ls if not set(refs_md.keys(x)) <= seen]:  # 移した行の URL と会議の ID も、どれも索引のどこかの行に出る
        out.append(f"要判断: 移した行のうち {len(hid)} 行の URL が、作り直した索引に見えない（例: {hid[0][:80]}）。Research/references.md の行の形を見る")
    return out


LEDGER, LEDGER_DIRS = "references.json", ("Customers", "Internal", "Research")  # 2026-12-11 からの台帳（kumu の references/v1）と、移すフォルダ
SRC_CAT = dict(zip(refs_md.SRC_KINDS, ("official", "article", "internal", "meeting", "chat", "data", "oral")))  # 公式 → official …（並びは同じ）
FACT_CAT = dict(zip(refs_md.FACT_KINDS, ("availability", "computed", "number", "customer", "name", "hypothesis")))  # 提供 → availability … 見立て → hypothesis
FACT_STATUS = {"照合済": "verified", "済": "checked", "未": "unverified", "-": "unverified"}
MOVED_FACTS = "references.json の facts に移した（desk-migrate、2026-12-11）。"
LEDGER_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def ledger_folders(ws):
    """2026-12-11: references.json に移す資料のフォルダ（references.md があるか、構成案に ID の列のある「出典の表」の行がある）。"""
    out = set()
    for d in LEDGER_DIRS:
        if (ws / d).is_dir():
            out |= {p.parent for p in (ws / d).rglob("references.md")} | {p.parent for p in (ws / d).rglob("構成案*.md")}
    def pending(f):
        if (f / "references.md").is_file():
            return True
        try:
            rows = refs_md.facts(f)
        except UnicodeDecodeError:  # 「出典の表」の節があるときだけ、移すときに要判断にする
            return any("出典の表".encode() in o.read_bytes() for o in f.glob("構成案*.md"))
        return bool(rows) and not rows[0]["_legacy"]
    return sorted(f for f in out if pending(f))


def real_date(v, today):
    with contextlib.suppress(ValueError):
        return v if refs_md.DATE.fullmatch(v) and date.fromisoformat(v) and v <= today else None
    return None


def legacy_rows(text):
    """references.md の、新しい形の表（見出しが SRC_COLS）の外の行: 箇条書きと、ほかの表の行（refs_md.entries が前の形として読むもの）。[(新しい形の行か, 列か本文)]。"""
    lines, cols, out = text.splitlines(), None, []
    heads = {i for i in range(len(lines) - 1) if refs_md.row(lines[i]) and (s := refs_md.row(lines[i + 1])) and all(re.fullmatch(r":?-+:?", c) for c in s)}
    for i, line in enumerate(lines):
        if i in heads:
            cols = refs_md.row(line)
            continue
        if (c := refs_md.row(line)) is None:
            cols = None
            if m := re.match(r"\s*[-*] +(.+)", line):
                out.append((False, m.group(1).strip()))
        elif all(re.fullmatch(r":?-*:?", x) for x in c) or re.fullmatch(r"F\d+", c[0]):  # 区切りと、出典の表の事実
            continue
        elif cols == list(refs_md.SRC_COLS):
            out.append((True, dict(zip(refs_md.SRC_COLS, c + [""] * len(refs_md.SRC_COLS)))))
        else:
            out.append((False, " — ".join(x for x in c if x)))
    return out


def ledger_json(f, today):
    """資料のフォルダ f の前の台帳から作る references.json の中身と、知らせる行。"""
    d, notes, src = {"apiVersion": "references/v1", "kind": "references", "references": {}, "facts": {}}, [], {}
    text = (f / "references.md").read_text(encoding="utf-8") if (f / "references.md").is_file() else ""
    n = 0
    for new, r in legacy_rows(text):
        if new:
            sid = r["ID"]
            if sid in src or not LEDGER_ID.fullmatch(sid):
                k = 2
                while f"{sid}-{k}" in src:
                    k += 1
                notes.append(f"出典の ID「{sid}」が重なるか ID の形でないので {(sid := (sid if LEDGER_ID.fullmatch(sid) else 'S') + f'-{k}')} にした")
            loc = " ".join(r["場所"].split())
            e = {"title": " ".join(r["名前"].split()) or loc or sid}
            if loc:
                e["location"] = loc
            if r["種類"] in SRC_CAT:
                e["category"] = SRC_CAT[r["種類"]]
            elif r["種類"]:
                notes.append(f"{sid} の種類「{r['種類']}」は移す先がないので書いていない")
            if r["社外"] in ("可", "不可"):
                e["public"] = r["社外"] == "可"
            for col, k in (("確かめた日", "checkedAt"), ("元の更新日", "updatedAt")):
                if v := real_date(r[col].strip(), today):
                    e[k] = v
            if u := " ".join(r["使い道"].split()):
                e["note"] = u
        else:
            n += 1
            body = " ".join(r.split())
            sid = f"L{n}"
            e = {"title": body if len(body) <= 200 else body[:200] + "…"}
            if ks := refs_md.URL.findall(body) or refs_md.MTG.findall(body):
                e["location"] = ks[0]
            if len(body) > 200:
                e["note"] = body
            if dates := [x for x in refs_md.DATE.findall(body) if real_date(x, today)]:
                e["checkedAt"] = max(dates)
        src[sid] = e
    d["references"] = src
    rows = refs_md.facts(f)
    if rows and rows[0]["_legacy"]:
        notes.append(f"{rows[0]['_file']} の「出典の表」は ID の列のない前の形なので、移していない（そのまま残す）")
        rows = []
    by = {r["ID"]: r for r in rows}
    def basis(r, seen=()):
        s = [x for x in refs_md.ids(r["出典"]) if x in src]
        for x in refs_md.ids(r["出典"], "F"):
            if x in by and x not in seen:
                s += basis(by[x], (*seen, r["ID"]))
        return list(dict.fromkeys(s))
    for r in rows:
        fid = r["ID"]
        if fid in d["facts"]:
            notes.append(f"事実の ID「{fid}」が重なる（あとの行を残した）")
        kind = FACT_CAT.get(r["種類"])
        if not kind:
            notes.append(f"{fid} の種類「{r['種類']}」は移す先がないので number にした（直す）")
            kind = "number"
        e = {"claim": " ".join(r["言うこと"].split()) or fid, "category": kind}
        if kind != "hypothesis":
            if miss := [x for x in refs_md.ids(r["出典"]) if x not in src]:
                notes.append(f"{fid} の出典 {', '.join(miss)} は references.md にないので外した")
            cell = " ".join(r["出典"].split())
            if refs_ := basis(r):
                e["basis"] = {"refs": refs_}
                if cell and refs_md.ID_RUN.sub("", cell).strip():
                    e["basis"]["note"] = cell
            else:
                notes.append(f"{fid} に出典がない（kumu lint が ref/sourceless-fact に出す）")
            e["status"] = FACT_STATUS.get(refs_md.state(r["確認"]), "unverified")
        d["facts"][fid] = e
    return d, notes


def ledger_errors(d):
    """kumu が読めない形（ID・空の題・2 行の文・日付・知らない出典）。"""
    errs = [f"ID「{k}」" for m in ("references", "facts") for k in d[m] if not LEDGER_ID.fullmatch(k)]
    for k, r in d["references"].items():
        errs += [f"{k} の {c}" for c in ("title", "location", "note") if c in r and (not str(r[c]).strip() or "\n" in str(r[c]))]
        errs += [f"{k} の {c}" for c in ("checkedAt", "updatedAt") if c in r and not real_date(r[c], "9999-12-31")]
    errs += [f"{k} の basis.refs {x}" for k, r in d["facts"].items() for x in r.get("basis", {}).get("refs", []) if x not in d["references"]]
    return errs


def prepare_ledger(ws, f, today):
    """check と apply が同じ条件で移せるかを見る。書き換える前の内容と、移せない理由を返す。"""
    rel = f.relative_to(ws).as_posix()
    if (f / LEDGER).exists():
        return None, f"要判断: {rel} に references.json がもうあるので、references.md と「出典の表」を移していない。中身を references.json に寄せてから、references.md を消し「出典の表」の中身を消す"
    try:
        sec = refs_md.fact_section(f)
        supplements = set()
        root = f.resolve()
        if sec:
            for name in re.findall(r"`([^`]+\.md)`", "\n".join(sec[1][sec[2]:sec[3]])):
                for p in (f / name, f / "build" / name):
                    if p.is_file() and (resolved := p.resolve()).is_relative_to(root):
                        supplements.add(resolved.relative_to(root).as_posix())
                        break
        if supplements:
            return None, f"要判断: {rel} の出典の表は補足の Markdown（{', '.join(sorted(supplements))}）も参照する。数字と根拠を references.json の facts に手で移すまで、台帳と構成案を変えない"
        d, notes = ledger_json(f, today)
    except UnicodeDecodeError as e:
        return None, f"要判断: {rel} の references.md か構成案が UTF-8 で読めないので、移していない（{e}）"
    if errs := ledger_errors(d):
        return None, f"要判断: {rel} の台帳を references.json にすると kumu が読めない形になる（{'・'.join(errs[:5])}）。references.md を直してから apply を回し直す"
    return (sec, d, notes), None


def ledger_plan(ws):
    today = time.strftime("%Y-%m-%d")
    out = []
    for f in ledger_folders(ws):
        _, problem = prepare_ledger(ws, f, today)
        out.append(problem or f"移す: {f.relative_to(ws)}/ の references.md と「出典の表」 → references.json（前のものは .desk/migrate/ に控える）")
    return out


def move_ledgers(ws):
    """2026-12-11: 資料のフォルダの references.md と、構成案の「出典の表」を references.json（kumu の references/v1）にする。前のものは .desk/migrate/ に控え、
    references.md は控えに移し、構成案の「出典の表」は見出しを残して中身を 1 行にする。references.json がもうあるフォルダは変えない（要判断）。何度回してもよい。"""
    out, today = [], time.strftime("%Y-%m-%d")
    folders = ledger_folders(ws)
    if not folders:
        return []
    bk = ws / ".desk" / "migrate" / f"references_md_{time.strftime('%Y%m%d-%H%M%S')}"
    n = 1
    while bk.exists():
        n += 1
        bk = bk.with_name(f"{bk.name.split('_')[0]}_md_{time.strftime('%Y%m%d-%H%M%S')}_{n}")
    done = 0
    for f in folders:
        rel = f.relative_to(ws).as_posix()
        prepared, problem = prepare_ledger(ws, f, today)
        if problem:
            out.append(problem)
            continue
        sec, d, notes = prepared
        (dst := bk / rel).mkdir(parents=True, exist_ok=True)
        (f / LEDGER).write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        if (f / "references.md").is_file():
            shutil.move(f / "references.md", dst / "references.md")
        if sec and sec[0].name != "references.md" and d["facts"]:
            p, lines, a, z = sec
            shutil.copy2(p, dst / p.name)
            p.write_text("\n".join(lines[:a + 1] + ["", MOVED_FACTS, ""] + lines[z:]).rstrip("\n") + "\n", encoding="utf-8")
        done += 1
        out.append(f"移した: {rel} の台帳 → {rel}/references.json（出典 {len(d['references'])} 件・事実 {len(d['facts'])} 件）"
                   + (f"。{'。'.join(notes)}" if notes else ""))
    if done:
        out.insert(0, f"控え: {bk.relative_to(ws)}（前の references.md と、「出典の表」を書き換える前の構成案）")
    return out


def drop_index(ws):
    """2026-12-11: refs.py index が作った references_index.md をやめる（前の出典は references.json を grep で探す）。.desk/migrate/ に控えて消し、
    .desk/index.sha256・index.lock も消す。手で書いた前の形の索引は、先に move_index が分けて作り直したものになる。"""
    p = ws / refs_md.INDEX
    if not (p.is_file() and refs_md.generated(p)):
        return []
    (bk := ws / ".desk" / "migrate").mkdir(parents=True, exist_ok=True)
    keep = bk / f"references_index_{time.strftime('%Y%m%d-%H%M%S')}_generated.md"
    n = 1
    while keep.exists():
        n += 1
        keep = keep.with_name(f"references_index_{time.strftime('%Y%m%d-%H%M%S')}_generated_{n}.md")
    shutil.move(p, keep)
    for x in ("index.sha256", "index.lock"):
        (ws / ".desk" / x).unlink(missing_ok=True)
    return [f"消した: references_index.md（作った索引。もう使わない。前の出典は kumu refs-search <語> Customers Internal Research で探す）。控え: {keep.relative_to(ws)}"]


def move_data(ws):
    """設定を desk.toml に（キーも替える）、記録のフォルダを .desk/ に名前を替える。前の factory.toml は .desk/migrate/ に控える。
    今の名前のものがもうあれば、上書きせずに出す（寄せるのは人が決める）。"""
    out, new = [], ws / ".desk"
    if (old := ws / OLD_DIR).is_dir():
        new.mkdir(exist_ok=True)
        for p in sorted(old.iterdir()):
            if (new / p.name).exists():
                out.append(f"移していない（移す先がもうある。中身を寄せて前のほうを消す）: {p.relative_to(ws)} → {(new / p.name).relative_to(ws)}")
            else:
                p.rename(new / p.name)
        if not any(old.iterdir()):
            old.rmdir()
            out.append(f"移した: {OLD_DIR}/ → .desk/")
    if (src := ws / OLD_CONF).is_file():
        if (dst := ws / "desk.toml").exists():
            out.append(f"移していない（desk.toml がもうある。{OLD_CONF} の値を寄せてから、{OLD_CONF} を消す）: {OLD_CONF}")
        else:
            text = src.read_text(encoding="utf-8")
            for a, b in NAMES:
                text = re.sub(a, b, text)
            dst.write_text(conf_keys(text), encoding="utf-8")
            (new / "migrate").mkdir(parents=True, exist_ok=True)
            src.rename(new / "migrate" / OLD_CONF)
            out.append(f"移した: {OLD_CONF} → desk.toml（[factory] は [desk]、[drive] factory は [drive] desk に。前のものは .desk/migrate/{OLD_CONF} に控えた）")
    gi = ws / ".gitignore"  # 雛形の .gitignore は設定だけを git に入れる。替えないと desk.toml が外れる
    if gi.is_file() and (g := gi.read_text(encoding="utf-8")) != (n := re.sub(r"(?m)^!/factory\.toml$", "!/desk.toml", g)):
        gi.write_text(n, encoding="utf-8")
        out.append(f"書き換えた: .gitignore（!/{OLD_CONF} → !/desk.toml）")
    return out


def to_user(ws):
    """ワークスペースの desk.toml を個人の設定に移し、頭に workspace を足す（全体に入れるとき。頼まれたときだけ回す）。前のものは .desk/migrate/ に控える。
    個人の設定がもうあれば、上書きせずに出す（寄せるのは人が決める）。"""
    src, dst = ws / "desk.toml", desk.user_config()
    if not src.is_file():
        return [f"移していない（{ws} に desk.toml がない。もう {dst} を読んでいる）"]
    if not dst:
        return ["移していない（DESK_CONFIG が空。移すなら DESK_CONFIG を外すか、置くパスにする）"]
    if desk.old(ws):  # 移す前の名前が残っていると、個人の設定から指せない（desk.user が止める）
        return [f"移していない（前の版の {OLD_CONF} が残っている。先に apply で移す）"]
    if dst.exists():
        return [f"移していない（{dst} がもうある。desk.toml の値を寄せてから、desk.toml を .desk/migrate/ に移す）"]
    if up := desk.local(ws.parent):  # 移したあと、中で開くと上の desk.toml が勝つ（init.py --user と同じく作らない）
        return [f"移していない（上の {up[0]} が、{ws} の中では勝つ。中と外で設定が変わるので、{ws} を {up[1]} の外に置いてから回す）"]
    text = desk.with_workspace(src.read_text(encoding="utf-8"), ws)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(text, encoding="utf-8")
    bak = ws / ".desk" / "migrate" / "desk.toml"
    if bak.exists():  # 前に移したときの控えを上書きしない
        bak = bak.with_name(f"desk_{time.strftime('%Y%m%d-%H%M%S')}.toml")
    bak.parent.mkdir(parents=True, exist_ok=True)
    src.rename(bak)
    return [f"移した: desk.toml → {dst}（workspace = {ws}。前のものは {bak.relative_to(ws)} に控えた）"]


def rewrite(text, paths=True, seen=None, ws_map=None, ids=True):
    """前の ID とパスを今のものに。接頭辞だけで決める付け替えは、確かに ID だと言えるとき（ws- で始まる、[ID] と角括弧で囲む、
    台帳の値がまるごと ID）だけにする。前の接頭辞には content・assets・template などのふつうの語があり、memory.md の「assets-100」を替えないため。
    ws_map（ws_plan）は、ワークスペースの ID の付け替えを先に当てる（番号がぶつかったものの付け替えも入る）。seen を渡すと、替えた (前, 今) を足す。"""
    if ws_map:
        def mapped(x):
            if seen is not None and x.group(0) in ws_map:
                seen.add((x.group(0), ws_map[x.group(0)]))
            return ws_map.get(x.group(0), x.group(0))
        text = WS_ANY.sub(mapped, text)
    for pat, m in zip(OLD_IDS, MAPS) if ids else ():
        def new_id(x, ids=m["ids"], pre=m["prefixes"]):
            ws, p, num = x.group(1), x.group(2), x.group(3)
            old, t = x.group(0), x.string
            if not ws and f"{p}-{num}" in ids:
                new = ids[f"{p}-{num}"]
            elif ws or t[x.start() - 1:x.start()] == "[" and t[x.end():x.end() + 1] == "]" or (x.start(), x.end()) == (0, len(t)):
                new = f"{ws or ''}{pre[p]}-{num}"
            else:
                return old
            if seen is not None and new != old:
                seen.add((old, new))
            return new
        text = pat.sub(new_id, text)
    for a, b in PATHS if paths else ():
        text = re.sub(a, b, text)
    if paths:  # 2026-10-31 の替えはプラグインのパスだけ。ワークスペースのパス（rules/・recipes/ の下）は覆ってから当てる（ファイルは動かさない）
        kept, mark = [], "\ue000"
        while mark in text:  # 文にない印にする
            mark += "\ue000"
        text = re.sub(WS_PATH, lambda x: kept.append(x.group(0)) or f"{mark}{len(kept) - 1}{mark}", text)
        text = re.sub(GLOB_31, lambda x: (kept.append(x.group(0)) or f"{mark}{len(kept) - 1}{mark}") if dead_glob(x.group(0)) else x.group(0), text)  # 書き換えると今のどれにも当たらない前の glob は、そのまま残す（old_globs が出し続ける）
        for a, b in RESTRUCTURE:
            text = re.sub(a, b, text)
        text = re.sub(rf"{mark}(\d+){mark}", lambda x: kept[int(x.group(1))], text)
    return text


def rewritten(rel):
    """texts が書き換える形のファイルか（ワークスペースからのパス）。形で決めるので、rules/ から recipes/ へ移す前のパスでも、移したあとのパスでも同じ答え
    （ledger_lines が、変更案の文を変更先のファイルと同じに替えるかを、これで決める。PR #57 のレビュー）。"""
    parts = Path(rel).parts
    return rel in ("AGENTS.md", "CLAUDE.md") or rel.endswith(".md") and parts[:1] in (("rules",), ("recipes",)) or fnmatch.fnmatch(rel, "Customers/*/memory.md")


def texts(ws):
    """ID とパスを書き換える、人と会話が書くファイル（rewritten の形のもの）。"""
    return [p for p in [ws / "AGENTS.md", ws / "CLAUDE.md", *sorted((ws / "rules").rglob("*.md")), *sorted((ws / "recipes").rglob("*.md")),
                        *sorted((ws / "Customers").glob("*/memory.md"))] if p.is_file()]  # recipes/ は 2026-10-29 から。そのあとの名前の替え（source-scout）も届くように


TARGETS = {"file", "to"}  # 台帳の変更先の欄（プラグインへの提案の file、指摘の戻し先の to）。どちらも skills/ からのパス


LIB_VALUE = re.compile(rf"(?:deck-practices/scripts|(?:\.\./)?lib)/({'|'.join(LIB_1102)})\.py|(?:\.\./)?lib/(yomiyasu/(?:scripts/(?:yomiyasu_lint|yomiyasu_diff|markdown_visibility)\.py|references/lists/[.{B}]+\.txt))")  # ledger.py の plugin_path と同じく、lib/<名前>.py も  # 台帳の変更先の値のまるごとが、2026-10-31 に lib/ へ移し、2026-11-02 に持ち主の scripts/ へ移したスクリプト


def lib_target(value, fn=None, rename=True):
    """台帳の変更先の値が、まるごと前の deck-practices/scripts/ の lib/ へ移したスクリプトなら ../lib/<名前>.py（skills/ からのパス）。ほかは rewrite。
    変更案の old・new（ワークスペースの文そのもの）には当てない。当てると、書き換えないワークスペースの文と食い違い、apply・undo が止まる。"""
    value = ledger.renamed_1104(value) if rename else value  # 2026-11-04 より前の道具のスキルの名前（google-*/…。後ろの（）の注や、md・py でないファイルでも）。ledger.py と同じ決まり
    if not (m := LIB_VALUE.fullmatch(value)):
        return (fn or rewrite)(value)
    return f"{LIB_1102[m.group(1)]}/scripts/{m.group(1)}.py" if m.group(1) else f"build-slides/scripts/{m.group(2)}"  # yomiyasu は写したファイルだけ  # skills/ からのパスのまま、持ち主の scripts/ に


VERBATIM = {"quote", "a", "reason"}  # 台帳の、人の言葉をそのまま持つ欄（修正の指示の原文、判断待ちの答え、却下の理由）。書き換えない
KEEP = VERBATIM | {"by"}  # by は書いた者の種類（session・dreaming・import）。ledger.py が値で数えるので、スキルの名前を替えても替えない


def targets_1104(ws, led=None):
    """台帳の戻し先（指摘の to、前の戻し先 prev）の google-*/… のうち、今の build-* に替えるもの（key の形の集まり）と、決められないもの [値]。
    提案の file は、plugin の欄でどちらのものか決まっている（プラグインへの提案は替え、ワークスペースへの提案は、まだないフォルダへのものでも替えない）。
    戻し先はどちらのファイルにもなる（ledger.py の linked）ので、ある提案の file と同じ値なら、その提案に合わせる（ledger.py の reopen は、戻し先と提案の file を文字列で比べる）。
    両方の種類の提案の file と同じ値と、どの提案の file でもない値でワークスペースに同じ名前のフォルダ（google-docs/ など）があるものは、決められないので替えずに知らせる。
    両方の種類の提案にある値は、プラグインへの提案の file も替えない（どの欄も同じ値のままなら、取り下げると戻し先が戻り、知らせも、決めるまで消えない）。
    どの提案の file でもなく、フォルダもなければ、このプラグインのファイルとして替える（PR #61 のレビュー）。返すのは (替える戻し先, 決められない値, 替えない提案の file)。"""
    led = led or ws / ".desk" / "ledger.jsonl"
    recs = [json.loads(x) for x in led.read_text(encoding="utf-8").splitlines() if x.strip()] if led.is_file() else []
    kinds = {}
    for r in recs:
        if r.get("kind") == "proposal" and isinstance(r.get("file"), str):
            kinds.setdefault(ledger.key(r["file"]), set()).add(bool(r.get("plugin")))
    vals = {v for r in recs for v in [r.get("to"), *(r.get("prev") or {}).values()] if isinstance(v, str) and ledger.renamed_1104(v) != v}
    rename, ask = set(), []
    both = {k for k, got in kinds.items() if got == {True, False} and ledger.renamed_1104(k) != k}
    for v in sorted(vals | {r["file"] for r in recs if r.get("kind") == "proposal" and isinstance(r.get("file"), str) and ledger.key(r["file"]) in both}):
        k = ledger.key(v)
        got = kinds.get(k, set())
        if got == {True} or not got and not (ws / v.removeprefix("./").split("/", 1)[0]).is_dir():
            rename.add(k)
        elif got != {False} and v not in ask:
            ask.append(v)
    return rename, ask, both


def ledger_lines(path, fn):
    """台帳の行ごとに、文字列の値を fn で書き換える（JSON の形は変えない。人の言葉の欄 VERBATIM はそのまま）。
    ワークスペースへの変更案の文（old・new）は、その変更先が texts の書き換える形（rewritten）のときだけ書き換える（ファイルと文が同じ替えを受け、ledger.py の apply・undo が文で探せる。
    checks.py などの md でないファイルは書き換えないので、その変更案の文もそのまま。移す前のパスでも同じ答えになるよう、ファイルの一覧でなく形で決める。PR #57 のレビュー）。"""
    ws = path.parent.parent if path.parent.name == ".desk" else path.parent
    rename, _, both = targets_1104(ws, path)  # 2026-11-04 の google-*/… の戻し先で、今の build-* に替えるもの（プラグインへの提案の file はいつも替え、ワークスペースへの提案の file は替えない）
    to = lambda x: lib_target(x, fn, rename=ledger.key(x) in rename)

    def walk(v):
        if isinstance(v, str):  # まるごと前の lib/ のスクリプトの値（route の前後の戻し先 prev・after なども）は、欄によらず skills/ からの今のパスに
            return lib_target(v, fn) if v.startswith("../lib/") and LIB_VALUE.fullmatch(v) else fn(v)  # skills/ からの ../lib/ だけ（lib/x.py はワークスペースのパスでもある）
        if isinstance(v, list):
            return [walk(x) for x in v]
        if isinstance(v, dict):
            return {k: x if k in KEEP else (fn(x) if v.get("plugin") or rewritten(str(v.get("file", "")).removeprefix("./")) else x) if k in ("old", "new") and isinstance(x, str)  # 変更案の文は、変更先のファイルと同じ替えだけ
                    else lib_target(x, fn, rename=ledger.key(x) not in both) if (k == "file" and v.get("plugin") or k == "rule") and isinstance(x, str) else to(x) if k == "to" and isinstance(x, str)
                    else {c: to(y) if isinstance(y, str) else walk(y) for c, y in x.items()} if k == "prev" and isinstance(x, dict)  # 前の戻し先（ledger.py reopen が戻す先）も、to と同じに
                    else walk(x) for k, x in v.items()}
        return v
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        out.append(json.dumps(walk(json.loads(line)), ensure_ascii=False) if line.strip() else line)
    return "\n".join(out) + "\n"


def strings(ws):
    """ID を書き換える文字列: rules/ などの md の本文と、台帳の値（人の言葉の欄 VERBATIM は除く）。"""
    out = [p.read_text(encoding="utf-8") for p in texts(ws)]
    led = ws / ".desk" / "ledger.jsonl"
    if led.is_file():
        ledger_lines(led, lambda v: out.append(v) or v)
    return out


def ws_plan(ws):
    """ワークスペースの ws- の ID の、前 → 今。前に別の接頭辞だったものを 1 つの主題にまとめると番号がぶつかる
    （ws-prompt_doc-001 と ws-prompt_slides-001 がどちらも ws-deck-review-001）ので、あとのものを空いた番号へ移す。
    今の形の ID（付け替えても変わらないもの）は動かさず、その番号も使ったものに数える。定義と台帳に同じ対応を当てるので、履歴は混ざらない。"""
    found = {x for t in strings(ws) for x in WS_ANY.findall(t)}
    target = {x: rewrite(x, paths=False) for x in found}
    taken, out = {x for x in found if target[x] == x}, {}
    for x in sorted(found - taken):
        pre, num = target[x].rsplit("-", 1)
        n = int(num)
        while f"{pre}-{n:03d}" in taken:
            n += 1
        out[x] = f"{pre}-{n:03d}"
        taken.add(out[x])
    return out


def plan(ws):
    """(移すファイル [(前, 今)], 書き換えるファイル [パス], 分け直す上書き [(ファイル, 分けた先)], ワークスペースの ID の対応)。"""
    rules, moves, seen = ws / "rules", [], set()
    for old, new in MOVES:
        src = rules / old
        if src.is_file():
            pairs = [(src, rules / new)]
        elif src.is_dir():
            pairs = [(f, rules / new / f.relative_to(src)) for f in sorted(src.rglob("*")) if f.is_file()]
        else:
            continue
        for f, dst in pairs:
            if f not in seen:  # 上の行で移すと決めたものは、下の行で二度移さない
                seen.add(f)
                moves.append((f, dst))
    led, ws_map = ws / ".desk" / "ledger.jsonl", ws_plan(ws)
    fix = lambda t: rewrite(t, ws_map=ws_map)
    edit = [p for p in texts(ws) if (t := p.read_text(encoding="utf-8")) != fix(t)]
    if led.is_file() and ledger_lines(led, fix) != led.read_text(encoding="utf-8"):
        edit.append(led)
    after = {str(dst.relative_to(rules)) for _, dst in moves}  # 移したあとの rules/ の md
    if rules.is_dir():
        after |= {str(p.relative_to(rules)) for p in rules.rglob("*.md")}
    split = [(k, v) for k, v in SPLIT.items() if k in after]
    return moves, edit, split, ws_map


def relink_files(ws):
    """台帳を合わせる控え: 移行した時点にあった、分け直すファイルへの提案（watch。まだ当てていないものと、文がそのファイルにあった当て済みのもの）と、エージェントが決めた行き先（done: 提案 → {"to": ファイルか "split", "from": 前の変更先}）。
    控えのフォルダ（消してよい）でなく .desk/migrate/ の直下に置く。"""
    d = ws / ".desk" / "migrate"
    load = lambda n, empty: json.loads((d / n).read_text(encoding="utf-8")) if (d / n).is_file() else empty
    return d, load("relink.json", []), load("relink_done.json", {})


def in_split(ws):
    """分け直す上書き（SPLIT）を変更先にする提案のうち、まだ当てていないものと当て済みのもの（却下・取り下げ・戻した・Issue にしたは見ない）。
    プラグインへの提案（plugin。file は skills/ からのパス）は、ワークスペースの上書きを分けても変更先が変わらないので見ない。"""
    if not (ws / ".desk" / "ledger.jsonl").is_file():
        return []
    return [p for p in ledger.state(ws)[1].values()
            if not p.get("plugin") and p["file"].removeprefix("rules/") in SPLIT and p["status"] in ("未適用", "適用済み")]


def relinks(ws):
    """分け直しで、提案の変更先（file）と文の置き場所が合わなくなったもの: [(提案の ID, 前のファイル, 今のファイル, 決められない理由)]。
    文がほかの rules/ の 1 つのファイルにだけあれば、それが今のファイル（理由は None）。決められないもの（今のファイルは None）は、relink で決める。
    file が古いままだと、ledger.py の apply・undo・drift が文を見つけられない。移行した時点になかった提案（そのあとに出したもの、移行していないワークスペースのもの）と、
    決めたもの（relink_done.json）は見ない。"""
    rules = ws / "rules"
    _, watch, done = relink_files(ws)
    md = {str(f.relative_to(ws)): unid(f.read_text(encoding="utf-8")) for f in rules.rglob("*.md")} if rules.is_dir() else {}
    out = []
    for p in in_split(ws):
        f, i = p["file"], p["id"]
        if i in done or i not in watch:
            continue
        if p["status"] == "未適用" and not p["old"].strip():
            out.append((i, f, None, "まだ当てていない足す提案。分け直したので、足す先を決める"))
            continue
        needle = unid(p["new"] if p["status"] == "適用済み" else p["old"]).strip()  # ID を外したあとの文で探す（apply がファイルから外す）
        if not needle or needle in md.get(f, ""):
            continue
        hits = sorted(k for k, t in md.items() if k != f and needle in t)
        if len(hits) == 1:
            out.append((i, f, hits[0], None))
        else:
            out.append((i, f, None, "当てた文が、分けた先にまたがるか、書き直した" if p["status"] == "適用済み" else "置き換える文が、分けた先にまたがるか、書き直した"))
    return out


def set_file(ws, i, f):
    """台帳の提案 i の変更先を f にする（行の形は変えない）。"""
    led = ws / ".desk" / "ledger.jsonl"
    lines = [json.dumps({**r, "file": f}, ensure_ascii=False) if (r := json.loads(x) if x.strip() else {}).get("kind") == "proposal" and r.get("id") == i else x
             for x in led.read_text(encoding="utf-8").splitlines()]
    led.write_text("\n".join(lines) + "\n", encoding="utf-8")


def asks(todo):
    """決められない提案の要判断と、決め方（relink のコマンド）。"""
    out = []
    for i, a, b, why in todo:
        if b:
            continue
        how = (f"足す先を決めて migrate.py relink {i} <rules/ のファイル>（元のままでよければ {a}）" if why.startswith("まだ当てていない足す")
               else f"1 つのファイルにまとまっているなら migrate.py relink {i} <そのファイル>。分けたままにするなら migrate.py relink {i} --split"
                    "（分けたことを残す。この提案は ledger.py undo で戻せなくなり、ledger.py drift には当てた文がないとして出る。報告に書く）" if why.startswith("当てた")
               else f"置き換える文のあるファイルに migrate.py relink {i} <そのファイル>。要らなくなった提案なら ledger.py withdraw {i} --reason 分け直し")
        out.append(f"要判断: 台帳の {i} の変更先 {a}: {why}。{how}")
    return out


def relink(ws):
    """relinks の今のファイルが決まった提案の file を付け替え、決まらない提案を要判断にする。"""
    todo = relinks(ws)
    for i, a, b, _ in todo:
        if b:
            set_file(ws, i, b)
    return [f"台帳を合わせた: {i} の変更先 {a} → {b}" for i, a, b, _ in todo if b] + asks(todo)


def decide(ws, i, target):
    """エージェントが決めた、提案 i の行き先（rules/ のファイルか "split"）を台帳と relink_done.json に残す。"""
    p = ledger.state(ws)[1].get(i) or sys.exit(f"台帳に {i} がない")
    p.get("plugin") and sys.exit(f"{i} はプラグインへの提案。変更先は skills/ の {p['file']} のままで、分け直しの行き先は決めない")
    if target == "--split":
        p["status"] == "適用済み" or sys.exit(f"{i} は {p['status']}。--split は当て済みの提案だけ（まだ当てていないものは、行き先のファイルを渡すか ledger.py withdraw）")
        target = "split"
    else:
        t = (ws / target).resolve()
        t.is_relative_to((ws / "rules").resolve()) and t.suffix == ".md" or sys.exit(f"行き先は rules/ の下の .md: {target}")
        target = str(t.relative_to(ws.resolve()))
        set_file(ws, i, target)
    d, watch, done = relink_files(ws)
    d.mkdir(parents=True, exist_ok=True)  # 前の変更先も残す（台帳の file は書き換えるので）
    (d / "relink_done.json").write_text(json.dumps({**done, i: {"to": target, "from": p["file"]}}, ensure_ascii=False, indent=1), encoding="utf-8")
    return [f"決めた: {i} の行き先 {target}" + ("（分けたことを残した。この提案は undo で戻せない）" if target == "split" else "")]


def old_scripts(ws):
    """書き換えたあとも残る、前の deck-practices/scripts の形 [「<ファイル>:<行>: <パス>」]（フォルダ・glob・cd・「`deck-practices` の `scripts/…`」も。
    どこを指すか分からないので替えない。人が持ち主のスキルの scripts/<名前>.py（desk-feedback/scripts/ledger.py など）か <スキル deck-workflow のフォルダ>/scripts/ に直す）。"""
    pat = re.compile(rf"[^\s'\"()（）「」]*(?<![.{B}])deck-practices(?:/|`? の `?)scripts[^\s'\"()（）「」]*")
    out = []
    for p in texts(ws):
        for n, line in enumerate(rewrite(p.read_text(encoding="utf-8")).splitlines(), 1):
            out += [f"{p.relative_to(ws)}:{n}: {m.group(0).strip('`')}" for m in pat.finditer(re.sub(WS_PATH, " ", line))]  # ワークスペースの rules/・recipes/ の下は替えない約束なので出さない
    return out


GLOB_31 = rf"(?<![.{B}])[{B}]+/[*.{B}]*\*(?:[*./{B}]*[*{B}])?"  # パスの glob（slides-build/visual*.md、vids-voice/*、vids-voice/**/*.py）。文の終わりの . は入れない  # パスの glob（slides-build/visual*.md）


def restructured(text):
    """2026-10-31 の替え（RESTRUCTURE）だけを当てたもの。"""
    for a, b in RESTRUCTURE:
        text = re.sub(a, b, text)
    return text


def dead_glob(g):
    """前の版のファイルに当たり、2026-10-31 の替えを当てると今のどのファイルにも当たらない glob（今のどこを指すか決められない）。"""
    now = [str(f.relative_to(PLUGIN)) for f in PLUGIN.glob("*/*.md")]
    if g.startswith("vids-voice/"):  # 2026-11-02 にフォルダのファイルの名前をみな替えた（SKILL.md → voice.md など）ので、今の build-vids のどれに当てるかは決められない（**/ の glob も）
        return True
    return bool(fnmatch.filter(OLD_LAYOUT_31 + OLD_LAYOUT_1102, g)) and not fnmatch.filter(now, restructured(g))


def old_globs(ws):
    """書き換えたあとも残る、前の版のファイルにしか当たらない glob [「<ファイル>:<行>: <glob>」]（slides-build/visual*.md。今のどのファイルに当てるか決められないので替えない）。"""
    out = []
    for p in texts(ws):  # rewrite は dead_glob を書き換えないので、移す前も後も同じものが出る
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            out += [f"{p.relative_to(ws)}:{n}: {g}" for g in re.findall(GLOB_31, re.sub(WS_PATH, " ", line)) if dead_glob(g)]
    return out


PLUGIN_VALUE = re.compile(r"(\.\./)?(?:skills/)?([a-z][a-z-]*)/([\w./-]+\.(?:md|py|sh|js|json|txt))")  # skills/<スキル>/… の形も（ledger.py の plugin_path が読む）  # 台帳の変更先の値のうち、プラグインのファイルのパスの形（skills/ から）


def unresolved(ws):
    """台帳の変更先（指摘の今の戻し先 to と、当てていないプラグインへの提案の file）のうち、書き換えたあとも今のプラグインにないファイルを指すもの [「台帳の <ID> の <欄>: <値>」]。
    台帳は足していくだけなので、行でなく今の状態（ledger.state。あとの route で替えた戻し先、閉じた提案は見ない）で確かめる。
    形の決まった値だけを今のファイルで確かめる（文の中のパスは、決まった形だけを替え、確かめない。desk-migrate の apply_lines.md の 2026-11-02）。"""
    if not (ws / ".desk" / "ledger.jsonl").is_file():
        return []
    cs, ps, _, _ = ledger.state(ws)
    skills = {p.parent.name for p in PLUGIN.glob("*/SKILL.md")} | {"build-slides"}  # kumu への移行は別の段で扱う
    vals = [(c["id"], "to", c.get("to")) for c in cs.values()] + [(q["id"], "file", q.get("file")) for q in ps.values() if q.get("plugin") and q.get("status") == "未適用"]
    out, rename = [], targets_1104(ws)[0]
    for i, k, v in vals:
        if not isinstance(v, str) or k == "to" and ledger.renamed_1104(v) != v and ledger.key(v) not in rename or not (m := PLUGIN_VALUE.fullmatch(now := lib_target(v))):  # 替えない google-*/… の戻し先は、ワークスペースのものか、stale_asks が知らせる
            continue
        if now == v and m.group(2) != "lib" and m.group(2) not in OLD_SKILLS:  # 移行が触っていない今の形の値（作るファイルへのプラグインへの提案など）は、残りものでない
            continue
        if m.group(2) == "lib" or m.group(2) in OLD_SKILLS or m.group(2) in skills and (m.group(1) or not (PLUGIN / m.group(2) / m.group(3)).is_file()):
            out.append(f"台帳の {i} の {k}: {now}")
    return out


def ledger_asks(ws):
    """台帳の変更先の要判断（check と、書き換える apply が一度だけ出す。台帳はまだないファイルも指すので、書き換えたあとは出し続けない）。"""
    return [f"要判断: {x} は今のプラグインにないファイルを指す。今のどのファイルのことか決めて、台帳の値を直す（2026-11-02）" for x in unresolved(ws)]


def stale_asks(ws):
    """書き換えられずに残る前の参照の要判断（apply は、ほかに移すものがないときも、check もいつも出す。決めるまで消えない）。"""
    return ([f"要判断: {x} は前の版のファイルにしか当たらない glob。今のどのファイルを指すか決めて、手で直す（2026-10-31）" for x in old_globs(ws)]
            + [f"要判断: {x} は lib/ へ移したスクリプトの前のパス。どこからの相対か分からないので替えていない。持ち主のスキルの scripts/ の同じ名前（desk-feedback/scripts/ledger.py など。2026-11-02 に lib/ をやめた）を指すように手で直す（2026-10-31）" for x in old_scripts(ws)]
            + [f"要判断: 台帳の戻し先 {x} は、プラグインのファイル（今の build-*）かワークスペースのファイルか決められないので、替えていない（同じ値の、ワークスペースへの提案とプラグインへの提案がある、"
               "またはワークスペースに同じ名前のフォルダがある。ledger.py は、前の名前のままでもプラグインのファイルを開く）。どちらのことか決めて、ledger.py route で戻し先を直す（2026-11-04）" for x in targets_1104(ws)[1]])


def needs(ws):
    """前の版のまま残っているもの（移すもの・書き換えるもの・要判断）。check が出すものと同じ範囲で、selftest が「移しきった」を確かめるのに使う（desk-init の doctor.py は check を回す）。"""
    moves, edit, _, _ = plan(ws)
    return ([str(a.relative_to(ws)) for a, _ in data_moves(ws)] + [".desk/scout/（desk-crawl の .desk/crawl/ へ）"] * (ws / ".desk" / "scout").is_dir()
            + [f"{refs_md.INDEX}（手で書いた前の形。分けてから消す）"] * (not refs_md.generated(ws / refs_md.INDEX))
            + [f"{refs_md.INDEX}（作った索引。もう使わない）"] * ((ws / refs_md.INDEX).is_file() and refs_md.generated(ws / refs_md.INDEX))
            + [f"{f.relative_to(ws)}/（references.json へ）" for f in ledger_folders(ws)]
            + [f"rules/{f.relative_to(ws / 'rules')}" for f, _ in moves] + [str(p.relative_to(ws)) for p in edit]
            + [f"{p.relative_to(ws)}（frontmatter）" for p, _ in fronts(ws, {f for f, _ in moves})]
            + [f"台帳の {i} の変更先（{a} → {b or '要判断'}）" for i, a, b, _ in relinks(ws)] + id_needs(ws)
            + [f"rules/{s.relative_to(ws / 'rules')}（recipes/ へ）" for s, _ in (recipe_moves(ws) if RECIPES else [])]
            + [f"{x}（前のスクリプトのパス）" for x in old_scripts(ws)] + [f"{x}（前のファイルへの glob）" for x in old_globs(ws)]
            + [f"{x}（今のプラグインにないパス）" for x in unresolved(ws)])


def id_needs(ws):
    """ワークスペースの決まりの ID の残り: 外すファイルと、台帳につなぐ ID と、決められない ID。"""
    ids, new, open_ = ws_ids(ws)
    return ([f"{p.relative_to(ws)}（決まりの ID）" for p, _, _ in strip_plan(ws, ids)] + [f"台帳の {x}（決まりの ID → {f}）" for x, f in sorted(new.items())]
            + [f"台帳の {x}（決まりの ID。要判断）" for x in sorted(open_)])


def fronts(ws, skip=()):
    """frontmatter（description）のない rules/ の .md: [(ファイル, 頭に足す frontmatter か None)]。プラグインのスキルのフォルダの下（前の版の、同じパスへの上書き）なら、
    そのパスを paths にする（出る場面は前と同じ）。ほかと、frontmatter はあるが description のないものは None（何に効くか分からないので、手で書く）。
    README.md と docs-build のテンプレート（templates/ の下）は決まりでない（desk.rules と同じ）。skip はこれから移すファイル（移したあとのパスで見る）。"""
    root = ws / "rules"
    have = {p for p in root.rglob("*.md") if p.is_file() and desk.described(desk.front(p.read_text(encoding="utf-8", errors="ignore")))} if root.is_dir() else set()  # 前の版の決まりのファイル（2026-10-27 の形）
    skills = {p.parent.name for p in PLUGIN.glob("*/SKILL.md")} | OLD_SKILLS
    out = []
    for p in sorted(root.rglob("*.md")) if root.is_dir() else []:
        rel = p.relative_to(root)
        if p in have or p in skip or rel == Path("README.md") or "templates" in rel.parts[:-1] or not p.is_file() or not (text := p.read_text(encoding="utf-8", errors="ignore")).strip():
            continue  # 中身のないファイルは、出すものがない
        plain = len(rel.parts) > 1 and rel.parts[0] in skills and not text.startswith("---")
        now = rewrite(rel.as_posix(), ids=False)  # 今のファイルで書く（2026-10-31・2026-11-02 に動かしたもの。書いたあとの回し直しで、また書き換えない）
        out.append((p, f"---\ndescription: プラグインの {now} への足しと上書き\npaths: [{now}]\n---\n\n" if plain else None))
    return out


def by_hand(ws, items):
    """frontmatter を足せないファイルの要判断。"""
    return [f"要判断: {p.relative_to(ws)} に frontmatter（description）がない。何に効くかを description に、手順に付く足しなら、開いたときに出すプラグインのファイルを paths に書く"
            "（deck-practices/rules.md の「Workspace rules」）" for p, head in items if not head]


def suggest(ws, rel):
    """分けたファイルへの上書きの、項目ごとの移し先の見込み（中で指すプラグインの ID の置き場所から）。行の番号と頭の語で示す（ID はこのあと外す）。"""
    out = []
    for n, line in enumerate((ws / "rules" / rel).read_text(encoding="utf-8").splitlines(), 1):
        if WS_ID.search(line) or re.match(r"\s*[-*] ", line) and PLUGIN_ID.search(line):
            cited = [p.group(0) for p in PLUGIN_ID.finditer(WS_ID.sub("", line)) if p.group(1) in TOPICS]
            to = sorted({str(f.relative_to(PLUGIN)) for c in cited for f in defined(c)})
            why = f"指す決まり（{'・'.join(cited)}）はプラグインにもうない" if cited else "プラグインの決まりを指していない"
            head = re.sub(r"^\s*[-*]\s*", "", WS_ID.sub("", line)).strip()[:20]
            out.append(f"  {n} 行目「{head}」: {'・'.join(to) if to else why + '。中身から決める'}")
    return out


def off_topic(ws):
    """書き換えたあとも、主題の表にない接頭辞の、角括弧なしのプラグインの ID（もっと前の版や手で付けたもの）。台帳は書き換える欄だけを見る（人の言葉の欄の古い ID は、原文のまま残すもの）。
    ワークスペースの ID（ws-）は主題によらず外すので見ない。"""
    found = set()
    for t in strings(ws):
        found |= {x for x in re.findall(rf"(?<![{B}])((?:ws-)?[a-z][\w-]*?)-\d{{3}}(?![{B}])", t)
                  if not x.startswith("ws-") and x not in TOPICS and x not in ("c", "p", "q")}
    return sorted(found)


def ledger_records(ws):
    led = ws / ".desk" / "ledger.jsonl"
    return [json.loads(x) for x in led.read_text(encoding="utf-8").splitlines() if x.strip()] if led.is_file() else []


def ws_ids(ws):
    """ワークスペースの決まりの ID の、ID → ファイルの対応。(すべての対応, 台帳にまだ残していない対応, 決められない ID → 理由)。
    書いてあるファイルが 1 つならそのファイル。どこにも書いていない（消した決まり）が、台帳の今の状態で使われていれば（指摘の今の戻し先、答えていない判断待ち、
    まだ当てていない・Issue にした提案の --replaces と前の戻し先）、その ID を書いた台帳の提案の変更先が 1 つならそこ。前の戻し先やレビューの結果にだけ残る消した決まりの ID は、
    過去の記録としてそのまま読む（つなぎ直さない）。2 つのファイルにあるもの・決められないものは要判断（relink-id で決める。決めるまで、その ID は外さない）。
    前に決めたもの（migrated の記録）はそのまま。"""
    defs = {}
    for p in texts(ws):
        for x in WS_ID.findall(p.read_text(encoding="utf-8")):
            defs.setdefault(x, set()).add(p.relative_to(ws).as_posix())
    recs = ledger_records(ws)
    done = {k: v for r in recs if r.get("kind") == "migrated" for k, v in r["ids"].items()}
    cs, ps, qs, _ = ledger.state(ws) if recs else ({}, {}, {}, [])
    now = [*(c["to"] for c in cs.values()), *(q["rule"] for q in qs.values() if q["status"] == "未回答"),
           *(x for p in ps.values() if p["status"] in ("未適用", "Issue にした") for x in [*p.get("replaces", []), *p.get("prev", {}).values()]),
           *(x for p in ps.values() if p["status"] == "未適用" and not p.get("plugin") for x in WS_ID.findall(p["new"]))]  # まだ当てていない提案が書き入れる ID（当てるときに外す）
    pend = {}  # まだ当てていない提案が書き入れる ID → その変更先（当てると作るファイルでもよい）
    for p in ps.values():
        if p["status"] == "未適用" and not p.get("plugin"):
            for x in WS_ID.findall(p["new"]):
                pend.setdefault(x, set()).add(p["file"])
    used = {x for x in now if WS_FULL.fullmatch(x)}
    made = {}  # ID → その ID を決まりにした・書き入れた台帳の提案の変更先
    for r in recs:
        if r.get("kind") == "proposal" and not r.get("plugin"):
            for x in {*([r["rule"]] if WS_FULL.fullmatch(str(r.get("rule", ""))) else []), *WS_ID.findall(r.get("new", ""))}:
                made.setdefault(x, set()).add(r["file"])
    new, open_ = {}, {}
    for x in sorted((set(defs) | used) - set(done)):
        fs = defs.get(x) or {f for f in made.get(x, ()) if (ws / f).is_file()} or pend.get(x, set())
        if len(fs) == 1:
            new[x] = next(iter(fs))
        else:
            open_[x] = f"{'・'.join(sorted(fs))} の {len(fs)} つのファイルにある" if fs else "どのファイルにも書いていない（消した決まり）"
    return {**done, **new}, new, open_


TAGS = lambda ids: re.compile(r"\[(" + "|".join(map(re.escape, sorted(ids, key=len, reverse=True))) + r")\] ?")  # 外す [ID] と、その後ろの空白 1 つ


def strip_plan(ws, ids):
    """ID を外すファイル: [(ファイル, 今の文, 外したあとの文)]。"""
    if not ids:
        return []
    pat = TAGS(ids)
    return [(p, t, n) for p in texts(ws) if (n := pat.sub("", t := p.read_text(encoding="utf-8"))) != t]


def strip_ids(ws, ids, new):
    """台帳に対応（migrated）を残し、ファイルから ID を外して、ファイルごとに「移行」の版を残す。"""
    out = []
    if new:
        ledger.write(ws, {"kind": "migrated", "ids": new})
        out += [f"台帳をつないだ: {x} → {f}" for x, f in sorted(new.items())]
    for p, t, n in strip_plan(ws, ids):
        p.write_text(n, encoding="utf-8")
        pid = ledger.revise(ws, p.relative_to(ws).as_posix(), t, n, kind="移行")
        out.append(f"決まりの ID を外した: {p.relative_to(ws)}（{len(WS_ID.findall(t)) - len(WS_ID.findall(n))} 個。版 {pid}。戻すなら ledger.py undo {pid}）")
    return out


def hand_edits(ws):
    """移行より前に、当てた提案の文を手で直したファイル（前の ledger.py drift が出したもの）を「手で直した」版にする。その前の文は分からない（base）。
    直された提案を refs に残す（--auto はそのファイルに当てない。desk-dreaming の作り直しは、当てた文のところのいまの言い回しを、ユーザーの直しとして照らす）。
    台帳に版のまだないファイルだけを見る（2 回目からは版がある）。"""
    if not (ws / ".desk" / "ledger.jsonl").is_file():
        return []
    ps, vs = ledger.state(ws)[1], ledger.versions(ws)
    done = sorted((p for p in ps.values() if p["status"] == "適用済み" and not p.get("plugin") and not p.get("full")), key=lambda p: p["seq"])
    gone = {}
    for p in done:
        text = p["new"]
        for q in (q for q in done if q["file"] == p["file"] and q["seq"] > p["seq"] and q["old"]):  # あとで同じファイルに当てた置き換え（前の drift と同じ）
            if text in q["old"]:
                text = None
                break
            text = text.replace(q["old"], q["new"])
        f = p["file"]
        if text and f not in vs and ledger.rule_file(f) and unid(text) not in unid(ledger.read(ws, f)):
            gone.setdefault(f, []).append(p["id"])
    for f, refs in sorted(gone.items()):
        ledger.revise(ws, f, "", ledger.read(ws, f), kind="手で直した", base=True, refs=refs)
    return [f"手で直した版を残した: {f}（移行より前に {'・'.join(refs)} の当てた文を手で直していた。--auto は当てず、作り直しはユーザーの直しとして照らす）" for f, refs in sorted(gone.items())]


def baselines(ws):
    """版のまだない決まりのファイルを「初めの版」にする（移したあと、作る会話の初めの戻し先が、ファイル全体をその指摘の直しとして残さないように）。"""
    if not (ws / ".desk" / "ledger.jsonl").is_file():
        return []
    files = [f for f in ledger.rule_files(ws) if f not in ledger.versions(ws) and rewrite(f) == f]  # 前の名前のまま残ったファイル（移す先がもうあった）は、寄せるまで版にしない
    ledger.drift(ws, quiet=True, record=True, only=set(files))
    return [f"初めの版を残した: {len(files)} ファイル（台帳がこれからの直しを版で追う）"] if files else []


def id_asks(ws, ids, open_):
    """ID を外すときの要判断: 決められない ID と、角括弧なしで ID を指している行。"""
    out = [f"要判断: {x} は、{why}。行き先のファイルを決めて migrate.py relink-id {x} <ファイル>（消した決まりで、つなぐファイルがなければ 戻さない）" for x, why in sorted(open_.items())]
    pat = TAGS(ids) if ids else None
    for p in [*texts(ws), *sorted((ws / "rules").rglob("*.py"))]:
        if p.is_file():
            text = p.read_text(encoding="utf-8")
            for n, line in enumerate((pat.sub("", text) if pat and p.suffix == ".md" else text).splitlines(), 1):  # md の [ID] は外すもの（apply の前の check でも）
                for x in sorted({m for m in WS_ANY.findall(line) if m in ids}):
                    out.append(f"要判断: {p.relative_to(ws)}:{n} が {x} を指している（ID はもうない。{ids[x]} の決まりなので、言葉かパスで指し直す）")
    return out


def changed(p, ws_map):
    """書き換える ID の (前 → 今) を、5 つまで添える（check で、ID でないものを替えていないかを見られるように）。"""
    seen = set()
    if p.suffix == ".jsonl":
        ledger_lines(p, lambda v: rewrite(v, seen=seen, ws_map=ws_map))
    else:
        rewrite(p.read_text(encoding="utf-8"), seen=seen, ws_map=ws_map)
    pairs = [f"{a} → {b}" for a, b in sorted(seen)]
    return f"（{'、'.join(pairs[:5])}{f' ほか {len(pairs) - 5}' if len(pairs) > 5 else ''}）" if pairs else "（パスだけ）"


def doc_imports(text):
    """ドキュメントの点検の import を、今のモジュールに。前の版の lint はスライドとドキュメントの部品を 1 つに持っていたが、
    今のドキュメントの lint（docs.py check）からは、スライドの lint.py は読めない。ドキュメントの部品（gdoc_paras など）は doc_lint にある。"""
    text = re.sub(r"(?m)^(\s*)import lint\b(?! as)", r"\1import doc_lint as lint", text)
    return re.sub(r"(?m)^(\s*)from lint import ", r"\1from doc_lint import ", text)


def defined(rid):
    """プラグインで [rid] を書いてあるファイル。"""
    return [f for f in PLUGIN.rglob("*.md") if f"[{rid}]" in f.read_text(encoding="utf-8")]


MATERIAL = ("deck-writing/content_customer.md", "deck-writing/content_internal.md", "deck-writing/content_explain.md")  # 資料の種類ごとに開くプラグインのファイル（content.md の §1 を 2026-10-24 に分けたもの）
USED = re.compile(r"使う決まり")  # 構成案の「使う決まり」の行（desk.py の USE）
RECIPES = True  # 最後の段（rules/ → recipes/）を回すか。selftest が、前の段の結果を rules/ の中で確かめるときだけ外す
slug = lambda s: re.sub(r"\W+", "_", s.lower()).strip("_") or "recipe"  # レシピのフォルダの名前（小文字と _。和文の名前は残し、組み直しで英語の名前にする）


def recipe_moves(ws):
    """2026-10-29: 前の版の rules/ の下のファイル → recipes/ の下 [(前, 今)]。決まりの .md は recipes/<名前>/RECIPE.md（名前はファイルの名前。
    ほかのフォルダに同じ名前があれば、フォルダの名前もつなぐ）、点検の checks.py は recipes/slide_checks/・doc_checks/、テンプレートは recipes/doc_templates/templates/。
    rules/README.md は移さない（控えに残し、雛形の recipes/README.md を置く）。"""
    root = ws / "rules"
    if not root.is_dir():
        return []
    files = [p for p in sorted(root.rglob("*")) if p.is_file() and not p.name.startswith(".") and "__pycache__" not in p.parts]
    rule = lambda rel: rel.suffix == ".md" and rel != Path("README.md") and "templates" not in rel.parts[:-1]
    short = lambda rel: slug(rel.stem) if slug(rel.stem) not in ("skill", "readme", "templates", "checks") else slug("_".join(rel.with_suffix("").parts))  # よくある名前と、資源のフォルダの名前は、フォルダの名前もつなぐ
    count = Counter(short(p.relative_to(root)) for p in files if rule(p.relative_to(root)))
    out, used = [], {d.name for d in (ws / "recipes").iterdir()} if (ws / "recipes").is_dir() else set()  # 今ある recipes/ の名前とも重ねない（手で作ったレシピ・途中まで移したもの）
    for p in files:
        rel = p.relative_to(root)
        if rel == Path("README.md"):
            continue
        if "templates" in rel.parts[:-1]:
            dst = Path("doc_templates", *rel.parts[rel.parts.index("templates"):])
        elif p.name == "checks.py" and len(rel.parts) == 2:
            dst = Path({"slides-build": "slide_checks", "docs-build": "doc_checks"}.get(rel.parts[0], f"{slug(rel.parts[0])}_checks"), "checks.py")
        elif rule(rel):
            name = short(rel) if count[short(rel)] == 1 else slug("_".join(rel.with_suffix("").parts))
            while name in used:  # つないだ名前がほかの名前と重なっても、1 つのレシピに 2 つを移さない
                name += "_2"
            used.add(name)
            dst = Path(name, "RECIPE.md")
        else:
            dst = rel  # 決まりでないファイル（画像など）は同じパスに。要るレシピのフォルダへは人が移す
        out.append((p, ws / "recipes" / dst))
    return out


def recipe_front(text):
    """前の版の frontmatter（paths）を今の形に。paths の行（続きの「  - 」の行も）を消し、当たるプラグインのファイルの作業（desk.triggers）から step を書く。
    paths のなかったものは per_material: true。frontmatter のないもの・description のないものは、そのまま（desk-init の doctor.py が知らせる）。"""
    meta = desk.front(text)
    if not desk.described(meta) or "step" in meta or "per_material" in meta:
        return text
    lines = text.split("\n")
    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    head, drop = [], False
    for x in lines[1:end]:
        if re.match(r"paths\s*:", x):
            drop = True
            continue
        if drop and (x[:1] in (" ", "\t") or x.lstrip().startswith("- ")):
            continue
        drop = False
        head.append(x)
    olds = desk.listed(meta, "paths")
    globs = [rewrite(g) for g in olds]  # 前の版のプラグインのパス（deck-practices/start.md など）を今のパスにしてから当てる
    if not globs or all(g in MATERIAL for g in globs):  # 資料の種類ごとのファイルへの足しは、その種類の資料でしか開かれなかった。資料ごとに選ぶ
        head.append("per_material: true")
    else:
        plugin = [str(f.relative_to(PLUGIN)) for f in PLUGIN.glob("*/**/*.md")]
        before = {f: {f, *(o for o in OLD_LAYOUT_31 + OLD_LAYOUT_1102 if rewrite(o, ids=False) == f)} for f in plugin}  # 2026-10-31 の前に実際にあった名前でも当てる（glob は今のパスに書き換えられない: slides-build/visual*.md）
        hit = [desk.triggers(f) for f in plugin if any(fnmatch.fnmatchcase(f, g) or any(fnmatch.fnmatchcase(x, o) for x in before[f]) for g, o in zip(globs, olds))]
        step = next((s for s in desk.STEPS if hit and all(s in h for h in hit)), None)
        head += [f"step: {step}"] if step else []
    return "\n".join(["---", *head, *lines[end:]])


def recipe_texts(ws):
    """前のパスを書き換えるファイル: AGENTS.md・CLAUDE.md・.gitignore・顧客の memory.md・構成案（「使う決まり」）。レシピは移したあとに別に見る。"""
    fs = [ws / "AGENTS.md", ws / "CLAUDE.md", ws / ".gitignore", *sorted((ws / "Customers").glob("*/memory.md"))]
    fs += [p for d in ("Customers", "Internal") for p in sorted((ws / d).rglob("構成案*.md"))]
    return [p for p in fs if p.is_file()]


def to_recipes(ws, backup):
    """rules/ を recipes/ にする（recipe_moves）。先に、台帳の外の直しを「手で直した」版にしてから、台帳と本文の前のパスを書き換え、
    書き換えた決まりのファイルには「移行」の版を残す（台帳に版のないものは、あとの baselines が「初めの版」にする）。"""
    moves = recipe_moves(ws)
    if not moves and not (ws / "rules").is_dir():
        return []
    led = ws / ".desk" / "ledger.jsonl"
    if led.is_file():
        ledger.drift(ws, quiet=True, record=True)  # 書き換えの前の直しを、ユーザーの直しとして残す（移行の版に混ぜない）
    fixed = [("rules/slides-build/checks.py", "recipes/slide_checks/checks.py"), ("rules/docs-build/checks.py", "recipes/doc_checks/checks.py"),
             ("rules/docs-build/templates/", "recipes/doc_templates/templates/"), ("rules/<名前>.md", "recipes/<名前>/RECIPE.md"), ("rules/README.md", "recipes/README.md")]  # 雛形の文が指す置き場所（ファイルがなくても、本文の文を今の置き場所に）
    pairs = sorted({**dict(fixed), **{f"rules/{s.relative_to(ws / 'rules').as_posix()}": f"recipes/{d.relative_to(ws / 'recipes').as_posix()}" for s, d in moves if not d.exists()}}.items(), key=lambda x: -len(x[0]))  # 移さないもの（先がもうある）の前のパスは、ほかのファイルを指すように書き換えない
    def swap_all(v):
        for a, b in pairs:
            v = re.sub(rf"(?<![\w.-]){re.escape(a)}" + ("" if a.endswith("/") else r"(?![\w./-])"), b, v)
        return v
    out, before = [], {}
    for p in [*recipe_texts(ws), *(ws / ".desk" / "harness").glob("*.json")]:
        before[p] = p.read_text(encoding="utf-8", errors="surrogateescape")  # 壊れたバイトのある構成案も、そのバイトのまま書き戻す
        dst = backup / p.relative_to(ws)
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst)
    for src, dst in moves:
        if dst.exists():
            out.append(f"移していない（移す先がもうある。中身を寄せて前のほうを消す）: {src.relative_to(ws)} → {dst.relative_to(ws)}")
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        old = src.read_text(encoding="utf-8") if dst.name == "RECIPE.md" else None
        src.rename(dst)
        if old is not None:
            before[dst] = old
            dst.write_text(swap_all(recipe_front(old)), encoding="utf-8")
        out.append(f"移した: {src.relative_to(ws)} → {dst.relative_to(ws)}")
        if not (dst.name in (desk.RECIPE, "checks.py") or "templates" in dst.relative_to(ws / "recipes").parts):  # 画像などは、どのレシピのフォルダにも入っていない
            out.append(f"要判断: {dst.relative_to(ws)} はレシピのフォルダの外にある。使うレシピのフォルダへ移し、RECIPE.md の中のパスを直す")
    if (readme := ws / "rules" / "README.md").is_file():
        readme.unlink()  # 控えにある。雛形の今の README を置く
        out.append("消した: rules/README.md（控えに残した。recipes/README.md は desk-init の雛形）")
    if not (ws / "recipes" / "README.md").exists() and (ws / "recipes").is_dir():
        shutil.copy2(HERE.parent / "templates" / "recipes" / "README.md", ws / "recipes" / "README.md")  # desk-init の雛形の写し
    for d in sorted((p for p in [ws / "rules", *(ws / "rules").rglob("*")] if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        if not any(d.iterdir()):
            d.rmdir()
    if led.is_file() and (n := ledger_lines(led, swap_all)) != led.read_text(encoding="utf-8"):
        led.write_text(n, encoding="utf-8")
        out.append(f"書き換えた: {led.relative_to(ws)}（前の rules/ のパス）")
    for p in [*recipe_texts(ws), *(ws / ".desk" / "harness").glob("*.json")]:
        t = before[p]
        n = "".join(swap_all(x) if USED.search(x) else x for x in t.splitlines(keepends=True)) if p.name.startswith("構成案") else swap_all(t)  # 構成案は「使う決まり」の行だけ（desk.py recipes が読む。ほかは過去の記録のまま）
        if p.name in ("AGENTS.md", "CLAUDE.md", ".gitignore"):  # ワークスペースのフォルダとしての rules/ も（雛形の「rules/ の決まりのファイル」・!/rules/）
            n = re.sub(r"(?<![\w./-])rules/(?![\w.<-])", "recipes/", n).replace("!/rules/", "!/recipes/")  # パスの続くもの（rules/<…>・rules/x.md）は、移したものと雛形の置き場所だけ（pairs）。ほかは下で知らせる
        if n != t:
            p.write_text(n, encoding="utf-8", errors="surrogateescape")
            out.append(f"書き換えた: {p.relative_to(ws)}（前の rules/ のパス）")
    for p in (ws / "AGENTS.md", ws / "CLAUDE.md"):  # 書き換えられなかった前のパス（どこへ移ったか分からない）は、推し量って書き換えずに知らせる
        left = [x.strip()[:80] for x in (p.read_text(encoding="utf-8", errors="replace").splitlines() if p.is_file() else []) if re.search(r"(?<![\w./-])rules/", x)]
        if left:
            out.append(f"要判断: {p.name} に前の rules/ のパスが残っている（{' / '.join(left[:3])}{f' ほか {len(left) - 3} 行' if len(left) > 3 else ''}）。今のレシピのパスに直す")
    vs = ledger.versions(ws) if led.is_file() else {}
    for p, t in before.items():  # 書き換えた決まりのファイルの版（パスは今のもの）
        rel = p.relative_to(ws).as_posix()
        if ledger.rule_file(rel) and rel in vs and p.is_file() and (n := p.read_text(encoding="utf-8")) != vs[rel][-1][3]:
            ledger.revise(ws, rel, vs[rel][-1][3], n, kind="移行")
    if (ws / "rules").exists():
        out.append(f"要判断: rules/ に移せなかったものが残っている（{'・'.join(str(x.relative_to(ws)) for x in sorted((ws / 'rules').rglob('*')) if x.is_file())[:300]}）。中身を recipes/ のレシピに寄せてから消す")
    out.append("要判断: レシピは前のファイルを 1 つずつフォルダにしただけ。目的ごとにまとめ直す（desk-recipes の SKILL.md の §5）。step は paths から決めたので、合っているかを見る")
    return out


def apply(ws):
    dangling = ledger_asks(ws)  # 台帳を書き換える前に（書き換えたあとは、今の形の値と見分けられない）
    data = move_data(ws) + move_scout(ws) + move_index(ws) + move_ledgers(ws) + drop_index(ws)  # 台帳の移しは、前の索引を分けたあとに（前の形の台帳を読む）。 台帳（.desk/ledger.jsonl）を書き換える前に、名前を今の版にする
    moves, edit, split, ws_map = plan(ws)
    # 前の名前で整理を回していた。移すもの（rules/dreaming/ のファイルか、前の名前の残る本文）があるときだけ。前の名前が何も残らなければ、登録し直したあとと見分けられない
    old_run = (ws / ".desk" / "dreaming").is_dir() and (any(src.is_relative_to(ws / "rules" / "dreaming") for src, _ in moves) or any(DREAMING.search(t) for t in strings(ws)))
    heads = fronts(ws)  # 移すものがあれば、移したあとで見直す
    ids, new, open_ = ws_ids(ws)  # 書き換えるものがなければ、今の形の ID のまま
    if not moves and not edit and not any(h for _, h in heads) and not new and not strip_plan(ws, ids) and not (RECIPES and (ws / "rules").is_dir()):
        return data + relink(ws) + by_hand(ws, heads) + id_asks(ws, ids, open_) + stale_asks(ws) + dangling or ["移すものはない（今の版）"]
    backup = ws / ".desk" / "migrate" / time.strftime("%Y%m%d-%H%M%S")
    n = 1
    while backup.exists():  # 同じ秒に回し直しても、前の控え（前の版の中身）を上書きしない
        n += 1
        backup = backup.with_name(f"{backup.name.split('_')[0]}_{n}")
    for p in [ws / "AGENTS.md", ws / "CLAUDE.md", ws / "rules", ws / "recipes", ws / ".desk" / "ledger.jsonl", *sorted((ws / "Customers").glob("*/memory.md"))]:
        if p.exists():
            dst = backup / p.relative_to(ws)
            dst.parent.mkdir(parents=True, exist_ok=True)
            (shutil.copytree if p.is_dir() else shutil.copy2)(p, dst)
    out = [*data, f"控え: {backup}"]
    for src, dst in moves:
        if dst.exists():
            out.append(f"移していない（移す先がもうある。中身を寄せて前のほうを消す）: {src} → {dst}")
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        src.rename(dst)
        out.append(f"移した: {src.relative_to(ws)} → {dst.relative_to(ws)}")
    for old, _ in MOVES:  # 空になったフォルダを、深いほうから消す
        d = ws / "rules" / old
        if not d.is_dir():
            continue
        for x in sorted((p for p in [d, *d.rglob("*")] if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
            if not any(x.iterdir()):
                x.rmdir()
    checks, doc_checks = ws / "rules" / "slides-build" / "checks.py", ws / "rules" / "docs-build" / "checks.py"
    if checks.is_file() and "def doc(" in checks.read_text(encoding="utf-8") and not doc_checks.exists():  # ドキュメントの点検は docs-build が読む
        doc_checks.parent.mkdir(parents=True, exist_ok=True)
        doc_checks.write_text(doc_imports(checks.read_text(encoding="utf-8")), encoding="utf-8")
        out.append(f"写した: {checks.relative_to(ws)} → {doc_checks.relative_to(ws)}（ドキュメントの lint は doc() をこちらから読む。"
                   "こちらの import lint は import doc_lint as lint にした。それぞれ使わない関数は消してよい）")
    for p in texts(ws):
        t = p.read_text(encoding="utf-8")
        if (n := rewrite(t, ws_map=ws_map)) != t:
            p.write_text(n, encoding="utf-8")
            out.append(f"書き換えた: {p.relative_to(ws)}")
    led = ws / ".desk" / "ledger.jsonl"
    if led.is_file() and (n := ledger_lines(led, lambda v: rewrite(v, ws_map=ws_map))) != led.read_text(encoding="utf-8"):
        led.write_text(n, encoding="utf-8")
        out.append(f"書き換えた: {led.relative_to(ws)}")
    out += [f"番号を替えた（前の別々の決まりが同じ ID になるため）: {a} → {b}" for a, b in sorted(ws_map.items()) if b != rewrite(a, paths=False)]
    heads = fronts(ws)
    for p, head in heads:  # 移したあとのパスで、前の版の同じパスへの上書きに frontmatter を足す
        if head:
            p.write_text(head + p.read_text(encoding="utf-8"), encoding="utf-8")
            out.append(f"frontmatter を足した: {p.relative_to(ws)}（paths は、前に上書きしていたファイルの今のパス。description は、何に効くかが分かるように直してよい）")
    out += by_hand(ws, heads)
    for rel, where in plan(ws)[2] if (moves or edit) and not RECIPES else []:  # 分けた件は、前の版から移すときだけ（frontmatter を足すだけのときは、もう分けてある。check と同じ）。recipes/ に移すなら、レシピは作業ごとに出るので、どのファイルへの足しかは要らない
        out += [f"要判断: rules/{rel} は、プラグインで {rewrite(where)} に分けた。決まりごとに、足しているプラグインの節のファイルを frontmatter の paths に足す"
                "（決まりを、そのファイルを paths に持つファイルへ移してもよい。ID はそのまま）"] + suggest(ws, rel)
    d = relink_files(ws)[0]  # 初めて移行した時点にある提案だけを見張る（そのあとに出した提案は今の版のもの。回し直しても足さない）
    if not (d / "relink.json").is_file():  # 当て済みは、いま文がそのファイルにあるもの（移行の前から文のないものは、drift の受け持ち）
        now = {p["id"] for p in in_split(ws) if p["status"] == "未適用" or p["new"].strip() and (ws / p["file"]).is_file() and p["new"].strip() in (ws / p["file"]).read_text(encoding="utf-8")}
        (d / "relink.json").write_text(json.dumps(sorted(now)), encoding="utf-8")
    out += [] if RECIPES else asks(relinks(ws))  # recipes/ に移すと、分けたファイルの提案は、前の文を丸ごと持つレシピについていく（決めることがない）
    ids, new, open_ = ws_ids(ws)  # 2026-10-27: ワークスペースの決まりの ID を外す（ほかの書き換えのあとの、今の形の ID で）
    out += hand_edits(ws) + strip_ids(ws, ids, new) + baselines(ws) + id_asks(ws, ids, open_)
    out += stale_asks(ws) + dangling
    if off := off_topic(ws):  # 一度だけの知らせ（ID と言い切れないので、決めるものではない。顧客の品番のような語にも当たる）
        out.append(f"要判断: 角括弧なしで書いた、もうプラグインにない前の ID がある（{'・'.join(off)}）。ids_*.json の prefixes で今の主題を見て、"
                   "その文を直すか、要らなければ消す（ID だと言い切れないので、ここでは替えない）")
    if RECIPES and ws_ids(ws)[2]:  # 決められない ID は rules/ のファイルで探す（relink-id）。決めるまで移さない
        out.append("要判断: rules/ から recipes/ への移しは、上の ID の行き先を決めてから（relink-id のあと、apply を回し直す）")
    elif RECIPES:  # 2026-10-29: 最後に rules/ を recipes/ に（前の段は rules/ の中で済ませる）
        out += to_recipes(ws, backup) + baselines(ws)
    if old_run:  # 登録はワークスペースの外（アプリ・launchd・cron）にあり、ここからは直せない
        out.append("要判断: 定期の整理を前の名前（dreaming）で登録していれば、前の登録を消して登録し直す（desk-dreaming の SKILL.md を開いてから、その schedule.md の頭。"
                   "前の登録のままだと、run.sh が見つからないか前のスキルを呼んで止まり、報告も出ない）")
    return out


def relink_id(ws, x, to):
    """ID を外すときに決められなかった ws- の ID の行き先（ワークスペースの決まりのファイルか 戻さない）を台帳に残し、その ID をファイルから外す。"""
    WS_FULL.fullmatch(x) or sys.exit(f"ワークスペースの決まりの ID（ws-<主題>-<3 桁>）を渡す: {x}")
    ids, _, open_ = ws_ids(ws)
    x in ids and sys.exit(f"{x} はもう {ids[x]} につないである")
    x in open_ or sys.exit(f"{x} は、決められない ID でない（migrate.py check で見る）")
    if to != "戻さない":
        f = (ws / to).resolve()
        f.is_file() and f.is_relative_to(ws.resolve()) and ledger.rule_file(rel := f.relative_to(ws.resolve()).as_posix()) or sys.exit(f"行き先はワークスペースの決まりのファイル（recipes/<名前>/RECIPE.md・Customers/<顧客>/memory.md）か 戻さない: {to}")
        to = rel
    return hand_edits(ws) + strip_ids(ws, {**ids, x: to}, {x: to}) + baselines(ws) + id_asks(ws, {**ids, x: to}, {k: v for k, v in open_.items() if k != x})  # 初めの apply が、決められない ID だけで止まったときも版を残す



KUMU_RESTRUCTURE = {
    "build-slides/SKILL.md": "kumu-slides/SKILL.md",
    **{f"build-slides/{old}.md": f"kumu-slides/references/{new}.md" for old, new in {
        "pages": "authoring", "diagrams": "components", "commands": "authoring", "images": "authoring", "lint": "lint",
        "themes": "themes", "template": "theme-from-deck", "template_create": "theme-from-deck", "template_fonts": "themes", "template_dark": "themes",
        "api": "google-slides", "legacy": "google-slides"}.items()},
    **{f"build-slides/scripts/{name}": f"{owner}/scripts/{name}" for name, owner in desk.SHARED.items() if owner != "desk-init"},
}


def kumu_rewrite(text):
    """スキルの資料への参照だけを替える。ワークスペースのパスと廃止したコマンドは勝手に替えない。"""
    def outside(value):
        for old, new in sorted(KUMU_RESTRUCTURE.items(), key=lambda x: -len(x[0])):
            value = re.sub(rf"(?<![A-Za-z0-9_.-]){re.escape(old)}(?![A-Za-z0-9_./-])", new, value)
        return re.sub(r"(?<![A-Za-z0-9_/-])build-slides(?![A-Za-z0-9_/-])", "kumu-slides", value)
    out, start = [], 0
    for m in re.finditer(WS_PATH, text):
        out += [outside(text[start:m.start()]), m[0]]
        start = m.end()
    return "".join(out) + outside(text[start:])


def kumu_migrate(ws, apply=False):
    """本文の参照を移す。設定・テーマ・台帳の履歴・資料の原稿には触らない。"""
    files = [p for p in texts(ws) if p.suffix == ".md"]
    edits = [(p, text, kumu_rewrite(text)) for p in files if (text := p.read_text(encoding="utf-8")) != kumu_rewrite(text)]
    out = [f"{'書き換える' if not apply else '書き換えた'}: {p.relative_to(ws)}" for p, _, _ in edits]
    if apply and edits:
        backup = Path(tempfile.mkdtemp(prefix="kumu-", dir=_kumu_backup_root(ws)))
        for p, before, after in edits:
            saved = backup / p.relative_to(ws)
            saved.parent.mkdir(parents=True, exist_ok=True)
            saved.write_text(before, encoding="utf-8")
            p.write_text(after, encoding="utf-8")
        out.insert(0, f"控え: {backup}")
    out += ["テーマと brand の値は desk-migrate の Kumu migration に従って試しのテーマに移す。元の設定は残す。",
            "build_slides.py・check_slides.py・pages.py のコマンド、前の JSON と台帳の戻し先は人が判断する。名前だけの置き換えでは動かない。"]
    return out


def _kumu_backup_root(ws):
    root = ws / ".desk" / "migrate"
    root.mkdir(parents=True, exist_ok=True)
    return root


def selftest_kumu():
    assert kumu_rewrite("build-slides/pages.md") == "kumu-slides/references/authoring.md"
    assert kumu_rewrite("build-slides/scripts/gapi.py") == "build-docs/scripts/gapi.py"
    assert kumu_rewrite("rules/build-slides/pages.md") == "rules/build-slides/pages.md"
    assert kumu_rewrite("build_slides.py build") == "build_slides.py build"
    with tempfile.TemporaryDirectory() as d:
        ws = Path(d)
        (ws / "recipes" / "example").mkdir(parents=True)
        recipe = ws / "recipes" / "example" / "RECIPE.md"
        before = "---\ndescription: x\n---\nbuild-slides/pages.md\n"
        recipe.write_text(before)
        assert any("書き換える" in x for x in kumu_migrate(ws)) and recipe.read_text() == before
        kumu_migrate(ws, apply=True)
        assert recipe.read_text() == kumu_rewrite(before)
        assert next((ws / ".desk/migrate").glob("kumu-*/recipes/example/RECIPE.md")).read_text() == before
        assert not any("書き換える" in x for x in kumu_migrate(ws))


def selftest():
    selftest_kumu()
    global RECIPES
    RECIPES = False  # 前の段（2026-10-24〜27）は、rules/ の中の結果で確かめる。最後の段は selftest_recipes
    renamed = "build-slides/scripts/build_slides.py build-slides/scripts/check_slides.py"
    assert rewrite("build-slides/scripts/slides.py build-slides/scripts/gslides.py") == renamed
    assert rewrite(renamed) == renamed and rewrite("scripts/slides.py my-build-slides/scripts/gslides.py") == "scripts/slides.py my-build-slides/scripts/gslides.py"
    ok = "/desk-tools:google-docs・$desk-tools:google-slides・<google-vids folder>/voice.md・<スキル google-docs のフォルダ>/scripts・slides-build/lint.md"
    assert rewrite(ok) == ok.replace("google-", "build-").replace("slides-build", "build-slides"), rewrite(ok)  # 2026-11-04。名前の形でこのプラグインのものと決まるもの
    keep = ("Docs は google-docs スキル（fe-google-tools）で読む・fe-google-tools の `google-docs`・/skill:google-vids・fe-google-tools:google-slides → pages・`google-slides` → pages・"
            "google-slides/pages.mdを読む・`google-slides` の `pages.md`・~/.claude/plugins/cache/fe/skills/google-slides/SKILL.md・cache/fe-google-tools/skills/google-docs/scripts/・"
            "google-slides/template**.md・recipes/google-slides/a.md・my-google-docs")
    assert rewrite(keep) == keep and rewrite(rewrite(ok)) == rewrite(ok)  # ほかのパッケージかもしれないものは替えない（何度回しても同じ。glob を開かないので、3.11 で ** の形でも落ちない）
    assert rewrite("desk-doctor で確かめる・<plugin>/skills/desk-doctor/SKILL.md・`desk-doctor`・<desk-doctor folder>/scripts/doctor.py・desk-doctor-001・my-desk-doctor・rules/desk-doctor/a.md") == \
        "desk-init で確かめる・<plugin>/skills/desk-init/doctor.md・`desk-init`・<desk-init folder>/scripts/doctor.py・desk-doctor-001・my-desk-doctor・rules/desk-doctor/a.md"  # 2026-11-05。決まりの ID・ほかの語・前の rules/ は替えない
    assert lib_target("google-slides/pages.md") == "build-slides/pages.md" == lib_target("slides-build/pages.md") and lib_target("skills/google-docs/SKILL.md") == "skills/build-docs/SKILL.md"
    assert lib_target("../lib/gapi.py") == "build-docs/scripts/gapi.py" and lib_target("google-docs スキル") == "google-docs スキル"  # 台帳の変更先は、パスのときだけ
    assert lib_target("google-slides/pages.md（§3）") == "build-slides/pages.md（§3）" and lib_target("google-slides/assets/gcp/x.png") == "build-slides/assets/gcp/x.png"
    with tempfile.TemporaryDirectory() as tmp:  # 台帳の前の戻し先（prev）も、変更先と同じに替える（ledger.py reopen が戻す先）
        led = Path(tmp) / "ledger.jsonl"
        led.write_text('{"kind":"correction","id":"c-1","to":"google-slides/SKILL.md"}\n{"kind":"withdrawn","ref":"P1","prev":{"c-1":"google-slides/SKILL.md"},"why":"google-slides スキル"}\n'
                       '{"kind":"proposal","id":"P2","file":"google-docs/memo.md","old":"a","new":"b"}\n{"kind":"proposal","id":"P3","plugin":true,"file":"google-docs/api.md","old":"","new":"x"}\n'
                       '{"kind":"proposal","id":"P4","file":"google-docs/api.md","old":"a","new":"b"}\n')
        got = [json.loads(x) for x in ledger_lines(led, rewrite).splitlines()]
        assert got[0]["to"] == got[1]["prev"]["c-1"] == "build-slides/SKILL.md" and got[1]["why"] == "google-slides スキル", got
        assert got[2]["file"] == "google-docs/memo.md" and got[3]["file"] == got[4]["file"] == "google-docs/api.md", got  # ワークスペースへの提案は、まだないフォルダへのものでも替えない。同じ値の両方の種類の提案は、どちらも替えない
    with tempfile.TemporaryDirectory() as tmp:  # 戻し先は、同じ値の提案の種類に合わせる（取り消すと前の戻し先に戻る）。決められないものは替えずに知らせる（PR #61 のレビュー）
        ws = Path(tmp).resolve()
        (ws / "desk.toml").write_text("")
        (ws / "google-docs").mkdir()
        (ws / "google-docs" / "memo.md").write_text("after")
        (ws / ".desk").mkdir()
        led = ws / ".desk" / "ledger.jsonl"
        led.write_text('{"ts":"2026-11-03T00:00:00Z","kind":"correction","id":"c-0001","to":"未","quote":"q"}\n'
                       '{"ts":"2026-11-03T00:00:01Z","kind":"proposal","id":"P0001","file":"google-docs/memo.md","old":"before","new":"after","rule":"","src":["c-0001"]}\n'
                       '{"ts":"2026-11-03T00:00:02Z","kind":"applied","ref":"P0001","prev":{"c-0001":"未"}}\n'
                       '{"ts":"2026-11-03T00:00:03Z","kind":"route","ref":"c-0001","to":"google-docs/memo.md","via":"P0001"}\n'
                       '{"ts":"2026-11-03T00:00:04Z","kind":"correction","id":"c-0002","to":"google-slides/gone.md","quote":"q"}\n'
                       '{"ts":"2026-11-03T00:00:05Z","kind":"correction","id":"c-0003","to":"未","quote":"q"}\n'
                       '{"ts":"2026-11-03T00:00:06Z","kind":"proposal","id":"P0002","plugin":true,"file":"google-docs/api.md","old":"","new":"x","rule":"","src":["c-0003"]}\n'
                       '{"ts":"2026-11-03T00:00:07Z","kind":"sent","ref":"P0002","prev":{"c-0003":"未"}}\n'
                       '{"ts":"2026-11-03T00:00:08Z","kind":"route","ref":"c-0003","to":"google-docs/api.md","via":"P0002"}\n'
                       '{"ts":"2026-11-03T00:00:09Z","kind":"correction","id":"c-0004","to":"google-docs/notes.md","quote":"q"}\n'  # どの提案の file でもなく、google-docs/ がある
                       '{"ts":"2026-11-03T00:00:10Z","kind":"proposal","id":"P0003","file":"google-vids/new.md","old":"","new":"x","rule":""}\n'  # まだないフォルダへのワークスペースの提案
                       '{"ts":"2026-11-03T00:00:11Z","kind":"proposal","id":"P0004","file":"google-docs/lint.md","old":"","new":"x","rule":""}\n'
                       '{"ts":"2026-11-03T00:00:12Z","kind":"proposal","id":"P0005","plugin":true,"file":"google-docs/lint.md","old":"","new":"x","rule":""}\n'
                       '{"ts":"2026-11-03T00:00:13Z","kind":"correction","id":"c-0005","to":"google-docs/lint.md","quote":"q"}\n')  # 同じ値の、両方の種類の提案がある
        assert [x.split(": ")[0] for x in unresolved(ws)] == ["台帳の c-0002 の to"] and [x.split(" は、")[0] for x in stale_asks(ws)] == ["要判断: 台帳の戻し先 google-docs/lint.md", "要判断: 台帳の戻し先 google-docs/notes.md"], (unresolved(ws), stale_asks(ws))
        led.write_text(ledger_lines(led, rewrite))
        cs, ps, _, _ = ledger.state(ws)
        assert cs["c-0001"]["to"] == ps["P0001"]["file"] == "google-docs/memo.md" and cs["c-0002"]["to"] == "build-slides/gone.md", (cs, ps)
        assert cs["c-0003"]["to"] == ps["P0002"]["file"] == "build-docs/api.md" and ps["P0003"]["file"] == "google-vids/new.md", (cs, ps)  # google-docs/ があっても、プラグインへの提案からつないだ戻し先は替える
        assert cs["c-0004"]["to"] == "google-docs/notes.md" and cs["c-0005"]["to"] == ps["P0004"]["file"] == ps["P0005"]["file"] == "google-docs/lint.md", (cs, ps)  # 両方の種類にある値は、どの欄も替えない
        assert [x.split(" は、")[0] for x in stale_asks(ws)] == ["要判断: 台帳の戻し先 google-docs/lint.md", "要判断: 台帳の戻し先 google-docs/notes.md"], (unresolved(ws), stale_asks(ws)) and unresolved(ws) == []  # 移したあとも、決めるまで知らせる
        os.environ["DESK_CONFIG"], cwd = "", os.getcwd()
        os.chdir(ws)
        try:
            with open(os.devnull, "w") as null, __import__("contextlib").redirect_stdout(null), __import__("contextlib").redirect_stderr(null):
                ledger.undo(ws, "P0001")
        finally:
            os.chdir(cwd)
        assert ledger.state(ws)[0]["c-0001"]["to"] == "未" and (ws / "google-docs" / "memo.md").read_text() == "before"
        ledger.reopen(ws, ledger.state(ws)[1]["P0002"])  # 送った提案を取り下げたときの戻し方
        assert ledger.state(ws)[0]["c-0003"]["to"] == "未"
    assert all(m["ids"].get(n, n) == n for m in MAPS for n in m["ids"].values())  # 今の ID は、前の ID として読んでも替わらない（何度回してもよい）
    # 2026-10-31: プラグインのパスとスキルの名前だけを替え、ワークスペースのパスと決まりの ID は替えない
    assert rewrite("deck-workflow/research.md・deck-research/SKILL.md・desk-research/practices.md") == "desk-research/SKILL.md・desk-research/SKILL.md・desk-research/practices.md"  # 2026-11-05
    assert rewrite(rewrite("deck-workflow/research.md")) == rewrite("deck-workflow/research.md")  # 今の desk-research/SKILL.md は、もう一度当てても替わらない
    assert rewrite("vids-voice/ja.md・vids-voice/scripts/speaker_notes.py・vids-voice-ja-002・vids-voice-004・`vids-voice` の `en.md`") == "build-vids/voice_ja.md・build-vids/scripts/speaker_notes.py・vids-voice-ja-002・vids-voice-004・`build-vids` の `voice_en.md`"  # 2026-11-02。決まりの ID は替えない
    assert rewrite(SPLIT["vids-build/SKILL.md"]) == "build-vids/SKILL.md・avatars.md、build-vids/failures.md（失敗したときの節。2026-11-02）"  # 分けた先は今のファイルで知らせる
    assert rewrite("Run <plugin>/lib/ledger.py.・x:../lib/refs.py・a|../lib/desk.py") == "Run <plugin>/skills/desk-feedback/scripts/ledger.py.・x:../skills/deck-workflow/scripts/refs.py・a|../skills/desk-init/scripts/desk.py"  # 文の終わりの . と、: | のあとも
    assert rewrite("python3 ../lib/ledger.py trace x・$D/../../lib/refs.py index・<plugin>/lib/gapi.py・<plugin>/lib/yomiyasu/scripts/yomiyasu_diff.py・mylib/desk.py") == "python3 ../skills/desk-feedback/scripts/ledger.py trace x・$D/../../skills/deck-workflow/scripts/refs.py index・<plugin>/skills/build-docs/scripts/gapi.py・<plugin>/skills/build-slides/scripts/yomiyasu/scripts/yomiyasu_diff.py・mylib/desk.py"  # 前に付いたものはそのまま
    assert rewrite("<plugin>/lib/yomiyasu/scripts/yomiyasu_diff.py・<plugin>/lib/yomiyasu/SKILL.md") == "<plugin>/skills/build-slides/scripts/yomiyasu/scripts/yomiyasu_diff.py・<plugin>/lib/yomiyasu/SKILL.md"  # 写したものだけ替える
    with tempfile.TemporaryDirectory() as t:  # 台帳の変更先で、書き換えたあとも今のファイルにないものは知らせる（文の中のパスは確かめない）
        (Path(t) / "desk.toml").write_text("")
        (Path(t) / ".desk").mkdir()
        recs = [{"id": "P0001", "kind": "proposal", "plugin": True, "file": "../lib/yomiyasu/SKILL.md", "old": "", "new": "y"}, {"id": "c-0001", "kind": "correction", "to": "vids-voice/prompt.md"},
                {"id": "c-0002", "kind": "correction", "to": "build-slides/pages.md"}, {"id": "c-0003", "kind": "correction", "to": "slides-visual-012"},
                {"id": "c-0004", "kind": "correction", "to": "recipes/a/RECIPE.md"}, {"id": "P0002", "kind": "proposal", "file": "AGENTS.md", "old": "lib/x.py", "new": "y"},
                {"id": "c-0005", "kind": "correction", "to": "vids-voice/prompt.md"}, {"kind": "route", "ref": "c-0005", "to": "build-vids/voice.md"},
                {"id": "P0003", "kind": "proposal", "plugin": True, "file": "lib/brand.py", "old": "", "new": "y"},
                {"id": "P0004", "kind": "proposal", "plugin": True, "file": "vids-voice/gone.md", "old": "", "new": "y"}, {"kind": "withdrawn", "ref": "P0004"},
                {"id": "P0005", "kind": "proposal", "plugin": True, "file": "build-slides/new_topic.md", "old": "", "new": "y"},
                {"id": "c-0006", "kind": "correction", "to": "skills/vids-voice/gone.md"}, {"id": "c-0007", "kind": "correction", "to": "slides-build/gone.md"}, {"id": "c-0008", "kind": "correction", "to": "google-docs/gone.md"}]  # 作るファイルへの今の形の提案は出さない
        (Path(t) / ".desk" / "ledger.jsonl").write_text("".join(json.dumps({"ts": "2026-11-02T00:00:00Z", "rule": "", **r}) + "\n" for r in recs))
        (Path(t) / "AGENTS.md").write_text("src/lib/sheet.py・`lib/desk.py`・cd <plugin>/lib・deck-writing/content_*.md\n")
        got = unresolved(Path(t))
        assert sorted(got) == ["台帳の P0001 の file: ../lib/yomiyasu/SKILL.md", "台帳の c-0001 の to: vids-voice/prompt.md", "台帳の c-0006 の to: skills/vids-voice/gone.md", "台帳の c-0007 の to: build-slides/gone.md", "台帳の c-0008 の to: build-docs/gone.md"], got  # vids-voice の決まった形でないものは名前を替えず、知らせる  # 替えた戻し先（c-0005）・閉じた提案（P0004）・lib/<名前>.py（P0003）は出さない
        assert any("今のプラグインにないパス" in x for x in needs(Path(t))) and sum("今のプラグインにないファイルを指す" in x for x in ledger_asks(Path(t))) == 5
        assert sum("今のプラグインにないファイルを指す" in x for x in apply(Path(t))) == 5  # 書き換える apply が、書き換える前の値で出す
        assert sorted(x.split(": ")[0] for x in unresolved(Path(t))) == ["台帳の P0001 の file", "台帳の c-0001 の to", "台帳の c-0006 の to"]  # 前の形のまま残るものは出し続け、書き換えた c-0007・c-0008 は出さない（作るファイルへの今の形の提案と見分けられない）
        out = subprocess.run([sys.executable, str(Path(__file__).resolve()), "check"], cwd=t, capture_output=True, text=True, env={**os.environ, "DESK_CONFIG": ""}).stdout
        assert "今のプラグインにないファイルを指す" in out and "移すものはない" not in out, out  # check も、決めるまで出し続ける（desk-init の doctor.py が check で見る）
    with tempfile.TemporaryDirectory() as t:  # md でないファイル（checks.py）への変更案は、ファイルも文も書き換えず、移したあとも ledger.py apply が当たる（PR #57）
        w = Path(t)
        (w / "desk.toml").write_text("")
        (w / "recipes" / "slide_checks").mkdir(parents=True)
        (w / "recipes" / "slide_checks" / "checks.py").write_text('PATH = "../lib/brand.py"\n')
        (w / "recipes" / "a").mkdir(parents=True)
        (w / "recipes" / "a" / "RECIPE.md").write_text("---\ndescription: a\n---\n- python3 ../lib/ledger.py list\n")
        (w / ".desk").mkdir()
        import contextlib, io
        cwd = os.getcwd()
        try:
            os.chdir(w)
            with contextlib.redirect_stdout(io.StringIO()):
                ledger.main(["propose", "--file", "recipes/slide_checks/checks.py", "--old", "../lib/brand.py", "--new", "replacement", "--why", "試し"])
                ledger.main(["propose", "--file", "recipes/a/RECIPE.md", "--old", "python3 ../lib/ledger.py list", "--new", "y", "--why", "試し"])
            pid = {r["file"]: r["id"] for r in ledger.state(w)[1].values()}
            apply(w)
            led = {r["id"]: r for r in map(json.loads, (w / ".desk" / "ledger.jsonl").read_text().splitlines()) if r.get("kind") == "proposal"}
            p1, p2 = led[pid["recipes/slide_checks/checks.py"]], led[pid["recipes/a/RECIPE.md"]]
            assert p1["old"] == "../lib/brand.py" and p1["old"] in (w / "recipes" / "slide_checks" / "checks.py").read_text(), p1  # 書き換えないファイルへの文はそのまま
            assert "skills/desk-feedback/scripts/ledger.py" in p2["old"] and p2["old"] in (w / "recipes" / "a" / "RECIPE.md").read_text(), p2  # 書き換えるファイルへの文は、同じ替え
            with contextlib.redirect_stdout(io.StringIO()):
                ledger.main(["apply", p1["id"]])
                ledger.main(["apply", p2["id"]])
        finally:
            os.chdir(cwd)
        assert (w / "recipes" / "slide_checks" / "checks.py").read_text() == 'PATH = "replacement"\n' and "- y" in (w / "recipes" / "a" / "RECIPE.md").read_text()  # 移したあとも、どちらも当たる
    assert all(rewritten(p) for p in ("AGENTS.md", "rules/x/y.md", "recipes/a/RECIPE.md", "Customers/acme/memory.md")) and not any(rewritten(p) for p in ("recipes/slide_checks/checks.py", "Customers/acme/profile.md", "README.md"))
    with tempfile.TemporaryDirectory() as t:  # 台帳の同じ値は、欄によらず同じ今のパスに（ledger.py は値で数える）
        (Path(t) / "l.jsonl").write_text('{"kind": "review", "rule": "../lib/textlint.py"}\n{"kind": "correction", "to": "../lib/textlint.py"}\n{"kind": "review", "rule": "slides-visual-012"}\n'
                                         '{"kind": "applied", "prev": {"c-0001": "../lib/textlint.py"}, "fix": "python3 ../lib/textlint.py --stats"}\n')
        got = [json.loads(x) for x in ledger_lines(Path(t) / "l.jsonl", rewrite).splitlines()]
        assert got[0]["rule"] == got[1]["to"] == got[3]["prev"]["c-0001"] == "build-docs/scripts/textlint.py" and got[2]["rule"] == "slides-visual-012", got
        assert got[3]["fix"] == "python3 ../skills/build-docs/scripts/textlint.py --stats", got  # 文の中は文の替え（前に付いたものはそのまま）
    assert rewrite("src/lib/sheet.py・`lib/desk.py`・a/../lib/desk.py") == "src/lib/sheet.py・`lib/desk.py`・a/../lib/desk.py"  # プラグインのものと分からない lib/ は替えない
    assert dead_glob("vids-voice/**/*.md") and rewrite("vids-voice/**/*.md・vids-voice/*・vids-voice/**/*.py") == "vids-voice/**/*.md・vids-voice/*・vids-voice/**/*.py"  # フォルダをまたぐ glob も、md でない glob も
    assert rewrite("`vids-voice` → steps・vids-voice/S*.md") == "`build-vids` → voiceover scripts: steps・vids-voice/S*.md" and dead_glob("vids-voice/S*.md")
    assert rewrite("<vids-voice folder>/SKILL.md・<スキル vids-voice のフォルダ>/ja.md・`vids-voice`の`SKILL.md`・vids-voice → steps・<vids-voice folder>/scripts/speaker_notes.py") == (
        "<build-vids folder>/voice.md・<スキル build-vids のフォルダ>/voice_ja.md・`build-vids` の `voice.md`・`build-vids` → voiceover scripts: steps・<build-vids folder>/scripts/speaker_notes.py")  # 台本のファイルは、どの書き方でも voice の方へ
    assert dead_glob("vids-voice/ja*.md") and dead_glob("vids-voice/*.md") and dead_glob("slides-build/pages*.md") and rewrite("vids-voice/ja*.md") == "vids-voice/ja*.md"  # 今のどれにも当たらない glob は残して知らせる
    assert rewrite("deck-practices/rules.md と `slides-template` の create.md") == "desk-feedback/routing.md と `build-slides` の template_create.md"
    assert rewrite("deck-practices/scripts/brand.py") == "deck-practices/scripts/brand.py" and lib_target("deck-practices/scripts/brand.py") == "build-docs/scripts/brand.py" == lib_target("../lib/brand.py")  # 2026-11-02 に lib/ から持ち主の scripts/ へ。まるごと一致で替えるのは台帳の変更先の欄だけ（変更案の文は、ワークスペースの文と同じに保つ）
    assert rewrite("deck-practices/content*.md・slides-build/visual*.md・deck-practices/*.md") == "deck-practices/content*.md・slides-build/visual*.md・deck-workflow/*.md"  # 書き換えると今のどれにも当たらない glob は残す
    with tempfile.TemporaryDirectory() as d:  # needs → apply → needs。台帳の変更案は文と同じまま、変更先は lib/ へ。直せない前の参照は、移したあとも知らせ続ける
        w = Path(d)
        (w / "desk.toml").write_text("")
        (w / ".desk").mkdir()
        (w / "AGENTS.md").write_text("Read deck-practices/scripts/brand.py before editing. Read deck-practices/content*.md.\n")
        recs = [{"ts": "2026-10-30T00:00:00Z", "kind": "proposal", "id": "P0001", "rule": "", "file": "AGENTS.md", "old": "deck-practices/scripts/brand.py", "new": "lib/brand.py"},
                {"ts": "2026-10-30T00:00:00Z", "kind": "proposal", "id": "P0002", "rule": "", "file": "deck-practices/scripts/brand.py", "old": "", "new": "x", "plugin": True}]
        (w / ".desk" / "ledger.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs))
        before = needs(w)
        out = apply(w)
        led = {r["id"]: r for r in map(json.loads, (w / ".desk" / "ledger.jsonl").read_text().splitlines()) if r.get("kind") == "proposal"}
        assert led["P0001"]["old"] in (w / "AGENTS.md").read_text() and led["P0002"]["file"] == "build-docs/scripts/brand.py", led  # 2026-11-02 に lib/ から持ち主の scripts/ へ
        assert "deck-practices/content*.md" in (w / "AGENTS.md").read_text() and any("前のファイルへの glob" in x for x in before) and any("前のファイルへの glob" in x for x in needs(w)), (before, needs(w))
        assert any(o.startswith("要判断: AGENTS.md:1: deck-practices/content*.md") for o in out), out
        (w / "AGENTS.md").write_text("python3 $K/deck-practices/scripts/desk.py\n")
        (w / ".desk" / "ledger.jsonl").unlink()
        assert any("前のスクリプトのパス" in x for x in needs(w)) and any("lib/ へ移したスクリプトの前のパス" in o for o in apply(w))  # ほかに移すものがなくても知らせる
    assert rewrite("$K/deck-practices/scripts/desk.py・./deck-practices/scripts/desk.py・../deck-practices/scripts/gapi.py・deck-practices/scripts/drive_put.py・deck-practices/scripts/・`deck-practices` の `scripts/desk.py`") == "$K/deck-practices/scripts/desk.py・./deck-practices/scripts/desk.py・../deck-practices/scripts/gapi.py・deck-workflow/scripts/drive_put.py・deck-practices/scripts/・`deck-practices` の `scripts/desk.py`"  # どこからの相対か分からないものは替えない（old_scripts が要判断にする）
    assert rewrite("slides-build/visual.md・docs-build/visual.md・slides-build/workflow.md・deck-comments/SKILL.md") == "deck-design/slides.md・deck-design/docs.md・deck-workflow/slides_steps.md・deck-workflow/comments.md"
    assert rewrite("rules/deck-practices/SKILL.md・recipes/slides-template/RECIPE.md・deck-research-001・deck-comments-002") == "rules/deck-practices/SKILL.md・recipes/slides-template/RECIPE.md・deck-research-001・deck-comments-002"
    assert rewrite(rewrite("deck-practices/content.md")) == rewrite("deck-practices/content.md") == "deck-writing/content.md"
    assert rewrite("x.deck-practices・deck-practices/rules.mdx") == "x.deck-practices・deck-workflow/rules.mdx"
    assert recipe_front("---\ndescription: x\npaths: [slides-build/visual*.md, slides-build/prompt_*.md]\n---\n- y\n").count("step: build") == 1
    assert "step: build" in recipe_front("---\ndescription: x\npaths: [vids-voice/ja*.md]\n---\n- y\n")  # 2026-11-02 に名前を替えた voice のファイルへの glob も、前の名前で当てる  # 移したファイルへの glob も、前の名前で当てる
    assert recipe_front("---\ndescription: x\npaths: [deck-practices/materials*.md]\n---\n- y\n").count("step: gather") == 1
    assert "step: build" not in recipe_front("---\ndescription: x\npaths: [deck-practices/start*.md, deck-practices/slides_steps*.md]\n---\n- y\n")  # 前の版になかった名前（deck-practices/slides_steps.md）では当てない
    assert rewrite("./recipes/x/deck-practices/y.md・rules/a/slides-build/visual.md・deck-practices/start.md・my-rules/deck-practices/start.md・\ue0000\ue000") == "./recipes/x/deck-practices/y.md・rules/a/slides-build/visual.md・deck-workflow/start.md・my-rules/deck-workflow/start.md・\ue0000\ue000"  # ワークスペースのパスは深さによらず替えない
    assert rewrite("`deck-practices` の `visual.md`・deck-practices の visual_doc.md・`deck-practices` の `materials.md`") == "`deck-design` の `slides.md`・deck-design の docs.md・`deck-workflow` の `materials.md`"  # 前の版の名前も、今のスキルとファイルに
    with tempfile.TemporaryDirectory() as d:  # lib/ へ移したスクリプトの前のパスは、雛形の形だけを替え、ほかは要判断（desk-init の doctor.py が出し続ける）
        w = Path(d)
        (w / "desk.toml").write_text("")
        (w / "AGENTS.md").write_text("`python3 <スキル deck-practices のフォルダ>/scripts/ledger.py add`\n`python3 $K/deck-practices/scripts/desk.py`\n")
        assert old_scripts(w) == ["AGENTS.md:2: $K/deck-practices/scripts/desk.py"] and "AGENTS.md:2: $K/deck-practices/scripts/desk.py（前のスクリプトのパス）" in needs(w)
        (w / "AGENTS.md").write_text("cd <plugin>/skills/deck-practices/scripts && python3 ledger.py\n`deck-practices/scripts/*.py`\n`deck-practices` の `scripts/desk.py`\nrules/deck-practices/scripts/x.py・recipes/deck-practices/scripts/y.py\n")
        assert [x.split(": ", 1)[0] for x in old_scripts(w)] == ["AGENTS.md:1", "AGENTS.md:2", "AGENTS.md:3"], old_scripts(w)
        (w / "AGENTS.md").write_text("`slides-build/visual*.md`・deck-writing/content*.md・recipes/a/slides-build/visual*.md\ndeck-practices/content*.md・deck-practices/*.md\n")
        assert old_globs(w) == ["AGENTS.md:1: slides-build/visual*.md", "AGENTS.md:2: deck-practices/content*.md"], old_globs(w)  # 書き換えると今のどれにも当たらない前の glob（スキルの名前が替わったものも）  # 前のファイルにしか当たらない glob だけ（今のファイルに当たるもの・ワークスペースのパスは出さない）  # フォルダ・glob・cd・分けて書いたものも、替えずに要判断  # 前が . のものは替えない。動かしたファイルでない rules.mdx は、スキルの名前だけ替わる
    assert rewrite("my-slides-build/visual.md・x-deck-practices/rules.md・old_deck-practices/rules.md・a-`slides-build` の `visual.md`") == "my-slides-build/visual.md・x-deck-practices/rules.md・old_deck-practices/rules.md・a-`slides-build` の `visual.md`"  # ほかの語の後ろにつながったものは替えない
    assert rewrite("スキル `deck-practices` の `rules.md` の「Workspace rules」、deck-practices の materials.md、`slides-build` の `visual.md`") == "スキル `desk-feedback` の `routing.md` の「Workspace rules」、deck-workflow の materials.md、`deck-design` の `slides.md`"
    assert rewrite("`python3 <スキル deck-practices のフォルダ>/scripts/ledger.py add`・<スキル deck-practices のフォルダ>/scripts/drive_put.py") == "`python3 <プラグインのフォルダ>/skills/desk-feedback/scripts/ledger.py add`・<スキル deck-workflow のフォルダ>/scripts/drive_put.py"  # 2026-10-31 に lib/ へ、2026-11-02 に持ち主の scripts/ へ
    IDS = {k: rewrite(k, paths=False) for m in MAPS[:1] for k in m["ids"]}
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp)
        (ws / "desk.toml").write_text("")
        put = lambda rel, text: ((ws / rel).parent.mkdir(parents=True, exist_ok=True), (ws / rel).write_text(text))
        put("rules/deck-practices/visual.md", "`deck-practices/visual.md` に足す。\n\n- [ws-visual-001] 本文は 16pt（visual-012より優先）。\n")
        put("rules/deck-practices/SKILL.md", "- [ws-deck-practices-001] 代表の 3 枚は 4 枚にする（deck-practices-007 より優先）。\n")
        put("rules/deck-build/checks.py", "import lint  # 前の雛形のとおり\n\ndef slides(p, r):\n    pass\n\ndef doc(doc, r):\n    r.hits[\"段落\"].append(str(len(lint.gdoc_paras(doc))))\n")
        put("rules/doc-build/templates/a/doc.md", "t")
        put("rules/slides-template/SKILL.md", "mine")
        put("rules/deck-template/SKILL.md", "x")
        put("rules/deck-review/SKILL.md", "- [ws-deck-review-001] 今の形の ID\n")
        put("rules/deck-review/prompt_doc.md", "- [ws-prompt_doc-001] 文書の観点\n")
        put("rules/deck-review/prompt_slides.md", "- [ws-prompt_slides-001] スライドの観点\n")
        put("rules/slides-speaker-notes/ja.md", "- [ws-slides-speaker-notes-ja-001] 間を長く（slides-speaker-notes-ja-002 より優先）。\n")
        put("AGENTS.md", "スキル deck-build の deck-build-005 と、doc-build-010。スキルdeck-templateの手順。")
        put("rules/vids-voice/en.md", "- [ws-speaker-notes-en-001] x\n- [ws-odd-001] y\n")
        put("Customers/acme/memory.md", "- [ws-memory-001] 品番の assets-100 と template-777 は顧客の言葉のまま。[visual-777] は前の決まり\n")
        put(".desk/ledger.jsonl", json.dumps({"ts": "2026-10-01T00:00:00Z", "kind": "correction", "id": "c-0001", "to": "ws-visual-001", "file": "rules/deck-practices/visual.md", "rule": "visual-012"}, ensure_ascii=False) + "\n"
            + json.dumps({"ts": "2026-10-01T00:00:00Z", "kind": "proposal", "id": "P0009", "file": "rules/a.md", "old": "", "new": "x", "rule": "sessions-001"}, ensure_ascii=False) + "\n"
            + json.dumps({"ts": "2026-10-01T00:00:00Z", "kind": "proposal", "id": "P0001", "rule": "", "file": "rules/deck-practices/SKILL.md", "old": "", "new": "- [ws-deck-practices-001] 代表の 3 枚は 4 枚にする（deck-practices-007 より優先）。"}, ensure_ascii=False) + "\n"
            + json.dumps({"ts": "2026-10-01T00:00:00Z", "kind": "applied", "ref": "P0001", "prev": {}}, ensure_ascii=False) + "\n"
            + json.dumps({"ts": "2026-10-01T00:00:00Z", "kind": "proposal", "id": "P0002", "rule": "", "file": "rules/deck-practices/SKILL.md", "old": "", "new": "- [ws-deck-practices-009] 却下した案"}, ensure_ascii=False) + "\n"
            + json.dumps({"ts": "2026-10-01T00:00:00Z", "kind": "rejected", "ref": "P0002", "reason": "要らない"}, ensure_ascii=False) + "\n"
            + json.dumps({"ts": "2026-10-01T00:00:00Z", "kind": "proposal", "id": "P0003", "rule": "", "file": "rules/deck-practices/SKILL.md", "old": "", "new": "- [ws-deck-practices-010] まだ当てていない案"}, ensure_ascii=False) + "\n"
            + json.dumps({"ts": "2026-10-01T00:00:00Z", "kind": "route", "ref": "c-0002", "to": "ws-prompt_doc-001"}, ensure_ascii=False) + "\n"
            + json.dumps({"ts": "2026-10-01T00:00:00Z", "kind": "route", "ref": "c-0003", "to": "ws-prompt_slides-001"}, ensure_ascii=False) + "\n"
            + json.dumps({"ts": "2026-10-01T00:00:00Z", "kind": "correction", "id": "c-0004", "quote": "deck-build の visual-012 を直して", "to": "visual-012"}, ensure_ascii=False) + "\n")
        assert "visual-012 → slides-visual-012" in changed(ws / "rules" / "deck-practices" / "visual.md", ws_plan(ws)) and "assets-100" not in changed(ws / "Customers" / "acme" / "memory.md", ws_plan(ws))
        assert needs(ws)
        out = apply(ws)
        r = ws / "rules"
        body = lambda f: re.sub(r"\A---\n.*?\n---\n\n", "", f.read_text(), flags=re.S)  # 足した frontmatter のあとの、前の中身
        assert body(r / "slides-build" / "visual.md") == "`deck-design/slides.md` に足す。\n\n- 本文は 16pt（slides-visual-012より優先）。\n"  # ID を外した
        assert desk.front((r / "slides-build" / "visual.md").read_text())["paths"] == ["deck-design/slides.md"] and any(o == "frontmatter を足した: rules/slides-build/visual.md（paths は、前に上書きしていたファイルの今のパス。description は、何に効くかが分かるように直してよい）" for o in out)
        assert not desk.front((r / "docs-build" / "templates" / "a" / "doc.md").read_text()) and any(o.startswith("要判断: rules/deck-template/SKILL.md に frontmatter") for o in out)  # テンプレートには足さない。スキルでないフォルダは手で書く
        assert "slides-visual-012" in (r / "slides-build" / "visual.md").read_text() and (r / "docs-build" / "templates" / "a" / "doc.md").is_file()
        assert (r / "slides-build" / "checks.py").is_file() and (r / "docs-build" / "checks.py").is_file() and not (r / "deck-build").exists() and not (r / "doc-build").exists()
        assert (r / "slides-build" / "checks.py").read_text().startswith("import lint ") and (r / "docs-build" / "checks.py").read_text().startswith("import doc_lint as lint ")
        assert body(r / "vids-voice" / "en.md") == "- x\n- y\n"  # 主題の表にない ID も外す
        assert not any("主題の表にない" in o and "visual-012" in o for o in out)  # 原文の中の古い ID は、主題の表にない ID として出さない
        assert body(r / "vids-voice" / "ja.md") == "- 間を長く（vids-voice-ja-002 より優先）。\n"
        assert (r / "deck-template" / "SKILL.md").is_file() and any("移していない" in o for o in out)  # 移す先にあるものは上書きしない
        assert (ws / "AGENTS.md").read_text() == f"スキル build-slides の {IDS['deck-build-005']} と、{IDS['doc-build-010']}。スキルbuild-slidesの手順。"  # 和文が続いても替える（2026-10-31 に slides-template を slides-build に寄せ、2026-11-02 に google-slides、2026-11-04 に build-slides にした）
        led = [json.loads(x) for x in (ws / ".desk" / "ledger.jsonl").read_text().splitlines()]
        assert led[:10] == [{"ts": "2026-10-01T00:00:00Z", "kind": "correction", "id": "c-0001", "to": "ws-slides-visual-001", "file": "rules/slides-build/visual.md", "rule": "slides-visual-012"},
                       {"ts": "2026-10-01T00:00:00Z", "kind": "proposal", "id": "P0009", "file": "rules/a.md", "old": "", "new": "x", "rule": "desk-dreaming-001"},  # 台帳の値がまるごと ID なら、もうない ID も接頭辞で替える
                       {"ts": "2026-10-01T00:00:00Z", "kind": "proposal", "id": "P0001", "rule": "", "file": "rules/deck-practices/SKILL.md", "old": "", "new": "- [ws-deck-flow-001] " + body(r / "deck-practices" / "SKILL.md").strip().removeprefix("- ")},  # 台帳の文は、ID を外す前のまま
                       {"ts": "2026-10-01T00:00:00Z", "kind": "applied", "ref": "P0001", "prev": {}},
                       {"ts": "2026-10-01T00:00:00Z", "kind": "proposal", "id": "P0002", "rule": "", "file": "rules/deck-practices/SKILL.md", "old": "", "new": "- [ws-deck-flow-009] 却下した案"},
                       {"ts": "2026-10-01T00:00:00Z", "kind": "rejected", "ref": "P0002", "reason": "要らない"},
                       {"ts": "2026-10-01T00:00:00Z", "kind": "proposal", "id": "P0003", "rule": "", "file": "rules/deck-practices/SKILL.md", "old": "", "new": "- [ws-deck-flow-010] まだ当てていない案"},
                       {"ts": "2026-10-01T00:00:00Z", "kind": "route", "ref": "c-0002", "to": "ws-deck-review-002"}, {"ts": "2026-10-01T00:00:00Z", "kind": "route", "ref": "c-0003", "to": "ws-deck-review-003"},  # ぶつかる番号は替え、定義と台帳で同じ
                       {"ts": "2026-10-01T00:00:00Z", "kind": "correction", "id": "c-0004", "quote": "deck-build の visual-012 を直して", "to": "slides-visual-012"}]  # ユーザーの言葉の原文は替えない
        mig = next(x for x in led if x["kind"] == "migrated")["ids"]  # ID を外す前に、ID → ファイルの対応を台帳に残す（前の行は書き換えない）
        assert (mig["ws-slides-visual-001"], mig["ws-deck-review-002"], mig["ws-deck-review-003"], mig["ws-memory-001"]) == (
            "rules/slides-build/visual.md", "rules/deck-review/prompt_doc.md", "rules/deck-review/prompt_slides.md", "Customers/acme/memory.md")  # ぶつかる番号は替え、定義と台帳で同じ
        cs = ledger.state(ws)[0]
        assert (cs["c-0001"]["to"], cs["c-0004"]["to"]) == ("rules/slides-build/visual.md", "slides-visual-012")
        assert "rules/slides-build/visual.md" in {x["file"] for x in led if x.get("type") == "移行"}  # ファイルごとに「移行」の版
        assert body(r / "deck-review" / "SKILL.md") == "- 今の形の ID\n" and body(r / "deck-review" / "prompt_doc.md") == "- 文書の観点\n"
        assert any(o.startswith("番号を替えた") and "ws-prompt_slides-001 → ws-deck-review-003" in o for o in out)
        mem = (ws / "Customers" / "acme" / "memory.md").read_text()
        assert "assets-100" in mem and "template-777" in mem and "[slides-visual-777]" in mem  # 角括弧のない ID でないものは替えない
        assert not any("P0002" in o for o in out) and [x[0] for x in relinks(ws)] == ["P0003"]  # 却下した提案は見ない。まだ当てていない足す提案は、足す先を決める
        assert any(o.startswith("要判断: 台帳の P0003") and "migrate.py relink P0003" in o for o in out)
        assert decide(ws, "P0003", "rules/slides-build/workflow.md")[0].startswith("決めた: P0003") and relinks(ws) == []
        with open(ws / ".desk" / "ledger.jsonl", "a", encoding="utf-8") as f:  # 移行のあとに出した普通の足す提案は見ない
            f.write(json.dumps({"ts": "2026-10-25T00:00:00Z", "kind": "proposal", "id": "P0004", "rule": "", "file": "rules/slides-build/pages.md", "old": "", "new": "- [ws-slides-pages-009] 新しい案"}, ensure_ascii=False) + "\n")
        assert relinks(ws) == [] and not any("P0004" in x for x in needs(ws))
        assert any(o.startswith("要判断: rules/deck-practices/SKILL.md") for o in out) and any(IDS["deck-practices-007"].rsplit("-", 1)[0] in o or "workflow" in o for o in out)
        assert any(o.startswith("控え: ") for o in out) and list((ws / ".desk" / "migrate").glob("*/rules/deck-practices/visual.md"))
        first = next(x for x in sorted((ws / ".desk" / "migrate").iterdir()) if x.is_dir())
        put("rules/deck-build/x.md", "y")
        assert apply(ws)[0] != f"控え: {first}" and (first / "rules" / "deck-practices" / "visual.md").is_file()  # 同じ秒に回しても、前の控えを残す
        (r / "slides-build" / "x.md").unlink()
        (r / "deck-template" / "SKILL.md").unlink()
        moved = (r / "deck-practices" / "SKILL.md").read_text()  # 分け直しで、決まりを workflow.md への上書きに移したとする
        put("rules/slides-build/workflow.md", moved)
        (r / "deck-practices" / "SKILL.md").write_text("")
        assert any(x.startswith("台帳の P0001") for x in needs(ws)) and [(i, b) for i, _, b, _ in relinks(ws)] == [("P0001", "rules/slides-build/workflow.md")]
        got = apply(ws)
        assert got == ["台帳を合わせた: P0001 の変更先 rules/deck-practices/SKILL.md → rules/slides-build/workflow.md"], got
        assert next(json.loads(x) for x in (ws / ".desk" / "ledger.jsonl").read_text().splitlines() if '"P0001"' in x)["file"] == "rules/slides-build/workflow.md"
        put("rules/slides-build/workflow.md", "")  # 決まりを分けた先にまたがって書き直し、どこにも元の文がない
        put(".desk/ledger.jsonl", (ws / ".desk" / "ledger.jsonl").read_text().replace("rules/slides-build/workflow.md", "rules/deck-practices/SKILL.md"))
        assert apply(ws)[0].startswith("要判断: 台帳の P0001") and "--split" in apply(ws)[0] and needs(ws)  # 当てた文が分かれたら、決めるまで前の版
        try:
            decide(ws, "P0002", "--split")
            raise AssertionError("却下した提案に --split")
        except SystemExit:
            pass
        assert decide(ws, "P0001", "--split")[0].endswith("undo で戻せない）") and needs(ws) == [] and relinks(ws) == []  # 決めたら、もう出さない
        assert relink_files(ws)[2]["P0003"] == {"to": "rules/slides-build/workflow.md", "from": "rules/deck-practices/SKILL.md"}
        put("rules/slides-build/workflow.md", moved)
        assert needs(ws) == [] and apply(ws) == ["移すものはない（今の版）"]  # 2 回目は何もしない
    with tempfile.TemporaryDirectory() as tmp:  # 今の版で作ったワークスペースの、普通の足す提案は前の版にしない
        ws = Path(tmp)
        (ws / "desk.toml").write_text("")
        (ws / "rules" / "slides-build").mkdir(parents=True)
        (ws / "rules" / "slides-build" / "pages.md").write_text("---\ndescription: x\npaths: [build-slides/pages.md]\n---\n- x\n")
        (ws / ".desk").mkdir()
        (ws / ".desk" / "ledger.jsonl").write_text(json.dumps({"ts": "2026-10-25T00:00:00Z", "kind": "proposal", "id": "P0001", "rule": "", "file": "rules/slides-build/pages.md", "old": "", "new": "y"}, ensure_ascii=False) + "\n")
        assert relinks(ws) == [] and needs(ws) == [], needs(ws)
        (ws / "rules" / "deck-practices").mkdir()  # プラグインへの提案は、分けたファイルと同じパスでも、ワークスペースの上書きから文を探さない
        (ws / "rules" / "deck-practices" / "content.md").write_text("---\ndescription: x\n---\n足す。\n")
        with open(ws / ".desk" / "ledger.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": "2026-10-25T00:00:00Z", "kind": "proposal", "id": "P0026", "rule": "", "file": "deck-writing/content.md", "old": "プラグインの文", "new": "z", "plugin": True}, ensure_ascii=False) + "\n")
        (ws / ".desk" / "migrate").mkdir()
        (ws / ".desk" / "migrate" / "relink.json").write_text('["P0026"]')  # 直す前の版の apply が見張りに入れていた
        assert [p["id"] for p in in_split(ws)] == ["P0001"] and relinks(ws) == [] and needs(ws) == []
        (ws / ".desk" / "migrate" / "relink_done.json").write_text(json.dumps({"P0026": {"to": "deck-writing/content.md", "from": "deck-writing/content.md"}}))
        assert relinks(ws) == [] and needs(ws) == [] and apply(ws) == ["移すものはない（今の版）"]  # 手で足した回り道の行があっても壊れない
        (ws / "rules" / "customer.md").write_text("- 顧客の言葉で書く\n")  # スキルのフォルダの外。何に効くか分からない
        assert needs(ws) == ["rules/customer.md（frontmatter）"] and apply(ws)[0].startswith("要判断: rules/customer.md に frontmatter") and (ws / "rules" / "customer.md").read_text() == "- 顧客の言葉で書く\n"
        (ws / "rules" / "customer.md").unlink()
        for t in ("rules/deck-practices/content.md", "--split"):  # プラグインへの提案の変更先を、ワークスペースのファイルに付け替えない
            before = [(ws / ".desk" / x).read_text() for x in ("ledger.jsonl", "migrate/relink_done.json")]
            try:
                decide(ws, "P0026", t)
                raise AssertionError("プラグインへの提案に relink")
            except SystemExit:
                pass
            assert [(ws / ".desk" / x).read_text() for x in ("ledger.jsonl", "migrate/relink_done.json")] == before
    with tempfile.TemporaryDirectory() as tmp:  # 2026-10-25: factory.toml → desk.toml、.factory/ → .desk/、factory-* → desk-*
        ws = Path(tmp)
        put = lambda rel, text: ((ws / rel).parent.mkdir(parents=True, exist_ok=True), (ws / rel).write_text(text))
        put("factory.toml", '[factory]\nprivate = ["x"]  # factory-kaizen が見る\n\n[drive]\nfactory = "u"   # 根元\ncustomers = ""\n\n[slides.templates]\nfactory = "t"\n  [docs.templates]\n  factory = "d"\n')
        put(".factory/ledger.jsonl", json.dumps({"ts": "2026-10-20T00:00:00Z", "kind": "correction", "id": "c-0001", "quote": "factory-kaizen で出して", "file": "rules/factory-kaizen/SKILL.md", "to": "factory-dreaming-001"}, ensure_ascii=False) + "\n")
        put(".factory/lint_runs.jsonl", "{}\n")
        put("rules/factory-kaizen/SKILL.md", "- [ws-deck-rules-001] x\n")
        put(".gitignore", "/*\n!/rules/\n!/factory.toml")  # 最後の行に改行がなくても替える
        put("AGENTS.md", "`factory.toml` の `drive.factory`。台帳は `.factory/ledger.jsonl`。スキル factory-kaizen（factory-dreaming-001）。別の道具の ~/.factory/config・${HOME}/.factory/x、自分の .factory-old。\n")
        assert workspace(ws / "Customers" / "a") == ws.resolve() and {"factory.toml", ".factory"} <= set(needs(ws))  # 前の版も見つける
        out = apply(ws)
        assert not (ws / "factory.toml").exists() and not (ws / ".factory").exists() and (ws / ".desk" / "lint_runs.jsonl").is_file() and (ws / ".desk" / "migrate" / "factory.toml").is_file()
        assert (ws / "desk.toml").read_text() == '[desk]\nprivate = ["x"]  # desk-kaizen が見る\n\n[drive]\ndesk = "u"   # 根元\ncustomers = ""\n\n[slides.templates]\nfactory = "t"\n  [docs.templates]\n  factory = "d"\n'  # テーマとテンプレートの名前は替えない（字下げした見出しも）
        assert (ws / "rules" / "desk-kaizen" / "SKILL.md").is_file() and not (ws / "rules" / "factory-kaizen").exists()
        assert (ws / ".gitignore").read_text() == "/*\n!/rules/\n!/desk.toml"  # 設定を git に入れたまま
        assert (ws / "AGENTS.md").read_text() == "`desk.toml` の `drive.desk`。台帳は `.desk/ledger.jsonl`。スキル desk-kaizen（desk-dreaming-001）。別の道具の ~/.factory/config・${HOME}/.factory/x、自分の .factory-old。\n"  # ほかのパスは替えない
        led = json.loads((ws / ".desk" / "ledger.jsonl").read_text().splitlines()[0])
        assert led["file"] == "rules/desk-kaizen/SKILL.md" and led["quote"] == "factory-kaizen で出して" and led["to"] == "desk-dreaming-001"  # 原文は替えない
        assert any(o.startswith("移した: factory.toml") for o in out) and needs(ws) == [] and apply(ws) == ["移すものはない（今の版）"]
        put("factory.toml", "[drive]\nfactory = \"v\"\n")  # desk.toml がもうあれば上書きしない
        assert any(o.startswith("移していない") for o in apply(ws)) and 'desk = "u"' in (ws / "desk.toml").read_text() and needs(ws) == ["factory.toml"]
    with tempfile.TemporaryDirectory() as tmp:  # 2026-10-25: dreaming → desk-dreaming、factory-dreaming → desk-dreaming
        ws = Path(tmp)
        put = lambda rel, text: ((ws / rel).parent.mkdir(parents=True, exist_ok=True), (ws / rel).write_text(text))
        put("desk.toml", "")
        put("rules/dreaming/run.md", "- [ws-factory-dreaming-001] 朝に回す（factory-dreaming-001 より優先）。\n")
        put("AGENTS.md", "スキル `dreaming`（`/desk-tools:dreaming`、`../dreaming/run.md`）。記録は `.desk/dreaming/log/`（.desk/ の `dreaming/last_run`・`dreaming/backup/`）。\n")
        put(".desk/ledger.jsonl", json.dumps({"ts": "2026-10-25T00:00:00Z", "kind": "correction", "id": "c-0001", "quote": "dreaming して", "to": "ws-factory-dreaming-001", "by": "dreaming"}, ensure_ascii=False) + "\n")
        assert "rules/dreaming/run.md" in needs(ws)
        put(".desk/dreaming/last_run", "2026-10-24T20:00:00Z")
        out = apply(ws)
        assert re.sub(r"\A---\n.*?\n---\n\n", "", (ws / "rules" / "desk-dreaming" / "run.md").read_text(), flags=re.S) == "- 朝に回す（desk-dreaming-001 より優先）。\n" and not (ws / "rules" / "dreaming").exists()
        assert (ws / "AGENTS.md").read_text() == "スキル `desk-dreaming`（`/desk-tools:desk-dreaming`、`../desk-dreaming/run.md`）。記録は `.desk/dreaming/log/`（.desk/ の `dreaming/last_run`・`dreaming/backup/`）。\n"  # 記録のフォルダは替えない
        assert any(o.startswith("要判断: 定期の整理") for o in out)  # 前の名前で回していた（.desk/dreaming/ がある）
        led = json.loads((ws / ".desk" / "ledger.jsonl").read_text().splitlines()[0])
        assert (led["to"], led["quote"], led["by"]) == ("ws-desk-dreaming-001", "dreaming して", "dreaming")  # 原文と、書いた者の種類は替えない
        assert ledger.state(ws)[0]["c-0001"]["to"] == "rules/desk-dreaming/run.md"  # 台帳はファイルとして読む
        assert needs(ws) == [] and apply(ws) == ["移すものはない（今の版）"]
    with tempfile.TemporaryDirectory() as tmp:  # 2026-10-29: source-scout の上書き・名前・記録を desk-crawl に
        ws = Path(tmp)
        put = lambda rel, text: ((ws / rel).parent.mkdir(parents=True, exist_ok=True), (ws / rel).write_text(text))
        put("desk.toml", "")
        put("rules/source-scout/SKILL.md", "---\ndescription: 読む先\npaths: [source-scout/SKILL.md]\n---\n\n- 毎朝 `scout.py plan` を回す（source-scout-002 より優先）。\n")
        put("AGENTS.md", "スキル `source-scout`（`../source-scout/scripts/scout.py`）。記録は `.desk/scout/`。\n")
        put(".desk/scout/t/sources.json", json.dumps({"sources": {
            "slack:A": {"tier": "core", "mode": "filter", "notes": [{"id": "n1", "text": "x", "helpful": 1, "harmful": 0}]},
            "gmail:label:news": {"tier": "muted", "mode": "search"}, "wiki:123": {"tier": "candidate"}}, "notes": [], "next_note": 2,
            "applied": {"2026-10-27T07:00+09:00": {"lessons": [[0, "gmail:label:news", "Skip digests"], [1, "*", "x"]], "votes": [[0, "n1", True]], "changes": []}}}))
        put(".desk/scout/t/runs.jsonl", json.dumps({"id": "2026-10-27T07:00+09:00", "until": "2026-10-27T07:00+09:00",
            "reads": [{"source": "gmail:label:news", "ok": True}], "items": [{"url": "https://x/1", "used": True, "value": 0, "seen_in": ["slack:A", "gmail:label:news"]}],
            "misses": [{"source": "slack:A", "url": "https://x/2"}], "feedback": [{"url": "https://x/1", "value": 0}]}) + "\n")
        put(".desk/scout/t/plan.json", "{}")
        put(".desk/scout/.DS_Store", "x")  # 話題のほかのファイルが残っても、移し終えたら消す
        put(".desk/scout/u/runs.jsonl", json.dumps({"id": "r", "items": [{"url": "https://u/1", "used": True, "seen_in": ["slack:A"]},
            {"url": "https://u/2", "used": True, "value": 0, "seen_in": ["slack:A"]}], "feedback": [{"url": "https://u/1/", "value": 0}]}) + "\n")
        put("recipes/news/RECIPE.md", "---\ndescription: x\n---\n\n- `scout.py plan` を回す（[source-scout-002] より優先）。記録は `.desk/scout/`。\n")
        assert "rules/source-scout/SKILL.md" in needs(ws) and any(x.startswith(".desk/scout/") for x in needs(ws))
        out = apply(ws)
        assert (ws / "rules" / "desk-crawl" / "SKILL.md").read_text() == "---\ndescription: 読む先\npaths: [desk-crawl/SKILL.md]\n---\n\n- 毎朝 `crawl.py plan` を回す（desk-crawl-002 より優先）。\n"
        assert not (ws / "rules" / "source-scout").exists() and not (ws / ".desk" / "scout").exists() and list((ws / ".desk" / "migrate").glob("scout_*/t/runs.jsonl"))
        assert (ws / "AGENTS.md").read_text() == "スキル `desk-crawl`（`../desk-crawl/scripts/crawl.py`）。記録は `.desk/crawl/`。\n"
        reg = json.loads((ws / ".desk" / "crawl" / "t" / "sources.json").read_text())
        assert {k: v["tier"] for k, v in reg["sources"].items()} == {"slack:A": "follow", "gmail-search:label:news": "candidate", "wiki:123": "candidate"}, reg
        assert [n["id"] for n in reg["sources"]["slack:A"]["notes"]] == ["n1", "n2"] and "mode" not in reg["sources"]["slack:A"] and reg["next_note"] == 3
        assert reg["applied"]["2026-10-27T07:00+09:00"]["lessons"] == [[0, "gmail-search:label:news", "Skip digests"], [1, "*", "x"]]  # 当てた控えの先も替える
        run = json.loads((ws / ".desk" / "crawl" / "t" / "runs.jsonl").read_text())
        assert run["items"][0] == {"url": "https://x/1", "used": True, "seen_in": ["slack:A", "gmail-search:label:news"]} and "misses" not in run and "feedback" not in run, run  # used は残す（使われた済みの印）
        assert not (ws / ".desk" / "crawl" / "t" / "plan.json").exists()
        assert [i["used"] for i in json.loads((ws / ".desk" / "crawl" / "u" / "runs.jsonl").read_text())["items"]] == [True, True]
        assert (ws / "recipes" / "news" / "RECIPE.md").read_text().endswith("- `crawl.py plan` を回す（[desk-crawl-002] より優先）。記録は `.desk/crawl/`。\n")  # レシピの中の名前も替える
        assert any(o.startswith("要判断: 定期の集め") for o in out) and any("wiki:123" in o for o in out), out
        assert needs(ws) == [] and apply(ws) == ["移すものはない（今の版）"]
        put(".desk/scout/v/runs.jsonl", "{broken\n")  # 読めない話題は移さずに知らせ、ほかは止めない
        put(".desk/scout/w/sources.json", "[]")
        put("CLAUDE.md", "source-scout を使う。\n")
        out = apply(ws)
        assert all(any(o.startswith(f"要判断: .desk/scout/{t}/ を読めない") for o in out) and (ws / ".desk" / "scout" / t).is_dir() for t in "vw"), out
        assert (ws / "CLAUDE.md").read_text() == "desk-crawl を使う。\n" and any(p.read_text() == "source-scout を使う。\n" for p in (ws / ".desk" / "migrate").glob("*/CLAUDE.md"))
        shutil.rmtree(ws / ".desk" / "scout")
        put(".desk/scout/t/sources.json", "{}")  # 移す先がもうあれば、上書きしない
        assert any(o.startswith("移していない") for o in apply(ws)) and (ws / ".desk" / "scout" / "t").is_dir()
    with tempfile.TemporaryDirectory() as tmp:  # 整理を回していない（.desk/dreaming/ がない）なら、登録し直しは出さない
        ws = Path(tmp)
        (ws / "desk.toml").write_text("")
        (ws / "rules" / "dreaming").mkdir(parents=True)
        (ws / "rules" / "dreaming" / "run.md").write_text("x\n")
        out = apply(ws)
        assert (ws / "rules" / "desk-dreaming" / "run.md").is_file() and not any(o.startswith("要判断: 定期の整理") for o in out)
        (ws / ".desk" / "dreaming").mkdir(parents=True)
        (ws / "rules" / "dreaming").mkdir()  # 空のフォルダだけが残る（前の名前は何も残らない）
        assert apply(ws) == ["移すものはない（今の版）"]
    with tempfile.TemporaryDirectory() as tmp:  # 2026-10-27: ワークスペースの決まりの ID を外す
        ws = Path(tmp).resolve()
        put = lambda rel, text: ((ws / rel).parent.mkdir(parents=True, exist_ok=True), (ws / rel).write_text(text))
        put("desk.toml", "")
        fm = "---\ndescription: x\n---\n"
        put("rules/a.md", fm + "- [ws-slides-visual-001] 表は分ける。\n- [ws-deck-content-002] 結論を先に。\n[ws-deck-content-005] **まとまり**\n- 項。\n")
        put("rules/b.md", fm + "- [ws-deck-content-002] 結論を先に（写し）。\n- ws-slides-visual-001 と同じ。\n")  # 2 つのファイルにある ID と、角括弧なしの参照
        put("rules/slides-build/checks.py", "# [ws-slides-visual-001] を見る\n")
        put("Customers/acme/memory.md", "- [ws-memory-001] 敬称は様\n")
        put("rules/c.md", fm + "- [ws-slides-visual-007] 足した文。\n")
        rec = lambda **r: json.dumps({"ts": "2026-10-20T00:00:00Z", **r}, ensure_ascii=False)
        put(".desk/ledger.jsonl", "\n".join([
            rec(kind="correction", id="c-0001", deck="Customers/acme/d1", quote="表を分けて", to="ws-slides-visual-001", decided=True),
            rec(kind="correction", id="c-0002", deck="Customers/acme/d1", quote="結論", to="ws-deck-content-002"),
            rec(kind="correction", id="c-0003", deck="Customers/acme/d1", quote="消した決まり", to="ws-deck-content-003"),
            rec(kind="proposal", id="P0001", file="rules/a.md", old="", new="- [ws-deck-content-003] 消した。", rule="ws-deck-content-003"),
            rec(kind="correction", id="c-0004", deck="Customers/acme/d1", quote="どこにもない", to="ws-deck-content-004"),
            rec(kind="review", deck="Customers/acme/d1", rule="ws-memory-001", page="p1", result="直した", key="k1"),
            rec(kind="correction", id="c-0005", deck="Customers/acme/d1", quote="前の戻し先だけ", to="ws-deck-content-009"),  # 消した決まりが、前の戻し先とレビューの結果にだけ残る
            rec(kind="route", ref="c-0005", to="slides-visual-012"),
            rec(kind="review", deck="Customers/acme/d1", rule="ws-deck-content-009", page="p2", result="直した", key="k2"),
            rec(kind="proposal", id="P0002", src=[], why="試し", type="", file="rules/a.md", old="- [ws-deck-content-002] 結論を先に。", new="- [ws-deck-content-002] 結論を先に書く。", rule=""),  # 移行より前の、まだ当てていない提案
            rec(kind="proposal", id="P0003", src=[], why="試し", type="", file="rules/c.md", old="", new="- [ws-slides-visual-007] 足した文。", rule=""),  # 移行より前に当てた提案
            rec(kind="applied", ref="P0003", appended=True, prev={}),
            rec(kind="proposal", id="P0004", src=[], why="試し", type="", file="rules/b.md", old="", new="- [ws-deck-content-002] 手で消された文。", rule=""),  # 当てたあと、ユーザーが手で消した
            rec(kind="applied", ref="P0004", appended=True, prev={}),
            rec(kind="proposal", id="P0005", src=[], why="試し", type="", file="rules/c.md", old="", new="- [ws-slides-visual-020] まだ当てていない新しい決まり。", rule="ws-slides-visual-020")]) + "\n")  # 新しい ID を書き入れる、まだ当てていない提案
        assert {"rules/a.md（決まりの ID）", "台帳の ws-deck-content-002（決まりの ID。要判断）", "台帳の ws-deck-content-004（決まりの ID。要判断）"} <= set(needs(ws))
        before = {p: (ws / p).read_text() for p in ("rules/a.md", "rules/b.md", "rules/c.md", "Customers/acme/memory.md", ".desk/ledger.jsonl")}
        out = apply(ws)
        assert (ws / "rules" / "a.md").read_text() == fm + "- 表は分ける。\n- [ws-deck-content-002] 結論を先に。\n**まとまり**\n- 項。\n"  # 決められない ID は、決めるまで外さない
        assert (ws / "Customers" / "acme" / "memory.md").read_text() == "- 敬称は様\n" and "[ws-slides-visual-001]" in (ws / "rules" / "slides-build" / "checks.py").read_text()  # py は書き換えず、知らせる
        assert any("ws-deck-content-002 は、rules/a.md・rules/b.md の 2 つのファイル" in o for o in out) and any("ws-deck-content-004 は、どのファイルにも書いていない（消した決まり）" in o for o in out)
        assert not any("ws-deck-content-009" in o for o in out)  # 過去の記録だけの ID は、そのまま読む（要判断にしない）
        assert any(o.startswith("要判断: rules/b.md:5 が ws-slides-visual-001") for o in out) and any(o.startswith("要判断: rules/slides-build/checks.py:1 が ws-slides-visual-001") for o in out)
        cs, _, _, rv = ledger.state(ws)
        assert (cs["c-0001"]["to"], cs["c-0003"]["to"], rv[0]["rule"]) == ("rules/a.md", "rules/a.md", "Customers/acme/memory.md")  # 消した決まりは、書いた提案の変更先
        assert cs["c-0001"]["decided"] and cs["c-0002"]["to"] == "ws-deck-content-002"  # ユーザーが決めた印は残る。決めるまではつなぎ直さない
        lines = (ws / ".desk" / "ledger.jsonl").read_text().splitlines()
        assert lines[:15] == before[".desk/ledger.jsonl"].splitlines()  # 前の行は書き換えない
        hand = [(p, k) for p, k, _, _ in ledger.versions(ws)["rules/b.md"]]
        assert hand[0][1] == "手で直した" and ledger.state(ws)[1][hand[0][0]]["refs"] == ["P0004"] and ledger.state(ws)[1][hand[0][0]].get("base")  # 前の drift の分を、ID を外す前に残す
        assert "rules/a.md" not in {f for f, *_ in [(f,) for f in ledger.versions(ws)] if any(k == "手で直した" for _, k, _, _ in ledger.versions(ws)[f])}
        backup = next(x for x in (ws / ".desk" / "migrate").iterdir() if x.is_dir())
        assert all((backup / p).read_text() == t for p, t in before.items())  # 控えから戻せる
        again = (ws / ".desk" / "ledger.jsonl").read_text()
        assert not any(o.startswith(("台帳をつないだ", "決まりの ID を外した", "控え")) for o in apply(ws)) and (ws / ".desk" / "ledger.jsonl").read_text() == again  # 回し直しても変わらない
        try:
            relink_id(ws, "ws-deck-content-002", "rules/none.md")
            raise AssertionError("ないファイルに relink-id")
        except SystemExit:
            pass
        out = relink_id(ws, "ws-deck-content-002", "rules/a.md")
        assert "[ws-" not in (ws / "rules" / "a.md").read_text() + (ws / "rules" / "b.md").read_text() and ledger.state(ws)[0]["c-0002"]["to"] == "rules/a.md"
        assert relink_id(ws, "ws-deck-content-004", "戻さない")[0] == "台帳をつないだ: ws-deck-content-004 → 戻さない" and ledger.state(ws)[0]["c-0004"]["to"] == "戻さない"
        import contextlib, io
        cwd = os.getcwd()
        os.chdir(ws)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                ledger.main(["apply", "P0002"])  # 移行より前の提案も、ID を外した文で当たる
                assert "結論を先に書く。" in (ws / "rules" / "a.md").read_text()
                ledger.main(["undo", "P0002"])
                ledger.main(["undo", "P0003"])  # 移行より前に当てた提案も戻せる
                ledger.main(["apply", "P0005"])  # 新しい ID を書き入れる提案も、ID を外した文で当たる
                assert "- まだ当てていない新しい決まり。" in (ws / "rules" / "c.md").read_text() and "[ws-" not in (ws / "rules" / "c.md").read_text()
                ledger.main(["undo", "P0005"])
            assert (ws / "rules" / "c.md").read_text() == fm
        finally:
            os.chdir(cwd)
        assert needs(ws) == [] and ledger.drift(ws, quiet=True) == []  # ID を外したファイルは移行の版、ほかのファイル（py も）は初めの版がある
        assert {"移行", "初めの版", "手で直した"} <= {k for v in ledger.versions(ws).values() for _, k, _, _ in v}
        pid = next(p for p, kind, _, _ in ledger.versions(ws)["Customers/acme/memory.md"] if kind == "移行")
        cwd = os.getcwd()
        os.chdir(ws)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                ledger.main(["undo", pid])  # ID を外した版を戻せる
        finally:
            os.chdir(cwd)
        assert (ws / "Customers" / "acme" / "memory.md").read_text() == "- [ws-memory-001] 敬称は様\n"
    with tempfile.TemporaryDirectory() as tmp:  # 決められない ID だけが残り、初めの apply が早く返ったときも、relink-id が手で直した版と初めの版を残す
        ws = Path(tmp).resolve()
        put = lambda rel, text: ((ws / rel).parent.mkdir(parents=True, exist_ok=True), (ws / rel).write_text(text))
        put("desk.toml", "")
        fm = "---\ndescription: x\n---\n"
        put("rules/a.md", fm + "- [ws-deck-content-001] 写し。\n- 手で直した文。\n")
        put("rules/b.md", fm + "- [ws-deck-content-001] 写し。\n")
        put(".desk/ledger.jsonl", json.dumps({"ts": "2026-10-20T00:00:00Z", "kind": "proposal", "id": "P0001", "file": "rules/a.md", "old": "", "new": "- 当てたあと手で直された文。", "rule": "", "src": [], "why": "x", "type": ""}, ensure_ascii=False) + "\n"
            + json.dumps({"ts": "2026-10-20T00:00:00Z", "kind": "applied", "ref": "P0001", "appended": True, "prev": {}}) + "\n")
        out = apply(ws)
        assert all(o.startswith("要判断") for o in out) and not ledger.versions(ws)  # 早く返った（控えも版もない）
        relink_id(ws, "ws-deck-content-001", "rules/a.md")
        kinds = {f: [k for _, k, _, _ in v] for f, v in ledger.versions(ws).items()}
        assert kinds["rules/a.md"][0] == "手で直した" and "移行" in kinds["rules/a.md"] and "移行" in kinds["rules/b.md"] and ledger.drift(ws, quiet=True) == []
    with tempfile.TemporaryDirectory() as tmp:  # to-user: ワークスペースの desk.toml を個人の設定に移す
        ws, conf = Path(tmp, "ws").resolve(), Path(tmp, "home", ".desk.toml")
        (ws / ".desk" / "migrate").mkdir(parents=True)
        (ws / "desk.toml").write_text('# 頭\n[drive]\ndesk = "u"\n')
        (ws / ".desk" / "migrate" / "desk.toml").write_text("前に移したもの")
        os.environ["DESK_CONFIG"] = str(conf)
        out = to_user(ws)
        assert out[0].startswith(f"移した: desk.toml → {conf}") and not (ws / "desk.toml").exists() and desk.locate(ws) == (conf, ws) == desk.locate(tmp)
        assert desk.with_workspace('# 頭\n[drive]\ndesk = "u"\n', ws) == conf.read_text() and (ws / ".desk" / "migrate" / "desk.toml").read_text() == "前に移したもの"  # 前の控えを上書きしない
        assert to_user(ws)[0].startswith("移していない") and workspace(ws) == ws  # 2 回目は何もしない。上に desk.toml がなくても、個人の設定で見つかる
        (ws / "desk.toml").write_text("")
        assert to_user(ws)[0].startswith(f"移していない（{conf} がもうある") and (ws / "desk.toml").is_file()
        conf.unlink()
        (ws / OLD_CONF).write_text("")  # 前の版の factory.toml が残っている
        assert to_user(ws)[0].startswith("移していない（前の版") and not conf.exists()
        (ws / OLD_CONF).unlink()
        Path(tmp, "desk.toml").write_text("")  # 上に desk.toml がある: 移すと、中で開いたときにそちらが勝つ
        assert to_user(ws)[0].startswith("移していない（上の") and (ws / "desk.toml").is_file() and not conf.exists()
    RECIPES = True
    selftest_recipes()
    selftest_index()
    selftest_ledgers()
    print("selftest ok")


def selftest_ledgers():
    """2026-12-11: references.md と「出典の表」を references.json に、作った索引を消す。何度回してもよい。"""
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp)
        put = lambda rel, text: ((ws / rel).parent.mkdir(parents=True, exist_ok=True), (ws / rel).write_text(text))
        put("desk.toml", "")
        head = "| " + " | ".join(refs_md.SRC_COLS) + " |\n|" + "---|" * len(refs_md.SRC_COLS) + "\n"
        put("Customers/A/x/references.md", refs_md.HEAD + head
            + "| S1 | Regions | https://docs.example.com/regions | 公式 | 2026-10-01 | 2026-10-20 | 可 | 表 |\n"
            "| S2 |  | dahlia://meetings/mtg_01abc | 会議 | 不明 | 2026-10-21 | 不可 |  |\n| S3 | 口頭 | ユーザー（会話） | 推測 | 2099-01-01 | 2026-10-21 | 不可 |  |\n"
            "\n- [前の行](https://old.example.com) — 2026-09-01 に見た " + "あ" * 250 + "\n")
        put("Customers/A/x/構成案.md", "# 構成案\n\n## 出典の表\n\n| ID | 言うこと | 種類 | 出典 | 確認 |\n|---|---|---|---|---|\n"
            "| F1 | 東京で使える | 提供 | S1 の Regions の表 | 照合済 |\n| F2 | 48 件 | 数字 | S2 | 済 |\n| F3 | 3.2 倍 | 計算 | F2÷F4（48÷15） | 未 |\n"
            "| F4 | 15 件 | 数字 | S9 |  |\n| F5 | 4 つの型 | 見立て | - | - |\n\n## 流用元\n\n- なし\n")
        put("Internal/y/references.md", "- [M](https://m.example.com) — 前の形の台帳\n- 定例 Dahlia: mtg_01def\n")
        put("Internal/y/構成案.md", "## 出典の表\n\n| 値 | 出典 |\n|---|---|\n| 1 件 | M |\n")
        put("Internal/z/references.md", "- [N](https://n.example.com)\n")
        put("Internal/z/references.json", "{}\n")  # もうあるものは上書きしない
        put("Research/references.md", "## 前の索引から移したもの\n\n- [R](https://r.example.com) — 2026-10-22\n")
        put(refs_md.INDEX, "")
        assert refs_md.index(ws, today="2026-10-29") is not None and refs_md.generated(ws / refs_md.INDEX)
        old = {k for f in refs_md.ledgers(ws) for k in refs_md.keys(f.read_text())}
        assert {"mtg_01abc", "mtg_01def", "https://m.example.com"} <= old and any("出典の表" in x or "references.json" in x for x in needs(ws))
        out = apply(ws)
        j = json.loads((ws / "Customers/A/x/references.json").read_text())
        r, f = j["references"], j["facts"]
        assert j["apiVersion"] == "references/v1" and r["S1"] == {"title": "Regions", "location": "https://docs.example.com/regions", "category": "official", "public": True,
                                                                  "checkedAt": "2026-10-20", "updatedAt": "2026-10-01", "note": "表"}
        assert r["S2"]["title"] == "dahlia://meetings/mtg_01abc" and "updatedAt" not in r["S2"] and r["S2"]["public"] is False  # 空の名前は場所、「不明」は書かない
        assert "category" not in r["S3"] and "updatedAt" not in r["S3"]  # 知らない種類と先の日付は書かない
        assert r["L1"]["location"] == "https://old.example.com" and r["L1"]["title"].endswith("…") and len(r["L1"]["note"]) > 200 and r["L1"]["checkedAt"] == "2026-09-01"
        assert f["F1"] == {"claim": "東京で使える", "category": "availability", "basis": {"refs": ["S1"], "note": "S1 の Regions の表"}, "status": "verified"}
        assert f["F2"] == {"claim": "48 件", "category": "number", "basis": {"refs": ["S2"]}, "status": "checked"}
        assert f["F3"]["basis"] == {"refs": ["S2"], "note": "F2÷F4（48÷15）"} and f["F3"]["status"] == "unverified"  # 計算は使った事実の出典（F4 の S9 はない）
        assert "basis" not in f["F4"] and f["F5"] == {"claim": "4 つの型", "category": "hypothesis"}
        assert any("F4 の出典 S9 は references.md にない" in x and "F4 に出典がない" in x and "S3 の種類「推測」" in x for x in out), out
        assert (ws / "Customers/A/x/構成案.md").read_text() == "# 構成案\n\n## 出典の表\n\n" + MOVED_FACTS + "\n\n## 流用元\n\n- なし\n"
        bk = next((ws / ".desk" / "migrate").glob("references_md_*"))
        assert (bk / "Customers/A/x/references.md").is_file() and "| F1 |" in (bk / "Customers/A/x/構成案.md").read_text() and not (ws / "Customers/A/x/references.md").exists()
        y = json.loads((ws / "Internal/y/references.json").read_text())
        assert y["facts"] == {} and [v.get("location") for v in y["references"].values()] == ["https://m.example.com", "mtg_01def"]
        assert any("Internal/y" in x and "ID の列のない前の形" in x for x in out) and "| 1 件 | M |" in (ws / "Internal/y/構成案.md").read_text()  # 前の形の表は残す
        assert (ws / "Internal/z/references.json").read_text() == "{}\n" and (ws / "Internal/z/references.md").is_file() and any(x.startswith("要判断: Internal/z") for x in out)
        assert (ws / "Research/references.json").is_file() and not (ws / refs_md.INDEX).exists() and not (ws / ".desk" / "index.sha256").exists()
        assert any(x.startswith("消した: references_index.md") for x in out) and list((ws / ".desk" / "migrate").glob("references_index_*_generated.md"))
        new = {k for p in ws.rglob("references.json") for e in json.loads(p.read_text()).get("references", {}).values() for v in e.values() for k in refs_md.keys(str(v))}
        assert old - new <= {"https://n.example.com"}, old - new  # 前の台帳の URL と会議の ID は、どれも references.json にある（もうあるフォルダは移さない）
        again = apply(ws)
        assert again == [x for x in out if x.startswith("要判断: Internal/z")], again  # 2 回目は、決めていない要判断だけ
        (ws / "Internal/z/references.md").unlink()
        assert apply(ws) == ["移すものはない（今の版）"] and not needs(ws)
        put("Internal/w/構成案.md", "## 出典の表\n\n| ID | 言うこと | 種類 | 出典 | 確認 |\n|---|---|---|---|---|\n| F1 | a | 数字 | S1 | 済 |\n| F1 | b\\nc | 数字 | S1 | 済 |\n")
        assert any("事実の ID「F1」が重なる" in x for x in apply(ws)) and json.loads((ws / "Internal/w/references.json").read_text())["facts"]["F1"]["claim"] == "b\\nc"
        put("Internal/v/references.md", head + "| S1 | a | https://a.example.com | 公式 | 2026-02-30 | 2026-10-01 | 可 |  |\n| S1 | b | https://b.example.com | 公式 | 不明 | 2026-10-01 | 可 |  |\n")
        o = apply(ws)
        v = json.loads((ws / "Internal/v/references.json").read_text())["references"]
        assert set(v) == {"S1", "S1-2"} and "updatedAt" not in v["S1"] and any("S1-2 にした" in x for x in o), o  # 重なる ID は名前を替えて残す。ない日付は書かない
        assert ledger_errors({"references": {"S 1": {"title": ""}}, "facts": {"F1": {"basis": {"refs": ["S9"]}}}}) == ["ID「S 1」", "S 1 の title", "F1 の basis.refs S9"]
        for name, in_ledger, with_table in (("supplement", False, True), ("only-supplement", False, False), ("ledger-supplement", True, True),
                                           ("alias-supplement", False, True), ("fallback-supplement", False, True)):
            folder = ws / "Internal" / name
            folder.mkdir()
            (folder / "build").mkdir()
            (folder / "build/README_data.md").write_text("| 1,200 件 | data.json |\n")
            ref = "build/README_data.md"
            if name == "alias-supplement":
                alias = ws / "material-alias"
                alias.symlink_to(folder, target_is_directory=True)
                ref = str(alias / ref)
            elif name == "fallback-supplement":
                ref = "README_data.md"
            section = f"\n## 出典の表\n\n`{ref}` の数字も使う。\n"
            if with_table:
                section += "\n| ID | 言うこと | 種類 | 出典 | 確認 |\n|---|---|---|---|---|\n| F1 | 48 件 | 数字 | S1 | 済 |\n"
            (folder / "references.md").write_text(refs_md.HEAD + head + "| S1 | 元データ | build/data.csv | データ | 不明 | 不明 | 不可 |  |\n" + (section if in_ledger else ""))
            if not in_ledger:
                (folder / "構成案.md").write_text("# 構成案\n" + section)
            assert "1,200 件" in refs_md.facts_text(folder)
            before = {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
            later = ws / "Internal" / f"zz-after-{name}"
            later.mkdir()
            (later / "references.md").write_text("- [資料](https://example.com)\n")
            for _ in range(2):
                planned = next(line for line in ledger_plan(ws) if f"Internal/{name} の出典の表" in line)
                assert planned.startswith("要判断:") and "build/README_data.md" in planned, planned
                out = move_ledgers(ws)
                assert planned in out, out
                assert (later / "references.json").is_file() and not (later / "references.md").exists()
                assert planned in ledger_plan(ws)
                assert before == {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
        return ws / "Customers/A/x/references.json"


def selftest_index():
    """2026-10-29: 手で書いた references_index.md を分け、作るものにする。何度回してもよい。"""
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp)
        put = lambda rel, text: ((ws / rel).parent.mkdir(parents=True, exist_ok=True), (ws / rel).write_text(text))
        put("desk.toml", "")
        put("Customers/A/x/references.md", refs_md.HEAD + "| " + " | ".join(refs_md.SRC_COLS) + " |\n|" + "---|" * len(refs_md.SRC_COLS) + "\n"
            "| S1 | A の docs | https://docs.example.com/a | 公式 | 2026-10-01 | 2026-10-20 | 可 |  |\n| S2 | B | https://b.example.com | 記事 | 不明 | 2026-10-20 | 可 | p.2 |\n")
        put("Internal/y/references.md", "- [M](https://m.example.com) — 前の形の台帳\n")
        put(refs_md.INDEX, "# 参考資料の索引\n\n- 探すとき: `grep -n <語> references_index.md`。\n- 書き方: `- [資料名](URL) — 観点`\n"
            "- [前の行](https://pre.example.com) — 説明の中に差し込まれた行\n\n## 製品\n\n"
            "- [A docs](https://docs.example.com/a) — 【公開】・2026-10-20。観点: 表の形\n- [B](https://b.example.com) — 観点: 使い道が書いてある\n"
            "- [M](https://m.example.com)・[C](https://c.example.com) — 片方だけ台帳にある\n- [D（調査）](Research/d_20261020.md) — 【社内】。観点: 調べもの\n"
            "- 使わなかったもの: E（数字が古い）\n\n## Google Drive の置き場所（顧客のフォルダと、上げた資料）\n\n仕上げた資料を置く先。\n上げた資料は `- 上げた: <ローカルのフォルダ> → [<名前>](URL)` で足す。\n\n"
            "- A 社（`Customers/A/`）: [A](https://drive.google.com/drive/folders/AAAAAAAAAAAAAAAAAAAAAAAA)\n"
            "  - 上げた: `Customers/A/x` → [20261020_A](https://docs.google.com/presentation/d/BBBBBBBBBBBBBBBBBBBBBBBB/edit)\n\n"
            "## 会議\n\n`- [<顧客>: <会議の名前>](<会議の ID>) — 観点`\n- [A: 定例](Dahlia: mtg_01abc) — 【社内】・2026-10-21\n")
        before = (ws / refs_md.INDEX).read_text()
        drive, moved, dropped, skipped = index_plan(ws)
        assert [x for x in drive if x.strip()][-1].startswith("  - 上げた:") and [x[:6] for x in skipped] == ["# 参考資料", "- 探すとき", "- 書き方:", "上げた資料は", "`- [<顧"]  # 頭の説明と、前の雛形の書き方の例は移さない
        moved, dropped, stuck = settle(ws, moved, dropped, "2026-10-29")
        assert [x for _, x in dropped] == ["- [A docs](https://docs.example.com/a) — 【公開】・2026-10-20。観点: 表の形", "- [B](https://b.example.com) — 観点: 使い道が書いてある"] and not stuck
        assert {s: len(ls) for s, ls in moved.items()} == {"（見出しの前）": 1, "製品": 3, "会議": 1}, moved  # 台帳にない URL の行（片方だけある行も）と、場所のない行は移す
        assert any("references_index.md（手で書いた" in x for x in needs(ws))
        out = move_index(ws)
        assert [x.split(":")[0] for x in out] == ["控え", "移した", "移した", "消した", "作り直した"] and "使い道が空だった 1 行" in out[3], out
        assert any(p.read_text() == before for p in (ws / ".desk" / "migrate").glob("references_index_*[0-9].md"))
        d = (ws / DRIVE).read_text()
        assert d.startswith("# Google Drive の置き場所") and "  - 上げた: `Customers/A/x`" in d and "<名前>](URL)` で足す" not in d and d.rstrip().endswith(MARK)  # 前の雛形の書き方の例は写さない
        r = (ws / "Research" / "references.md").read_text()
        assert "### 製品" in r and all(s in r for s in ("- [M](https://m.example.com)・[C]", "- 使わなかったもの: E（数字が古い）", "mtg_01abc")) and "grep -n" not in r and r.rstrip().endswith(MARK)
        src = refs_md.sources((ws / "Customers/A/x/references.md").read_text())[1]
        assert src["S1"]["使い道"] == "【公開】・2026-10-20。観点: 表の形" and src["S2"]["使い道"] == "p.2"  # 空の使い道だけに写す
        (q := Path(tmp) / "w" / "Internal" / "q").mkdir(parents=True)
        (q / "references.md").write_text(refs_md.HEAD + "| " + " | ".join(refs_md.SRC_COLS) + " |\n|" + "---|" * len(refs_md.SRC_COLS) + "\n| S1 | W | https://w.example.org/Foo_(bar) | 記事 | 不明 | 2026-10-01 | 可 |  |\n")
        assert fill_uses(Path(tmp) / "w", ["- [W](https://w.example.org/Foo_(bar)) — 観点 W"]) == [("Internal/q/references.md", "S1", "観点 W")]  # 括弧のある URL のリンクも、切れ端を残さずに外して写す
        t = (ws / refs_md.INDEX).read_text()
        assert refs_md.generated(ws / refs_md.INDEX) and "- [A の docs](https://docs.example.com/a) — 公式・社外可・2026-10-20。【公開】・2026-10-20。観点: 表の形（Customers/A/x）" in t
        assert "- [M](https://m.example.com)・[C](https://c.example.com) — 片方だけ台帳にある（Research、Internal/y）" in t and "Google Drive" not in t.split("に作った）")[1]
        assert move_index(ws) == [] and not any("手で書いた" in x for x in needs(ws))  # 2 回目は何もしない（作った索引と台帳は、2026-12-11 の段が移す）
        dl = next((ws / ".desk" / "migrate").glob("*_dropped.md")).read_text()
        assert "## 使い道に写した台帳の行" in dl and "- Customers/A/x/references.md S1: 【公開】・2026-10-20。観点: 表の形" in dl and "## 移さなかった行" in dl and "- 探すとき:" in dl  # 戻すときに消す行と、移さなかった行
        (ws / DRIVE).write_text(d.replace("  - 上げた: `Customers/A/x`", "  - 上げた（直した）: `Customers/A/x`"))  # 人が 1 行直したあとに
        shutil.copy2(next((ws / ".desk" / "migrate").glob("references_index_*[0-9].md")), ws / refs_md.INDEX)  # 消す前に止まった apply か、控えを戻した
        again = move_index(ws)
        assert sum(x.startswith("移していない（もう移してある") for x in again) == 2 and refs_md.generated(ws / refs_md.INDEX), again  # 印があれば足さない
        assert (ws / DRIVE).read_text().count("- A 社") == 1 and (ws / "Research" / "references.md").read_text().count("使わなかったもの: E") == 1 and "### 製品" in r and (ws / "Research" / "references.md").read_text().count("## 前の索引から移したもの") == 1
        assert len(list((ws / ".desk" / "migrate").glob("*_dropped.md"))) == 2 and len(list((ws / ".desk" / "migrate").glob("references_index_*[0-9].md"))) == 2  # 同じ秒でも前の控えを上書きしない
        shutil.copy2(next((ws / ".desk" / "migrate").glob("references_index_*[0-9].md")), ws / refs_md.INDEX)
        put("Customers/A/x/references.md", refs_md.HEAD + "| " + " | ".join(refs_md.SRC_COLS) + " |\n|" + "---|" * len(refs_md.SRC_COLS) + "\n")  # 台帳の行を消したあとに回し直す
        out = move_index(ws)
        assert len(out) == 1 and out[0].startswith("要判断: references_index.md を分けていない") and not refs_md.generated(ws / refs_md.INDEX), out  # 印のある塊に足せないので、消さない
    with tempfile.TemporaryDirectory() as tmp:  # 台帳の文にあるだけの URL は索引に出ないので消さない。壊れたバイトの台帳でも止まらず、回し直しても重ねない
        ws = Path(tmp)
        put = lambda rel, text: ((ws / rel).parent.mkdir(parents=True, exist_ok=True), (ws / rel).write_text(text))
        put("desk.toml", "")
        put("Internal/y/references.md", "# references\n\n参考: https://p.example.com の記事\n\n1. [N](https://n.example.com) — 番号の箇条書き\n\n## 出典の表\n\n"
            "| ID | 言うこと | 種類 | 出典 | 確認 |\n|---|---|---|---|---|\n| F1 | https://z.example.com の 3 件 | 数字 | S1 | 済 |\n\n"
            f"- [L](https://l.example.com) — {'あ' * 300} https://tail.example.com\n\n| 資料 | 場所 |\n|---|---|\n| 定例の要点 {'い' * 210} | Dahlia: mtg_01late |\n")
        (ws / "Customers/B/x").mkdir(parents=True)
        bad = (refs_md.HEAD + "| " + " | ".join(refs_md.SRC_COLS) + " |\n|" + "---|" * len(refs_md.SRC_COLS) + "\n| S1 | Q | https://q.example.com | 記事 | 不明 | 2026-10-20 | 可 |  |\n").encode() + b"\xff\n"
        (ws / "Customers/B/x/references.md").write_bytes(bad)
        put(refs_md.INDEX, "# 参考資料の索引\n\n## 製品\n\n" + "".join(f"- [{c}](https://{c}.example.com) — 観点 {c}\n" for c in "pnzq") + "- [T](https://tail.example.com) — 切った行の後ろ\n"
            "- [A: 定例](Dahlia: mtg_01late) — 長い行の後ろの会議の ID\n1. [X](https://numbered.example.com) — 番号の箇条書き\n参考: https://para.example.com の記事\n+ [P](https://plus.example.com)\n\n"
            "## Google Drive の置き場所（顧客のフォルダと、上げた資料）\n\n- B 社: [B](https://drive.google.com/drive/folders/CCCCCCCCCCCCCCCCCCCCCCCC)\n")
        drive, moved, dropped, skipped = index_plan(ws)
        moved, dropped, stuck = settle(ws, moved, dropped, "2026-10-29")
        assert [x for _, x in dropped] == ["- [q](https://q.example.com) — 観点 q", "- [T](https://tail.example.com) — 切った行の後ろ", "- [A: 定例](Dahlia: mtg_01late) — 長い行の後ろの会議の ID"], dropped  # 長い行の後ろの URL と会議の ID も、索引に自分の行があるので見える
        assert [x[:5] for x in moved["製品"]] == ["- [p]", "- [n]", "- [z]", "1. [X", "参考: h", "+ [P]"], moved  # 地の文・番号の箇条書き・事実の表の URL は索引に出ない
        out = move_index(ws)
        assert "使い道が空だった 0 行" in out[3] and (ws / "Customers/B/x/references.md").read_bytes() == bad and refs_md.generated(ws / refs_md.INDEX), out  # 壊れたバイトの台帳には写さず、止まらない
        assert all(k in (ws / refs_md.INDEX).read_text() for k in ("mtg_01late", "q.example.com", "p.example.com", "tail.example.com", "numbered.example.com", "para.example.com", "plus.example.com"))  # 箇条書きでない行も、箇条書きにして移す
        assert "- 参考: https://para.example.com の記事" in (ws / "Research" / "references.md").read_text() and not any(x.startswith("要判断") for x in out)
        shutil.copy2(next((ws / ".desk" / "migrate").glob("references_index_*[0-9].md")), ws / refs_md.INDEX)  # 消す前に止まった apply か、控えを戻したあと
        again = move_index(ws)
        assert not any(x.startswith("移した:") for x in again) and refs_md.generated(ws / refs_md.INDEX), again  # 移した行はもう索引に出るので消すほうに入り、Drive は印で足さない
        assert (ws / DRIVE).read_text().count("- B 社:") == 1 and (ws / "Research" / "references.md").read_text().count("観点 p") == 1  # 同じ行を二度足さない
        old = next(p for p in (ws / ".desk" / "migrate").glob("references_index_*[0-9].md")).read_text()  # 塊を残したまま前の索引を戻し、行を足して回し直す
        put(refs_md.INDEX, old.replace("## 製品\n\n", "# 古い見出し\n\n## 製品\n\n- 使わなかったもの: 新しい行\n") + "- C 社: 場所はあとで\n")
        out = move_index(ws)
        lost = (ws / ".desk" / "migrate").glob("*_dropped.md")
        assert any(x.startswith("要判断: 前に移した塊") and "2 行" in x for x in out) and any("新しい行" in p.read_text() and "C 社" in p.read_text() and "# 古い見出し" in p.read_text() for p in lost), out  # どこにも残らずに消える行を作らない
    with tempfile.TemporaryDirectory() as tmp:  # 移した行で、索引の行に出る本文が替わっても、消した行の URL は見えたまま（R2・R3）
        ws = Path(tmp)
        put = lambda rel, text: ((ws / rel).parent.mkdir(parents=True, exist_ok=True), (ws / rel).write_text(text))
        put("desk.toml", "")
        put("Customers/A/x/references.md", refs_md.HEAD + "| " + " | ".join(refs_md.SRC_COLS) + " |\n|" + "---|" * len(refs_md.SRC_COLS) + "\n"
            "| S1 | A docs | https://a.example.com | 公式 | 不明 | 2026-10-01 | 可 | 図は https://c.example.com の p.2 |\n")
        put(refs_md.INDEX, "# 参考資料の索引\n\n## 製品\n\n- [C](https://c.example.com) — 観点 C\n- [A](https://a.example.com) — 【公開】・2026-10-20。https://d.example.com も\n")
        moved, dropped, stuck = settle(ws, *index_plan(ws)[1:3], "2026-10-29")
        assert [x for _, x in dropped] == ["- [C](https://c.example.com) — 観点 C"] and [x[:5] for x in moved["製品"]] == ["- [A]"]  # 使い道の中の c にも索引の行がある。d は台帳にないので移す
        assert move_index(ws) and "https://c.example.com" in (ws / refs_md.INDEX).read_text()  # A の行を移して a の行の本文が替わっても、c は見えたまま


def selftest_recipes():
    """2026-10-29: rules/ → recipes/。決まりはフォルダごとのレシピに、paths は step に、台帳と本文の前のパスは今のパスに。何度回してもよい。"""
    with tempfile.TemporaryDirectory() as t:  # rules/ から recipes/ へ移す md への変更案も、移したあとに当たり、当てた提案は戻せる（PR #57）
        import contextlib, io
        w = Path(t)
        (w / "desk.toml").write_text("")
        (w / "rules").mkdir()
        (w / "rules" / "a.md").write_text("---\ndescription: a\n---\n- Read rules/b.md\n")
        (w / "rules" / "b.md").write_text("---\ndescription: b\n---\n- Keep rules/a.md\n")
        (w / ".desk").mkdir()
        cwd = os.getcwd()
        try:
            os.chdir(w)
            with contextlib.redirect_stdout(io.StringIO()):
                ledger.main(["propose", "--file", "rules/a.md", "--old", "Read rules/b.md", "--new", "See rules/b.md", "--why", "試し"])
                ledger.main(["propose", "--file", "rules/b.md", "--old", "Keep rules/a.md", "--new", "Keep rules/a.md and more", "--why", "試し"])
                ids = {r["file"]: r["id"] for r in ledger.state(w)[1].values()}
                ledger.main(["apply", ids["rules/b.md"]])
            assert "recipes/" not in (w / "rules" / "a.md").read_text()
            apply(w)
            a_md, b_md = w / "recipes" / "a" / "RECIPE.md", w / "recipes" / "b" / "RECIPE.md"
            assert "Read recipes/b/RECIPE.md" in a_md.read_text() and "Keep recipes/a/RECIPE.md and more" in b_md.read_text(), (a_md.read_text(), b_md.read_text())
            with contextlib.redirect_stdout(io.StringIO()):
                ledger.main(["apply", ids["rules/a.md"]])
                ledger.main(["undo", ids["rules/b.md"]])
        finally:
            os.chdir(cwd)
        assert "See recipes/b/RECIPE.md" in a_md.read_text() and "- Keep recipes/a/RECIPE.md\n" in b_md.read_text() and "and more" not in b_md.read_text()  # 移した md への提案が当たり、当てた提案が戻る
    with tempfile.TemporaryDirectory() as tmp:  # 和文の名前は残し、つないだ名前がほかの名前と重なっても、1 つのレシピに 2 つを移さない
        ws = Path(tmp)
        for f in ("rules/顧客向け.md", "rules/x/顧客向け.md", "rules/a/b.md", "rules/c/b.md", "rules/a_b.md", "rules/---.md", "rules/cxo.md", "recipes/cxo/RECIPE.md", "rules/logo.png", "recipes/logo.png"):
            (ws / f).parent.mkdir(parents=True, exist_ok=True)
            (ws / f).write_text("x")
        dst = [d.relative_to(ws / "recipes").as_posix() for _, d in recipe_moves(ws)]
        assert len(set(dst)) == len(dst) and {"顧客向け/RECIPE.md", "x_顧客向け/RECIPE.md", "recipe/RECIPE.md", "cxo_2/RECIPE.md"} <= set(dst), dst  # 手で作った recipes/cxo/ とも重ねない
        (ws / "AGENTS.md").write_text("- 画像は rules/logo.png、決まりは rules/cxo.md\nrules/<名前>.md … 決まり（rules/README.md）\n")
        out = to_recipes(ws, ws / "backup")
        assert (ws / "AGENTS.md").read_text() == "- 画像は rules/logo.png、決まりは recipes/cxo_2/RECIPE.md\nrecipes/<名前>/RECIPE.md … 決まり（recipes/README.md）\n" and any("移していない" in x and "logo.png" in x for x in out)  # 移さなかったものの前のパスは書き換えない。前の雛形の置き場所は今の置き場所に
        assert any(x.startswith("要判断: AGENTS.md に前の rules/ のパスが残っている（- 画像は rules/logo.png") for x in out), out  # 書き換えなかった前のパスは知らせる
    with tempfile.TemporaryDirectory() as tmp:  # 決められない ID があれば、relink-id で決めるまで rules/ を移さない（relink-id は rules/ で ID を探す）
        ws = Path(tmp).resolve()
        (ws / "desk.toml").write_text("")
        for f in ("a.md", "b.md"):
            (ws / "rules").mkdir(exist_ok=True)
            (ws / "rules" / f).write_text("---\ndescription: x\n---\n- [ws-example-001] 残す\n")
        cwd = os.getcwd()
        os.chdir(ws)
        try:
            out = apply(ws)
            assert (ws / "rules" / "a.md").is_file() and any("relink-id のあと" in x for x in out), out
            relink_id(ws, "ws-example-001", "rules/a.md")
            apply(ws)
        finally:
            os.chdir(cwd)
        assert not (ws / "rules").exists() and "ws-example-001" not in (ws / "recipes" / "a" / "RECIPE.md").read_text() + (ws / "recipes" / "b" / "RECIPE.md").read_text()
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp).resolve()
        (ws / "desk.toml").write_text("")
        r = ws / "rules"
        files = {"slides-build/visual.md": "---\ndescription: 見た目\npaths: [slides-build/visual.md]\n---\n- 16pt\n",
                 "deck-practices/materials.md": "---\ndescription: 道具\npaths:\n  - deck-practices/materials.md\n  - deck-research/sources.md\ntargets: [slides]\n---\n- Glean\n",
                 "deck-practices/content.md": "---\ndescription: 中身\npaths: [deck-practices/content.md, slides-build/visual.md]\n---\n- 主張\n",
                 "deck-review/visual.md": "---\ndescription: レビューの見た目\npaths: [deck-review/prompt_slides.md]\n---\n- 観点\n",
                 "docs-build/templates.md": "---\ndescription: PoC の計画書\npaths: [docs-build/templates.md]\n---\n- 章立て\n",
                 "deck-practices/content_internal.md": "---\ndescription: 社内の資料\npaths: [deck-practices/content_internal.md]\n---\n- 社内\n",
                 "account_plan.md": "---\ndescription: Account Plan\naudience: [社内向け]\n---\n- 章\n",
                 "slides-build/checks.py": "def slides(p, r):\n    pass\n", "docs-build/templates/poc/doc.md": "# PoC\n", "README.md": "# rules/\n", "slides-build/logo.png": "png"}
        for f, x in files.items():
            (r / f).parent.mkdir(parents=True, exist_ok=True)
            (r / f).write_text(x)
        (ws / "AGENTS.md").write_text("- 決まりは `rules/` に置く。点検は `rules/slides-build/checks.py`。ドキュメントの点検は `rules/docs-build/checks.py`。\n")
        (ws / ".gitignore").write_text("/*\n!/rules/\n")
        deck = ws / "Customers" / "acme" / "d"
        deck.mkdir(parents=True)
        (deck / "構成案.md").write_text("- **使う決まり:** rules/account_plan.md\n- 前は rules/account_plan.md の章立てで作った。\n")
        (deck.parent / "e").mkdir()
        (deck.parent / "e" / "構成案.md").write_bytes("- **使う決まり:** rules/account_plan.md\n- 欠けた字（".encode() + b"\xbc\x89\n")  # 壊れたバイトがあっても止まらず、そのバイトのまま書き戻す
        (ws / "Customers" / "acme" / "memory.md").write_text("- 訳は rules/slides-build/visual.md の書体\n")
        led = ws / ".desk" / "ledger.jsonl"
        led.parent.mkdir()
        led.write_text(json.dumps({"ts": "2026-10-28T00:00:00Z", "kind": "correction", "id": "c-0001", "deck": "Customers/acme/d", "quote": "rules/slides-build/visual.md のとおり",
                                   "fix": "x", "to": "rules/slides-build/visual.md", "check": "レビュー", "decided": True}, ensure_ascii=False) + "\n")
        cwd = os.getcwd()
        os.chdir(ws)
        try:
            assert any("recipes/ へ" in x for x in needs(ws))
            out = apply(ws)
        finally:
            os.chdir(cwd)
        rc = ws / "recipes"
        got = {str(p.relative_to(rc)) for p in rc.rglob("*") if p.is_file()}
        assert got == {"materials/RECIPE.md", "content/RECIPE.md", "deck_review_visual/RECIPE.md", "slides_build_visual/RECIPE.md", "account_plan/RECIPE.md",
                       "slide_checks/checks.py", "doc_templates/templates/poc/doc.md", "slides-build/logo.png", "README.md", "docs_build_templates/RECIPE.md", "content_internal/RECIPE.md"}, got  # 同じ名前（visual）は、フォルダの名前もつなぐ
        front = lambda f: desk.front((rc / f / "RECIPE.md").read_text())
        assert front("slides_build_visual")["step"] == "build" and front("materials")["step"] == "gather" and front("materials")["targets"] == ["slides"]  # どのファイルも同じ作業なら step に
        assert "step" not in front("content") and "step" not in front("deck_review_visual") and "paths" not in front("content")  # 作業がまたがるもの・レビューは書かない（資料を作るどの作業でも）
        assert front("account_plan")["per_material"] == front("content_internal")["per_material"] == "true" and not (ws / "rules").exists()  # 資料の種類ごとのファイルへの足しも、資料ごとに選ぶ  # paths のなかったものは資料ごとに選ぶ。rules/ は残らない
        assert "recipes/slide_checks/checks.py" in (ws / "AGENTS.md").read_text() and "recipes/doc_checks/checks.py" in (ws / "AGENTS.md").read_text() and "`recipes/` に置く" in (ws / "AGENTS.md").read_text() and "!/recipes/" in (ws / ".gitignore").read_text()
        assert (deck.parent / "e" / "構成案.md").read_bytes() == "- **使う決まり:** recipes/account_plan/RECIPE.md\n- 欠けた字（".encode() + b"\xbc\x89\n"
        assert (deck / "構成案.md").read_text() == "- **使う決まり:** recipes/account_plan/RECIPE.md\n- 前は rules/account_plan.md の章立てで作った。\n" and "recipes/slides_build_visual/RECIPE.md" in (ws / "Customers" / "acme" / "memory.md").read_text()
        c = ledger.state(ws)[0]["c-0001"]
        assert c["to"] == "recipes/slides_build_visual/RECIPE.md" and c["quote"] == "rules/slides-build/visual.md のとおり" and c["decided"]  # 台帳の戻し先はつながる。ユーザーの言葉はそのまま
        assert ledger.drift(ws, quiet=True) == [] and any("目的ごとにまとめ直す" in x for x in out) and "要判断: recipes/slides-build/logo.png はレシピのフォルダの外にある。使うレシピのフォルダへ移し、RECIPE.md の中のパスを直す" in out and not needs(ws)  # 書き換えたものは版になり、もう移すものはない
        assert apply(ws) == ["移すものはない（今の版）"]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    ws = workspace()
    if not ws:
        sys.exit("desk.toml も factory.toml も見つからない。ワークスペースの中で回す")
    if a in ([], ["check"]):
        moves, edit, split, ws_map = plan(ws)
        ids, new, open_ = ws_ids(ws)
        heads = fronts(ws, {s for s, _ in moves})
        data = [f"移す: {s.relative_to(ws)} → {d.relative_to(ws)}" for s, d in data_moves(ws)] + ["（台帳の書き換えは、.desk/ に移したあとの check で出る）"] * (ws / OLD_DIR).is_dir()
        data += [f"移す: {s.relative_to(ws)}/ → {d.relative_to(ws)}/（状態・種類・mode を desk-crawl の形に）" for s, d in scout_moves(ws)]
        if ip := index_plan(ws):
            moved, dropped, stuck = settle(ws, ip[1], ip[2], time.strftime("%Y-%m-%d"))
            data.append(f"分ける: {refs_md.INDEX}（手で書いた前の形）。Drive の節 {sum(bool(x.strip()) for x in ip[0])} 行は {DRIVE} に、作り直した索引に出ない {sum(map(len, moved.values()))} 行は "
                        f"Research/references.md に移し、同じ出典が出る {len(dropped)} 行と、頭の説明・書き方の例 {len(ip[3])} 行は消して（一覧に残す）、refs.py index で作り直す"
                        + (f"。要判断: 消すと見えなくなるのに移せない行が {len(stuck)} 行" if stuck else ""))
        data += ledger_plan(ws)
        data += [f"消す: {refs_md.INDEX}（作った索引。もう使わない。.desk/migrate/ に控える）"] * bool(ip or (ws / refs_md.INDEX).is_file() and refs_md.generated(ws / refs_md.INDEX))
        print("\n".join(data + [f"移す: {s.relative_to(ws)} → {d.relative_to(ws)}" for s, d in moves] + [f"書き換える: {p.relative_to(ws)}{changed(p, ws_map)}" for p in edit]
                        + [f"frontmatter を足す: {p.relative_to(ws)}" for p, h in heads if h] + by_hand(ws, heads)
                        + [f"要判断（apply のあと）: rules/{k} は {v} に分けた" for k, v in split if (moves or edit) and not RECIPES]
                        + [f"台帳を合わせる: {i} の変更先 {a} → {b}" for i, a, b, _ in relinks(ws) if b] + asks(relinks(ws))
                        + [f"決まりの ID を外す: {p.relative_to(ws)}（{len(WS_ID.findall(t)) - len(WS_ID.findall(n))} 個）" for p, t, n in strip_plan(ws, ids)]
                        + [f"台帳をつなぐ: {x} → {f}" for x, f in sorted(new.items())] + id_asks(ws, ids, open_)
                        + [f"移す（recipes/ へ）: {s.relative_to(ws)} → {d.relative_to(ws)}" for s, d in recipe_moves(ws)] + stale_asks(ws) + ledger_asks(ws)) or "移すものはない（今の版）")  # 書き換えずに残る前の参照も、決めるまで出し続ける（desk-init の doctor.py が check で見る）
    elif a in (["kumu"], ["kumu", "--apply"]):
        print("\n".join(kumu_migrate(ws, apply="--apply" in a)))
    elif a == ["apply"]:
        print("\n".join(apply(ws)))
    elif len(a) == 3 and a[0] == "relink":
        print("\n".join(decide(ws, a[1], a[2])))
    elif len(a) == 3 and a[0] == "relink-id":
        print("\n".join(relink_id(ws, a[1], a[2])))
    elif a == ["to-user"]:
        print("\n".join(to_user(ws)))
    else:
        sys.exit(__doc__)
