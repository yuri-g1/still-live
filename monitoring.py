import json
import os
import smtplib
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

import requests
from termcolor import colored

STATUS_FILE = Path(__file__).parent / "web" / "public" / "status.json"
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
        results[website] = {"up": resposta.ok, "statusCode": resposta.status_code, "ms": ms, "checkedAt": checkedAt}
        if resposta.ok:
            print(f"{website}" + colored(" is running ok", "green") + colored(f" ({ms} ms)", "blue"))
        else:
            print(website + colored(f" returned error {resposta.status_code}", "red"))
            haveIssues.append(f"{website} (error {resposta.status_code})")

    except requests.RequestException:
        results[website] = {"up": False, "statusCode": None, "ms": None, "checkedAt": checkedAt}
        print(f"{website}" + colored(" is not running ok", "red"))
        haveIssues.append(website)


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


def finalizar():
    if len(haveIssues) == 0:
        message.set_content("Projects are all live")
    
    else:
        message.set_content("Something went wrong with the following websites, please check:" + f"[{haveIssues}]")

finalizar()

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
