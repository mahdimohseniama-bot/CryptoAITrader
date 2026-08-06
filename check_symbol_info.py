import requests
from config import BASE_URL, SYMBOL

url = f"{BASE_URL}/api/v3/exchangeInfo"
resp = requests.get(url, params={"symbol": SYMBOL})
resp.raise_for_status()
info = resp.json()["symbols"][0]

for f in info["filters"]:
    if f["filterType"] == "LOT_SIZE":
        print("LOT_SIZE:", f)
