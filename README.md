# Still Live

Checks a list of websites once a day, emails the result and shows the history on a static page.

## How it works

1. GitHub Actions runs `monitoring.py` every day at 08:00 in Brasília (11:00 UTC). It can also be run manually.
2. The script checks each site, takes a screenshot of it and saves the last 30 results to `web/public`.
3. It sends the result by email.
4. The workflow commits the results, even if the email fails, and Vercel deploys again.

The page only reads these files. Hover a bar to see the site on that day. There is no server, API or database.

To change the monitored sites, edit `websitesToCheck` in `monitoring.py`.

## Run locally

The screenshots need Google Chrome installed.

The email is sent through Gmail, so the password must be an [app password](https://myaccount.google.com/apppasswords).

In PowerShell:

```powershell
pip install -r requirements.txt
$env:EMAIL = "you@example.com"
$env:EMAIL_PASSWORD = "your-app-password"
python monitoring.py
```

These variables last until the terminal is closed.

Then start the page:

```powershell
cd web
npm install
npm run dev
```

## GitHub Secrets

In the repository, open **Settings > Secrets and variables > Actions** and add:

| Name | Value |
| --- | --- |
| `EMAIL` | Gmail address that sends and receives the result |
| `EMAIL_SENHA` | App password of that address |

To run it manually, open **Actions > monitor > Run workflow**.

## Vercel

Import the repository and set **Root Directory** to `web`. The Vite preset fills in the rest. No environment variables are needed.
