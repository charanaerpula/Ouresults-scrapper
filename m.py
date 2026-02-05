import requests
from bs4 import BeautifulSoup
import json
import urllib3
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

urllib3.disable_warnings()

URL = "https://www.osmania.ac.in/res07/20251171.jsp"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": URL,
    "Content-Type": "application/x-www-form-urlencoded"
}

START_HT = 110624861001
END_HT = 110624861064

MAX_WORKERS = 10
OUTPUT_FILE = "ou_results.json"

session = requests.Session()
lock = threading.Lock()
results = []

with open(OUTPUT_FILE, "w") as f:
    f.write("[]")


def fetch(htno):
    r = session.post(
        URL,
        data={
            "mbstatus": "SEARCH",
            "htno": htno,
            "Submit.x": "10",
            "Submit.y": "10"
        },
        headers=HEADERS,
        verify=False,
        timeout=15
    )

    if "Personal Details" not in r.text:
        return None

    s = BeautifulSoup(r.text, "html.parser")

    t = s.find(id="AutoNumber3")
    if not t:
        return None

    rows = t.find_all("tr")

    student = {
        "hallticket": rows[1].find_all("td")[1].text.strip(),
        "gender": rows[1].find_all("td")[3].text.strip(),
        "name": rows[2].find_all("td")[1].text.strip(),
        "father": rows[2].find_all("td")[3].text.strip(),
        "course": rows[3].find_all("td")[1].text.strip()
    }

    marks = []
    for r in s.find(id="AutoNumber4").find_all("tr")[2:]:
        c = r.find_all("td")
        marks.append({
            "code": c[0].text.strip(),
            "subject": c[1].text.strip(),
            "credits": c[2].text.strip(),
            "grade": c[3].text.strip()
        })

    res = s.find(id="AutoNumber5").find_all("tr")[2].find_all("td")[2].text.strip()

    return {
        "student": student,
        "marks": marks,
        "result": res
    }


def work(htno):
    d = fetch(htno)
    if d:
        with lock:
            results.append(d)
        with open(OUTPUT_FILE, "w") as f:
            json.dump(results, f, indent=2)
        print("SAVED", htno)
    else:
        print("NO RESULT", htno)


nums = [str(i) for i in range(START_HT, END_HT + 1)]

with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
    jobs = [ex.submit(work, n) for n in nums]
    for _ in as_completed(jobs):
        pass

print("DONE")