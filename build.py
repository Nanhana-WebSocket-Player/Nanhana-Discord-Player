#!/usr/bin/env python3
"""なんはな！Discord用プレイヤー Workerを組み立てる。

入力:
  page.html                          … ページ本体（このフォルダ）
  node_modules/libopus-wasm          … libopus-wasm（npm install で取得）
出力:
  worker.js                          … デプロイ用Worker（資産を埋め込み）
  worker_discord_player.zip          … zip内は worker.js のみ

libopus-wasm は /opus/index.js と /opus/generated.mjs として配信し、
ページから動的importで遅延読み込みする。index.js 内の import 先は
相対パス（./generated.mjs?v=2）に書き換えるので、Discord内の
/.proxy/opus/... 経由でも解決できる。
"""
import base64
import json
import os
import re
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).parent
LIBOPUS = ROOT / "node_modules" / "libopus-wasm"

page = (ROOT / "page.html").read_text(encoding="utf-8")
index_js = (LIBOPUS / "dist" / "index.js").read_text(encoding="utf-8")
generated = (LIBOPUS / "dist" / "generated" / "libopus.generated.mjs").read_text(encoding="utf-8")
version = json.loads((LIBOPUS / "package.json").read_text(encoding="utf-8"))["version"]

index_js = index_js.replace(
    "./generated/libopus.generated.mjs", "./generated.mjs?v=2"
)
assert "./generated.mjs?v=2" in index_js, "libopus-wasmのimport先が想定と違う"
# generated.mjs はwasmを文字列で含み、そのままJSON埋め込みすると制御文字の
# エスケープで約2.5倍に膨らむ。base64で埋め込み、配信時に戻す。
generated_b64 = base64.b64encode(generated.encode("utf-8")).decode("ascii")
assert base64.b64decode(generated_b64).decode("utf-8") == generated
assert "codec=both" in page

# 版情報: GitHub Actionsでは GITHUB_SHA が自動で入る。手元ビルドでは
# BUILD_COMMIT を渡せる。どちらも無ければ正直に unknown と表示する。
BUILD_VERSION = "v5"
_raw_commit = (os.environ.get("BUILD_COMMIT") or os.environ.get("GITHUB_SHA") or "").strip().lower()
BUILD_COMMIT = _raw_commit[:7] if re.fullmatch(r"[0-9a-f]{7,40}", _raw_commit) else "unknown"

worker = f"""// なんはな！Discord用プレイヤー
// Discordアクティビティの中で開く、聴く専用プレイヤー。
// 本体サイトとは別の小さなWorker。データベースも秘密の鍵も使わない。
// Opus受信（codec=both申告、印3の束をlibopus-wasmで解凍、印1のPCMも可）、
// Discordから離れて戻ったら自動で再生し直す。
// libopus-wasm {version} (MIT / libopus BSD) を /opus/ 配下の資産として埋め込み。
//
// 通信先:
//   Discord内: URLマッピング経由
//     /.proxy/nanhana/... -> nanhana.nanhana.workers.dev
//     /.proxy/stream/...  -> nanhana-stream.nanhana.workers.dev
//     /.proxy/opus/...    -> このWorker自身（Opus資産）
//   Discord外（通常ブラウザ）: 上記ホストへ直接接続（動作確認用）

const BUILD_VERSION = "{BUILD_VERSION}";
const BUILD_COMMIT = "{BUILD_COMMIT}";
const PAGE = {json.dumps(page, ensure_ascii=False)};
const OPUS_INDEX = {json.dumps(index_js, ensure_ascii=False)};
const OPUS_GENERATED_B64 = "{generated_b64}";
let opusGeneratedCache = null;
function opusGenerated() {{
  if (opusGeneratedCache === null) {{
    const bin = atob(OPUS_GENERATED_B64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    opusGeneratedCache = new TextDecoder().decode(bytes);
  }}
  return opusGeneratedCache;
}}

export default {{
  async fetch(request) {{
    const url = new URL(request.url);
    if (url.pathname === "/" || url.pathname === "/index.html") {{
      return new Response(PAGE, {{
        headers: {{
          "Content-Type": "text/html; charset=utf-8",
          "Cache-Control": "no-cache",
        }},
      }});
    }}
    if (url.pathname === "/opus/index.js") {{
      return new Response(OPUS_INDEX, {{
        headers: {{
          "Content-Type": "text/javascript; charset=utf-8",
          "Cache-Control": "public, max-age=86400",
        }},
      }});
    }}
    if (url.pathname === "/opus/generated.mjs") {{
      return new Response(opusGenerated(), {{
        headers: {{
          "Content-Type": "text/javascript; charset=utf-8",
          "Cache-Control": "public, max-age=86400",
        }},
      }});
    }}
    if (url.pathname === "/healthz") {{
      return new Response(JSON.stringify({{ ok: true, app: "nanhana-discord-player", stage: 2, version: BUILD_VERSION, commit: BUILD_COMMIT }}), {{
        headers: {{ "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }},
      }});
    }}
    if (url.pathname === "/favicon.ico") {{
      return new Response(null, {{ status: 204 }});
    }}
    return new Response("Not Found", {{ status: 404 }});
  }},
}};
"""

out = ROOT / "worker.js"
out.write_text(worker, encoding="utf-8")
zip_path = ROOT / "worker_discord_player.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("worker.js", worker)
print("libopus-wasm", version)
print("build", BUILD_VERSION, BUILD_COMMIT)
print("worker.js", len(worker.encode("utf-8")), "bytes")
print("zip", zip_path, zip_path.stat().st_size, "bytes")
