# Madar Open Browser

An open-source Playwright browser runner. It does not use TinyFish, a paid browser API, or an AI API.

## What it does
- Opens a supplied website in Chromium on a GitHub-hosted runner.
- Saves a screenshot and a JSON report as a downloadable Actions artifact.
- Can load an exported Playwright storage state supplied as the GitHub Actions secret `MADAR_STORAGE_STATE_BASE64`.

## Run it
1. Open the repository's **Actions** tab.
2. Select **Madar Open Browser**.
3. Press **Run workflow**, enter the target URL, and start it.
4. Open the completed run and download the `madar-browser-result` artifact.

## Login/session note
GitHub Actions is a short-lived, headless runner, not a permanently open interactive browser. It cannot inherit a login from Chrome on your phone. For a logged-in session, export a Playwright storage-state JSON from a browser you control, base64-encode it, and add it as the repository Actions secret `MADAR_STORAGE_STATE_BASE64`. Never commit cookies, passwords, or session files to the repository.

## Limits
- GitHub Actions usage has plan quotas and is not guaranteed unlimited or permanently free.
- This starter runner captures the page; it does not yet fill or submit the MQL5 product form.
- Never place MQL5 passwords or session cookies in workflow inputs or source files.
