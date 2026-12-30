import json
import os
import re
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

# only works for .com domains
def get_exp_and_lastchange(url):
    domain = url[12:].replace("/", "")
    exp = None
    lastchange = None

    try:
        response = requests.get(f"https://rdap.verisign.com/com/v1/domain/{domain}", timeout=10)
        data = response.json()
    except requests.RequestException:
        return exp, lastchange

    for event in data["events"]:
        if event["eventAction"] == "last changed":
            lastchange = event["eventDate"]

        if event["eventAction"] == "expiration":
            exp = event["eventDate"]

    return exp, lastchange


def get_reason(error):
    response = re.split("(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", error)
    return " ".join(response)


for website in websitesToCheck:
    checkedAt = datetime.now(timezone.utc).isoformat(timespec="seconds")

    try:
        response = requests.get(website, timeout=10)
        ms = round(response.elapsed.total_seconds() * 1000)

        # vercel blocks bots with a 429, the site is still up
        botCheck = response.headers.get("x-vercel-mitigated") == "challenge"
        isUp = response.ok or botCheck
        results[website] = {"up": isUp, "statusCode": response.status_code, "ms": ms, "checkedAt": checkedAt}
        if isUp:
            print(f"{website}" + colored(" is running ok", "green") + colored(f" ({ms} ms)", "blue"))
        else:
            print(website + colored(f" returned error {response.status_code}", "red"))
            haveIssues.append(f"{website} (error {response.status_code})")

    except requests.RequestException as error:
        reason = get_reason(type(error).__name__)
        results[website] = {"up": False, "statusCode": reason, "ms": None, "checkedAt": checkedAt}
        print(f"{website}" + colored(" is not running ok", "red") + f" {reason}")
        haveIssues.append(f"{website} ({reason})")

    exp, lastchange = get_exp_and_lastchange(website)
    results[website]["domainExpires"] = exp
    results[website]["domainChanged"] = lastchange


def take_screenshot(browser, website):
    page = browser.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=0.5)
    try:
        page.goto(website, timeout=20000)
        # blur comes out upside down on github
        page.add_style_tag(content="* { backdrop-filter: none !important; }")
    except Error:
        pass  # still take the screenshot if the site is down
    page.wait_for_timeout(10000)  # wait for animations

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


def build_message():
    if len(haveIssues) == 0:
        message.set_content("Projects are all live")

    else:
        message.set_content("Something went wrong with the following websites, please check:\n\n" + "\n".join(haveIssues))

build_message()

try:
    take_screenshots()
except Error as error:
    print(f"No screenshots: {error}")

# save before the email in case it fails
save_status()

email = os.environ["EMAIL"]
password = os.environ["EMAIL_PASSWORD"]
message["From"] = email
message["To"] = email

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
    server.login(email, password)
    server.send_message(message)
