# POST to website

"""Report a crossing to the website."""

import requests


def upload_crossing(config, bib_number, crossed_at):
    """bib_number is None when the bib could not be read."""
    payload = {
        "race_id": config["race_id"],
        "bib_number": bib_number,
        "crossed_at": crossed_at.isoformat(timespec="milliseconds"),
    }
    headers = {"x-timer-key": config["timer_api_key"]}
    try:
        response = requests.post(config["upload_url"], json=payload, headers=headers, timeout=5)
    except requests.RequestException as error:
        # Keep detecting: the crossing is already saved in the results CSV
        print(f"Upload bib {bib_number} failed: {error}")
        return
    print(f"Upload bib {bib_number}: {response.status_code}")
