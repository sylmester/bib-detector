# POST to website

"""Send a lap to the website."""

import requests


def upload_lap(config, bib_number, elapsed_seconds):
    payload = {
        "race_id": config["race_id"],
        "bib_number": bib_number,
        "elapsed_ms": int(elapsed_seconds * 1000),
    }
    headers = {"x-timer-key": config["timer_api_key"]}
    response = requests.post(config["upload_url"], json=payload, headers=headers, timeout=5)
    print(f"Upload bib {bib_number}: {response.status_code}")