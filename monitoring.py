import json
import os
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlparse

import requests
from playwright.sync_api import Error, sync_playwright
from termcolor import colored

STATUS_FILE = Path(__file__).parent / "web" / "public" / "status.json"
SCREENSHOTS_DIR = STATUS_FILE.parent / "screenshots"
HISTORY_SIZE = 30

message = EmailMessage()
message["Subject"] = "Daily project check results"


websitesToCheck = ["https://yuri-g1.github.io", "https://www.vasonim.com/", "https://www.allcove.ro", "https://www.havenfort-logistics.com", "https://www.lomarline.com/" ]

haveIssues = []
results = {}

for website in websitesToCheck:
    checkedAt = datetime.now(timezone.utc).isoformat(timespec="seconds")

    try:
        resposta = requests.get(website, timeout=10)
        ms = round(resposta.elapsed.total_seconds() * 1000)
        # Vercel's bot check answers 429 to scripts even when the site is up.
        botCheck = resposta.headers.get("x-vercel-mitigated") == "challenge"
        isUp = resposta.ok or botCheck
        results[website] = {"up": isUp, "statusCode": resposta.status_code, "ms": ms, "checkedAt": checkedAt}
        if isUp:
            print(f"{website}" + colored(" is running ok", "green") + colored(f" ({ms} ms)", "blue"))
        else:
            print(website + colored(f" returned error {resposta.status_code}", "red"))
            haveIssues.append(f"{website} (error {resposta.status_code})")

    except requests.RequestException:
        results[website] = {"up": False, "statusCode": None, "ms": None, "checkedAt": checkedAt}
        print(f"{website}" + colored(" is not running ok", "red"))
        haveIssues.append(website)


def take_screenshot(browser, website):
    page = browser.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=0.5)
    try:
        page.goto(website, timeout=20000)
    except Error:
        pass  # A site that is down still gets a screenshot, of the browser error page.
    page.wait_for_timeout(6000)  # Lets loading screens and animations finish.

    time = results[website]["checkedAt"][:19].replace(":", "-")
    filename = f"{urlparse(website).hostname}-{time}.jpg"
    page.screenshot(path=SCREENSHOTS_DIR / filename, type="jpeg", quality=70)
    page.close()
    results[website]["screenshot"] = filename


def take_screenshots():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        for website in websitesToCheck:
            try:
                take_screenshot(browser, website)
            except Error as error:
                print(f"No screenshot of {website}: {error}")


def delete_old_screenshots(sites):
    used = {check.get("screenshot") for site in sites for check in site["checks"]}
    for file in SCREENSHOTS_DIR.glob("*.jpg"):
        if file.name not in used:
            file.unlink()


def load_history():
    if not STATUS_FILE.exists():
        return {}
    data = json.loads(STATUS_FILE.read_text(encoding="utf-8"))
    return {site["url"]: site["checks"] for site in data["sites"]}


def save_status():
    history = load_history()
    sites = [
        {"url": url, "checks": (history.get(url, []) + [check])[-HISTORY_SIZE:]}
        for url, check in results.items()
    ]
    STATUS_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATUS_FILE.write_text(json.dumps({"sites": sites}, indent=2) + "\n", encoding="utf-8")
    delete_old_screenshots(sites)


def finalizar():
    if len(haveIssues) == 0:
        message.set_content("Projects are all live")
    
    else:
        message.set_content("Something went wrong with the following websites, please check:" + f"[{haveIssues}]")

finalizar()

# The results matter more than the screenshots, so they are saved even if the browser fails.
try:
    take_screenshots()
except Error as error:
    print(f"No screenshots: {error}")

# Saved before the email, so a failed send does not lose the results.
save_status()

# Read only here, so a missing variable does not stop the checks from being saved.
emailyu = os.environ["EMAIL"]
EMAIL_SENHA = os.environ["EMAIL_SENHA"]
message["From"] = emailyu
message["To"] = emailyu

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
    server.login(emailyu, EMAIL_SENHA)
    server.send_message(message)
