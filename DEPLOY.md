# 自動デプロイの手順（運営者向け）

GitHubの `main` にpushすると、GitHub Actionsが公開コードをビルドして
Cloudflare Worker `nanhana-discord-player` へ自動デプロイします。
どのcommitがいつデプロイされたかは、リポジトリの **Actions** タブで誰でも確認できます。

> **トークンはチャット・メール・スクリーンショットに貼らないでください。**
> 入力先はGitHubのSecrets画面だけです。

## 1. Cloudflare APIトークンを作る（最初に1回だけ）

1. Cloudflareダッシュボードを開く
2. 右上のプロフィールアイコン → **My Profile** → **API Tokens**
3. **Create Token** を押す
4. 下の方の **Create Custom Token**（カスタムトークンを作成）を選ぶ
5. Token name に分かりやすい名前を付ける（例: `nanhana-discord-player-deploy`）
6. **Permissions** に次の1行だけを追加する
   - `Account` / `Workers Scripts` / `Edit`
7. **Account Resources** は `Include` / 自分のアカウント（なんはなが入っているアカウント）を選ぶ
8. 必要なら **TTL**（有効期限）を設定する。期限切れの場合は作り直してSecretsを更新する
9. **Continue to summary** → 内容を確認して **Create Token**
10. 表示されたトークンをコピーする（この画面でしか見られません）

注意:

- この権限は「アカウント内のWorkerをデプロイ・上書きできる」もので、
  特定の1つのWorkerだけに絞ることはできません。だからこそ、保管場所はGitHub Secretsだけにしてください
- テンプレートの **Edit Cloudflare Workers** は権限が広いので使わず、上記のカスタムトークンにしてください
- 漏れた疑いがある場合は、同じ画面でトークンを削除（Revoke）すれば即座に無効になります

### アカウントIDの場所

Cloudflareダッシュボードで **Workers & Pages** を開くと、画面の右側（またはアカウント概要）に
**Account ID** が表示されます。URLの中の長い英数字も同じものです。
アカウントID自体は秘密情報ではありませんが、ここではSecretsに入れて扱います。

## 2. GitHub Secretsに入れる（最初に1回だけ、pushより先に）

1. GitHubでリポジトリ `Nanhana-Discord-Player` を開く
2. **Settings** → **Secrets and variables** → **Actions**
3. **New repository secret** で次の2つを登録する
   - Name: `CLOUDFLARE_API_TOKEN` / Secret: 手順1でコピーしたトークン
   - Name: `CLOUDFLARE_ACCOUNT_ID` / Secret: アカウントID

Secretsを入れる前にpushすると、ワークフローが失敗（赤）になります。
その場合はSecretsを入れたあと、Actionsタブで失敗した実行を開いて
**Re-run all jobs** を押せば再実行できます。

## 3. pushする

既存のリポジトリフォルダに新しいファイル一式を上書きしてから:

```
git add .
git commit -m "Add auto deploy and version display"
git push
```

pushすると自動でデプロイが始まります。手で貼り付けるデプロイは不要になります。

## 4. 確認する

1. GitHubの **Actions** タブで、最新の実行が緑（成功）になっていること。
   実行を開くと、対象commitとビルド・デプロイのログが見られます
2. `https://nanhana-discord-player.nanhana.workers.dev/healthz` を開き、
   `version` と `commit` が表示されること。commitがGitHubの最新commitの先頭7文字と一致すれば、
   公開コードが本番で動いていることの確認になります
3. Discordの中でプレイヤーを開き、画面下部に `version … / commit …` が出ること
4. Cloudflareダッシュボードで `nanhana-discord-player` → **Settings** → **Observability** を開き、
   **Logs** がオフのままであること（`wrangler.toml` で無効を明示していますが、初回デプロイ後に一度確認してください）

## 限界について

自動デプロイと版表示により「公開コードと本番の対応」はかなり確かめやすくなりますが、
完全な同一性の証明ではありません。ワークフロー自体を変更すれば別のコードを出すことも
技術的には可能です。ただし、その変更もGitHubの履歴に公開されます。
