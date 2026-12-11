# スライドの道具を kumu に移す（計画）

状態: 実装済み（2026-12-10）。2026-12-11 に kumu 0.5.3 に上げ、出典と事実の台帳を `references.json` にした（§9）。確認した範囲と未確認の範囲は §8。決めたことは [decisions.md](decisions.md) の 2026-12-10。

## 1. 目的

スライドを組む道具（`build-slides`）を、[mats16/kumu](https://github.com/mats16/kumu) の `kumu-slides` に置き換える。kumu の仕組みに乗せ、ai-desktools で持つものを減らしていく。

- kumu が持つもの: ページの JSON（`slides/v1`）、部品、テーマ、composer、組版、lint、画像での確認、Google Slides で組むこと。
- ai-desktools に残すもの: 手順（`deck-workflow`・`deck-review`）、内容（`deck-writing`）、見た目の原則（`deck-design`）、集めること、指摘から学ぶこと、ワークスペース。
- 対象にしないもの: Unity Catalog の connection を通した Google の呼び出し（`[uc_connections]`）。いまは使われていない。kumu は `GOOGLE_OAUTH_ACCESS_TOKEN` か ADC で呼ぶので、kumu で組むスライドは connection を通らない。

## 2. 形

- **kumu のスキルを同梱する。** 動作を確かめるあいだは、desk-tools を入れるだけでスライドを作れるようにする。あとで kumu のリポジトリをプラグイン・パッケージにして配る形（同梱しない形）に移ることもある。
- **バイナリは入れておかない。** `kumu-slides` の `references/install.md` に従い、エージェントが環境にある道具（uv・pipx・npm・Bun・スタンドアロンのインストーラー）を選んで自分で入れる。既存のインストールを変えずに動かす場合は `uvx --from kumu==0.5.1 kumu` などを使う。
- **スキルと CLI のバージョンをそろえる。** 同梱するスキルはリリースのタグに固定するので、エージェントが使う CLI もそのバージョンにする。すでに別のバージョンの kumu が入っていても上書きせず、そのバージョンを指定して動かす（`uvx kumu==<バージョン>` など）。この案内は kumu のスキルの中に書く（§4 の段取り 0）。
- **取り込み方は yomiyasu と同じ。** kumu の `skills/` を、リリースのタグで `vendor/kumu/` に `git subtree --squash` で入れる。`tests/skills/check.py --sync` が `vendor/kumu/kumu-slides` と `vendor/kumu/kumu-slides-composers` を `skills/` の下にそのまま写し、`check.py` は写しが `vendor/` と同じかを見る。中は直さない。直したいことは kumu に出す（§6）。
- **入れるのは `kumu-slides` と `kumu-slides-composers` だけ。** `kumu-docs` は入れず、文書は `build-docs` のまま（§7）。
- **`build-slides` はなくす。** 呼ぶ側は `kumu-slides` を名前で呼ぶ。古いビルダーの記録（`wording.json` のスライドの分、`shots.json`、組んだリビジョンの印）を求める箇所も一緒になくす（§3・§4）。

## 3. いまの build-slides の中身の行き先

| いまあるもの | 行き先 |
|---|---|
| `build_slides.py` の `new`・`plan`・`build`・`lint`・`schema`・`resolve`・`dry` | `kumu new`・`plan`・`build`・`lint`・`schema`・`render`。`dry` と `resolve` は `kumu lint` と `kumu render` で代える |
| `build_slides.py wording`（日本語の点検）と `check_slides.py wording`（保存した資料との照合） | 2 つの事実に分けて代える（下の「渡す前に確かめること」）。`wording.json` のスライドの分はなくす |
| `build_slides.py patch`・`upgrade`・`merge`・`stats` | なくす。`merge` は pages.py のためのもので、kumu は JSON だけなので要らない。`stats`（`.desk/spec_raw.jsonl`）は形の外の書き方を数えるもので、kumu には形の外の書き方がない |
| `build_slides.py themes`・`theme`、`template.py`、`skills/build-slides/themes/`、`[slides.templates]` | kumu のテーマ（組み込みの `blue`・`navy`・`white`、`theme_file`）。会社のテンプレートは `kumu inspect`（`kumu-slides` の theme-from-deck）でテーマのファイルにする |
| `desk.toml` の `brand.copyright` と会社名（スライドの分） | ワークスペースのテーマのファイルの `copyright`・`company`（テーマに書けば、フラグや設定より強く効く）。人ごとの値なら `~/.kumu/config.json`。kumu はプロジェクトの設定を探さないので、ワークスペースごとの値はテーマに書く |
| `lint.py` が名指しする決まりの ID（約 50） | `deck-design` は見た目の原則を残し、JSON のキー・測れる既定値は kumu に任せる。kumu にない点検を実装済みと書かず、見直す観点として残す。`ledger.py trace` の点検とのつながりは、kumu が拾う決まりでは切れる |
| `check_slides.py check`・`thumb`（組んだあとの画像と lint。md で 30 か所以上） | `kumu thumbnails`・`kumu compare`・`kumu lint`。kumu で組んだデッキに、古いビルダーの印や `shots.json` を求めない |
| `check_slides.py pages`・`export`・`keep`・`jp`（kumu で組んでいないデッキを読む、流用する） | 残す。`deck-workflow` の `scripts/` に、この 4 つだけの小さなスクリプトとして移す（§4 の段取り 3） |
| 共有コード（`SHARED` で `build-slides` が持ち主） | `gapi.py`・`brand.py`・`textlint.py`・`wording.py` は `build-docs`、`sheet.py` は `deck-review`、`notes.py` は `build-vids` を持ち主にする。`COPIES` の `build-docs/assets/gcp` は `build-docs` のものにして、項目を消す |
| `lint.py`・`slides.py`・`box_pad.py`・`gslides.py` と `samples/`、`tests/render/`、`legacy.md` ほかの md | なくす（kumu が自分のテストを持つ）。残すスクリプトが使う関数は、そのスクリプトに写す |

### 渡す前に確かめること（deck-flow-023・deck-review-019・slides-lint-035）

いまは `flow.py` の手順 10 が `wording.json` の `last`（日本語の点検）と `saved`（保存した資料との照合）を読み、どちらも 「済み」 でなければ渡さない（`deck-workflow/scripts/flow.py` の `wording()`）。kumu はこの記録を書かないので、そのままでは kumu で組んだスライドがいつまでも 「未実施」 になる。次の 2 つに分けて代える。

1. **日本語の決まり**: 最後の `deck.json` に `kumu lint` をかけ、error が 0 であること。いまの `wording.py` にある「未判断・残す・聞く」の数、書き直しの上限、意味の変わる恐れの確認（deck-review-018 の `before.md` との差分とは別のもの）は、kumu の lint にない。kumu に足すか、なくすかを段取り 4 で決める。
2. **確かめた原稿が保存した資料に入っていること**: `kumu plan <URL> deck.json` が、組み直すページも、画面での修正もないと出すこと。kumu の `build` は、画面で直されたページを appProperties（`kumu_slide_revision`）で見つける。スピーカーノートの直しも `plan` に出るかは確かめる（§5）。

`flow.py` は記録を持たない形にする。スライドのフォルダ（`build/deck.json` が `slides/v1`）では、手順 10 にこの 2 つのコマンドを出し、渡す前にエージェントが回して結果を返事に書く。ドキュメントは今のまま（`docs.py wording` が `wording.json` を書き、`flow.py` が読む）。

## 4. 段取り

1 つのブランチで段ごとにコミットし、main には全部そろってから入れる（スタックの PR でもよい）。`kumu-slides` と `build-slides` が両方出ている状態で main に入れると、2 つが同じ依頼を取り合うため。

0. **対応バージョンの案内**: v0.5.1 を固定する。同梱元は変えず、`check.py --sync` が配布コピーの入口と導入手順に案内を足す。未導入・一致・不一致を扱い、別のバージョンを上書きしない（ユーザーが了承）。
1. **取り込む**
   - kumu v0.5.1 の 2 スキルと LICENSE を `vendor/kumu` にスナップショットとして取り込む。`source.json` にリポジトリ・タグ・完全なコミット ID・CLI バージョンを記録する。今回は自動コミットを作る subtree は使わない。
   - `check.py`: `vendor/kumu/` の 2 つのスキルを `skills/` に写す（`--sync`）。写しが同じかを見る。この 2 つはスキルの形の点検から外す（いまの点検では、複数行の `description: >-`、`references/` の中を名前だけで指すリンク、`../kumu-slides-composers/` へのリンク、`google-slides.md` というファイル名が引っかかる）。selftest を足す。
   - `vendor/kumu/` の `LICENSE`（MIT）を写しにも入れる。
2. **共有コードの持ち主を移す**: `desk-init` の `desk.py` の `SHARED`・`COPIES` を §3 のとおりにし、`check.py --sync`。
3. **`check_slides.py` を分ける**: `pages`・`export`・`keep`・`jp` だけを `deck-workflow` の `scripts/` に移す。依存は `gapi.py`（写し）と、`lint.py` の数個の関数（`flatten`・`ptext`・`paras`・`cells`・`note_text`。スクリプトに写す）だけにする。`build_slides.py` を subprocess で呼ぶ箇所（`unbuilt()`）、組んだリビジョンの印、`/tmp/.../shots.json` は持ち込まない。`check`・`thumb`・`wording` は kumu で代えるので移さない。
4. **渡す前の確認を kumu に合わせる**（§3 の「渡す前に確かめること」）: `flow.py` の `wording()` をスライドとドキュメントで分け、selftest を直す。deck-flow-023・deck-review-018・deck-review-019・slides-lint-035 の本文と、`deck-workflow` の `progress.md`・`slides_steps.md`（手順 8〜10）、`deck-review` の `SKILL.md`（手順 6〜7）・`fix.md` をそろえる。`wording.py` の機能のうち kumu にないものは、kumu に出すかなくすかを決める。
5. **ほかのスキルの md を書き換える**: `build_slides.py`・`check_slides.py`・`build-slides` を名指ししている md（約 30 ファイル）。多いのは `deck-workflow`（`SKILL.md`・`slides_steps.md`・`reuse.md`・`prompt_pages.md`・`drive.md`）、`deck-review`（`SKILL.md`・`prompt_fix.md`・`fix.md`・`prompt_sources.md`）、`deck-design`（`slides.md`・`slides_patterns.md`）、`desk-init`（`SKILL.md`・`doctor.md`）、`desk-feedback`（`routing.md`）、`desk-dreaming`（`run.md`）、`build-vids`（`voice.md`）、`build-docs`。ページを書く子の依頼文（`prompt_pages.md`）は、ページの JSON の書き方を `kumu-slides` の components と authoring で読むようにする。
6. **`deck-design` を kumu に合わせる**: 部品の名前を kumu の部品にそろえる。測れる値（大きさ・余白）は、kumu の composer の既定値にできるものを kumu に出す。
7. **`desk-init`**: doctor は `kumu --version` を見て、なければ「スライドを組むときにエージェントが入れる」と知らせる（止めない）。同梱したスキルと違うバージョンなら、そのことも知らせる。`init.py` の `desk.toml` のひな形から、スライドだけの項目を外す。
8. **`build-slides` を消す**: スキルのフォルダ、`tests/render/`、CI の手順。`desk-migrate` の `migrate.py` の `RESTRUCTURE`（`build-slides` → `kumu-slides`）、`desk.py` の `TRIGGERS`（`build` と `make` に `kumu-slides/*`）、`check.py` のなくした名前（`build-slides`・`build_slides.py`・`check_slides.py`）、README・AGENTS.md・`docs/development.md` の表。
9. **`desk-migrate`**: ワークスペースの `themes/slides/` と `[slides.templates]` を kumu のテーマのファイルにする手順、`brand.copyright` をテーマに移す手順。古いデッキは移さない（§7）。

## 5. 確かめる

- `python3 tests/skills/check.py` が 「スキルの形: 問題なし」。`sandbox/` で全部の selftest が `selftest ok`。
- **kumu のバージョン**: sandbox で 3 つの場合を回す（Claude Code・Codex・pi）。
  - kumu がない: エージェントが `install.md` を読んで、同梱したスキルのバージョンを入れられる。
  - 同じバージョンがある: そのまま使う。
  - 別のバージョンがある: 上書きせず、同梱したスキルのバージョンで動かす。
- pi と Codex で `kumu-slides` と `kumu-slides-composers` が出る（frontmatter が複数行の `>-` なので。pi は YAML として読めないスキルを黙って飛ばす）。
- **残すスクリプト**: `deck-workflow` の新しいスクリプトを、そのスキルだけを置いた場所で `--selftest` に通す（`build-slides` のファイルを import しない）。`pages`・`export`・`keep`・`jp` を、kumu で組んでいないテストのデッキにかけて動かす。
- **渡す前の確認**: kumu で組んだテストのデッキで、`flow.py` の手順 10 が 「未実施」 のまま止まらず、2 つのコマンドを出す。次の場合に `kumu plan` が直しを見つけるかを見る。
  - 確かめたあとにページの JSON を変えた。
  - スピーカーノートだけを変えた。
  - 画面で直した。
  - 組んでいない直しがある。
- **ドキュメントは変わらない**: `docs.py wording` と、`flow.py` のドキュメントの手順 10 が今のまま動く。
- `docs/fixtures/` のプロンプトを、会話の文脈を持たない子に渡し、`deck-workflow` から `kumu-slides` に進んで、部品を選べるか。
- テストの Drive のフォルダで、12 枚ほどのスライドを手順 1〜11 で通して作る（Claude Code・pi）。レビューと、渡したあとの修正（`kumu build` で変わったページだけ組み直す）も通す。

## 6. kumu に出すこと

段取り 0 は配布コピーへの案内の追加で満たす。上流に同じ案内が入ったら追加部分を外す。以下は今後、上流に提案する候補。今回は外部の Issue は作らない。

- ほかのスキルへのリンク（`../kumu-slides-composers/SKILL.md` など 6 か所）を、名前で呼ぶ形にする（スキルを 1 つずつ配る環境のため）。
- `lint.py`・`wording.py`・yomiyasu が拾って、kumu の lint が拾わない点検（段取り 4〜6 で洗い出す）。
- kumu のリポジトリを、Claude Code のプラグイン（Codex も読む）と pi のパッケージにする（同梱をやめるとき）。

## 7. 採用した判断と今後の範囲

- **古いデッキ**: 自動で移さない。必要になったら JSON を書き直して別のデッキに組む。既存の資料とコメントを残し、既存 URL の置き換えはユーザーに確認する。
- **渡す前の確認**: `flow.py` はコマンドを案内し、成功と判定しない。最後にエージェントが全文 lint と plan を回して結果を報告する。
- **kumu にない旧 wording の記録と書き直しの上限**: スライドでは廃止する。日本語の見直しと、直す前後の意味の変化の確認はレビューに残し、判断待ちはレビューの表に残す。Docs の `wording.json` は維持する。
- **`kumu-docs`**: `build-docs` も同じやり方で移すか。スライドを移し終えてから決める。
- **Genie Code**: kumu のバイナリ（Linux x64）と、エージェントが自分で入れる手順が動くかは確かめていない。

## 8. 実装した形と確認結果（2026-12-10）

- `vendor/kumu/source.json` は v0.5.1、コミット `3b528a568bab9801ab2ff8ae51547b842a2a358a` を記録する。上流の 2 スキルと LICENSE は変更しない。`check.py --sync` が配布コピーと固定バージョンの導入案内を作り、欠落・追加・書き換えを点検する。バイナリは同梱も導入もしていない。
- 共有コードの持ち主は §3 のとおりに移した。旧 builder と画像テストは削除した。既存資料の操作は独立した `slides.py`（pages・text・export・keep・jp）にした。text はレビュー用に保存済みの図形・表・グループ・ノートの文字を取る。
- `migrate.py kumu` は参照を書き換える案を出し、`--apply` で控えを取って適用する別の段にした。既存の移行を保ち、旧 JSON・テーマ・設定・台帳の履歴を機械的に変換しない。
- 渡す前の plan は、rebuild・frozen・theme・notes・screen が空、remove・moves が 0、composer の変更なしを求める。不明・null・コマンド失敗は成功にしない。ノートだけの変更も含む。
- Python 3.11 の selftest は 51 本が成功した。未導入・一致・不一致の doctor 分岐、生成コピーの改変、Docs の既存判定、kumu 資料に古い wording 記録を要求しないことを含む。最終確認でも 51/51 が `selftest ok`。`check.py` は「スキルの形: 問題なし」、`git diff --check` は出力なし。
- 同梱の最小例 4 ページは lint の error 0・warn 2、ローカル描画成功。warn は上流のサンプルの余白と強調色の多さで、配布コピーは直していない。
- 一時 Drive フォルダで 4 ページを新規作成し、Google lint・画像取得・plan による一致、JSON 変更の検出と build、ノートだけの変更の検出と build、API で入れた変更の screen 検出が成功した。Google の 4 ページの一覧画像も確認した。テスト資料とフォルダはゴミ箱へ移した。テスト用 copyright を明示した（仮の Example のままでは kumu が公開を拒否する）。
- 文脈を渡さない Claude Code の Opus 5.5・medium の子に fixture 02 を実行させた。バージョン照合、Gantt の作成、lint error 0・warn 1、ローカル画像確認が成功した。表紙なしの warn は依頼に沿うため残した。見つかった旧 Gantt のキーへの参照は原則を示す文に直した。この 1 件は `kumu-slides` を明示した依頼であり、全手順の自動選択を証明するものではない。
- Codex は一時的な別のホームへローカルプラグインを入れ、prompt-input に 2 スキルが出ることを確認した。pi は一時的な設定フォルダと明示した `--skill` で RPC の get_commands に 2 スキルが出ることを確認した。いずれも利用者の通常のインストールを変更していない。
- 未確認: 12 ページの全手順を Claude Code と pi のそれぞれで通すこと、各ホストでの未導入からの CLI インストールと既存の別バージョンとの併用、Genie Code。今回の Google 動作確認と 1 件の fixture 以上の範囲は確認済みとしない。
- 既存資料向けの `slides.py` は、そのスキルだけを置いた場所でも selftest が成功した。kumu 以外で作ったテスト資料で pages・text・export・keep・jp が動き、複製元が変わらないことを確認した。テスト資料とフォルダはゴミ箱へ移した。

## 9. 出典と事実の台帳を kumu に移す（2026-12-11）

- 同梱を v0.5.3 に上げた。台帳は資料のフォルダの `references.json`（`references/v1`）1 つで、スライド・ドキュメント・調べものが同じ形を使う。`refs.py`・`references_index.md`・「出典の表」はなくした。
- スライドは `build/deck.json` の `"references_file": "../references.json"` で台帳を読み、ページの `factIds` で事実と結ぶ。点検は `kumu lint`（`ref/*`）、照合の子は `kumu refs-dump deck.json` を読む（`kumu facts` から 0.6.0 で `fact-dump`、0.7.0 で `refs-dump` に改名）。
- 前のワークスペースは `desk-migrate` の apply が変える。決めたことは decisions.md の 2026-12-11。
