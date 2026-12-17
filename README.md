# なんはな！Discord用プレイヤー / Nanhana! Discord Player

[日本語](#日本語) / [English](#english)

## 日本語

Discordの中で開く、音声配信サイト「なんはな！」の聴く専用プレイヤーです。Discord Activity（Embedded App）として動作します。

- 聴く専用です。コメント、配信、ログインの機能はありません
- アカウント情報や識別子は取得しません。秘密の鍵もデータベースも使いません
- 音声はOpus（48kbps）で受信し、ページ内のlibopus-wasmで解凍します。PCM配信にも対応します
- Discordから離れて戻ったとき、自動で再生し直します

### 構成

```
利用者のDiscordクライアント
  └─ Activity（iframe）… page.html
       └─ Discordプロキシ（/.proxy/…）経由でのみ外部通信
            ├─ /        → このプレイヤーのWorker（ページとOpus資産）
            ├─ /nanhana → nanhana.nanhana.workers.dev（部屋一覧API）
            └─ /stream  → nanhana-stream.nanhana.workers.dev（音声WebSocket）
```

URLマッピングは上記3行のみです。未登録の外部URLへの直接通信は、DiscordのCSPでブロックされます（Discord自身のドメインに対する公式の例外を除く。本プレイヤーはそれらへ利用者情報を送りません）。

### IPアドレスについて

Discord Activityとして正規のプロキシ経由で利用する限り、なんはな！の運営者が利用者の実IPアドレスを取得することなくサービスを提供できます。これはDiscordが意図して設計した通信上のプライバシー保護機構によるものです。

- Discord公式ドキュメントは、Activityの全通信がDiscordプロキシを経由し、その目的の一つが利用者のIPアドレスを隠すことだと明記しています
- 2026-12-17に実測したところ、Workerへ届いた接続元はDiscordプロキシ（Cloudflare, ASN 13335）の住所のみで、利用者端末のIPアドレスはヘッダーにも含まれていませんでした
- 詳しい技術説明と検証依頼文を画像にまとめてあります: [docs/ip-address-verification.png](docs/ip-address-verification.png)（自分のAIに読み込ませて検証できます）

例外・限界:

- Discord社自体は利用者のIPアドレスを知っています。ここで述べるのは「運営者に届かない」ことです
- ブラウザでサイトを直接開いた場合は、通常のWebサイトと同様に接続元IPがCloudflareへ届きます（サイト側では生IPを保存しない方針です）
- Discordで書いたコメントは名前・アイコン付きでサイトに表示されます。匿名になるわけではありません

### ビルド

必要なもの: Python 3、Node.js（npm）

```
npm install
python3 build.py
```

`worker.js`（デプロイ用、生成物）と `worker_discord_player.zip` ができます。リポジトリ内の `worker.js` はこの手順で生成したものです。

### デプロイの概要

1. Cloudflare Workersに新しいWorkerを作り、`worker.js` をデプロイする（環境変数・データベース不要）
2. Discord Developer Portalでアプリを作り、Activitiesを有効にする
3. URLマッピングに上記3行を登録する（`/` の繋ぎ先は自分のWorkerのホスト名）

詳しい手順は [SETUP.md](SETUP.md) を参照してください。

### 公開コードと本番の対応（自動デプロイ）

本番Worker `nanhana-discord-player` は、このリポジトリの `main` へのpushで
GitHub Actions（[.github/workflows/deploy.yml](.github/workflows/deploy.yml)）が
自動デプロイします。手作業の貼り付けデプロイはしていません。

- どのcommitがいつデプロイされたかは、リポジトリの **Actions** タブで誰でも確認できます
- ビルド時にcommitの短縮ハッシュが埋め込まれ、
  [`/healthz`](https://nanhana-discord-player.nanhana.workers.dev/healthz) と
  プレイヤー画面の下部に `version` / `commit` として表示されます。
  表示されたcommitがGitHubの履歴と一致するか、誰でも照合できます
- 接続記録を残さないため、`wrangler.toml` でWorkers Logs（Observability）を
  明示的に無効化しています
- 運営者向けの手順（APIトークンとSecretsの設定）は [DEPLOY.md](DEPLOY.md) にあります

限界: これは「公開コードと本番の対応を確かめやすくする」仕組みであり、
完全な同一性の証明ではありません。ワークフロー自体の変更も履歴に公開されますが、
運営者が管理するサーバーである以上、原理的な限界は残ります。

### ライセンス

GPL-2.0-or-later（[LICENSE](LICENSE)）。同梱するlibopus-wasmはMIT（[LICENSE-libopus-wasm.txt](LICENSE-libopus-wasm.txt)）、その中のlibopusはBSD系ライセンスです（[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)）。

---

## English

A listen-only player for the voice-streaming site "Nanhana!", running as a Discord Activity (Embedded App).

- Listen-only: no comments, no hosting, no login
- Collects no account information or identifiers; uses no secrets and no database
- Receives Opus audio (48 kbps) and decodes it in-page with libopus-wasm; PCM streams are also supported
- Automatically resumes playback when you return to Discord

### Architecture

```
User's Discord client
  └─ Activity (iframe) … page.html
       └─ External traffic only via the Discord proxy (/.proxy/…)
            ├─ /        → this player's Worker (page + Opus assets)
            ├─ /nanhana → nanhana.nanhana.workers.dev (channel list API)
            └─ /stream  → nanhana-stream.nanhana.workers.dev (audio WebSocket)
```

Only the three URL mappings above are registered. Direct requests to unregistered external URLs are blocked by Discord's CSP (except Discord's own official exceptions; this player sends no user information to those).

### About IP addresses

As long as the player is used through Discord's official Activity proxy, the operator of Nanhana! can provide the service without ever receiving users' real IP addresses. This is a privacy mechanism Discord designed intentionally.

- Discord's official documentation states that all Activity traffic is routed through the Discord proxy, and that hiding users' IP addresses is one of its purposes
- Measured on 2026-12-17: the only source address reaching the Worker was the Discord proxy (Cloudflare, ASN 13335); the user's device IP was not present in any header
- A detailed technical explanation with a verification request is available as an image: [docs/ip-address-verification.png](docs/ip-address-verification.png) (in Japanese; you can feed it to your own AI to verify)

Exceptions and limits:

- Discord itself knows users' IP addresses. The claim here is only that they do not reach the operator
- Opening the site directly in a browser sends your source IP to Cloudflare as with any website (the site itself does not store raw IPs)
- Comments written on Discord appear on the site with your name and icon; this is not anonymity

### Build

Requires Python 3 and Node.js (npm).

```
npm install
python3 build.py
```

This produces `worker.js` (the deployable, generated file) and `worker_discord_player.zip`. The `worker.js` in this repository was generated this way.

### Deployment outline

1. Create a Cloudflare Worker and deploy `worker.js` (no environment variables or database needed)
2. Create an app in the Discord Developer Portal and enable Activities
3. Register the three URL mappings above (the `/` target is your Worker's hostname)

See [SETUP.md](SETUP.md) for details (in Japanese).

### Public code vs. production (automatic deployment)

The production Worker `nanhana-discord-player` is deployed automatically by
GitHub Actions ([.github/workflows/deploy.yml](.github/workflows/deploy.yml))
on every push to `main`. There is no manual copy-paste deployment.

- Anyone can see which commit was deployed and when, in the repository's **Actions** tab
- The short commit hash is embedded at build time and shown at
  [`/healthz`](https://nanhana-discord-player.nanhana.workers.dev/healthz)
  and at the bottom of the player screen as `version` / `commit`, so anyone
  can check it against the GitHub history
- Workers Logs (Observability) are explicitly disabled in `wrangler.toml`,
  so no connection records are kept
- Operator setup (API token and Secrets) is documented in [DEPLOY.md](DEPLOY.md) (in Japanese)

Limit: this makes the correspondence between public code and production
verifiable, but it is not a complete proof of identity. Changes to the
workflow itself are also public in the history, but a server run by an
operator always retains a fundamental limit.

### License

GPL-2.0-or-later ([LICENSE](LICENSE)). The bundled libopus-wasm is MIT ([LICENSE-libopus-wasm.txt](LICENSE-libopus-wasm.txt)); libopus inside it is BSD-style licensed ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
