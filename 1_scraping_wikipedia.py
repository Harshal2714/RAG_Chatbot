from dotenv import load_dotenv
import os
import requests
import json
import pandas as pd
import glob

pd.options.mode.chained_assignment = None
load_dotenv()

headers = {
    'Authorization': 'Bearer ' + os.getenv('BRIGHTDATA_API_KEY'),
    'Content-Type': 'application/json',
}
headers_status = {
    'Authorization': 'Bearer ' + os.getenv('BRIGHTDATA_API_KEY'),
}

keywords = pd.read_excel("keywords.xlsx")

file_exists = os.path.isfile(os.getenv("SNAPSHOT_STORAGE_FILE"))

if not file_exists:
    params = {
        "dataset_id": "gd_lr9978962kkjr3nx49",
        "include_errors": "true",
        "type": "discover_new",
        "discover_by": "keyword",
    }
    json_data = []
    for ind in keywords.index:
        json_data.append({
            "keyword": keywords.loc[ind, "Keyword"],
            "pages_load": str(keywords.loc[ind, "Pages"])
        })

    response = requests.post(
        'https://api.brightdata.com/datasets/v3/trigger',
        params=params,
        headers=headers,
        json=json_data
    )

    # Check response
    if response.status_code != 200:
        print(f"Error triggering snapshot: {response.status_code}")
        print("Response text:", response.text)
        raise Exception("Trigger snapshot failed")

    result = response.json()  # safer than json.loads
    snapshot_id = result.get("snapshot_id")
    if not snapshot_id:
        print("No snapshot_id in response:", result)
        raise Exception("Missing snapshot_id")

    with open(os.getenv("SNAPSHOT_STORAGE_FILE"), "a") as f:
        f.write(snapshot_id)

else:
    files = glob.glob(os.getenv("DATASET_STORAGE_FOLDER") + "*")
    for f in files:
        os.remove(f)

    with open(os.getenv("SNAPSHOT_STORAGE_FILE"), "r") as f:
        snapshot_id = f.read().strip()

    response = requests.get(
        f'https://api.brightdata.com/datasets/v3/progress/{snapshot_id}',
        headers=headers_status
    )

    if response.status_code != 200:
        print(f"Error checking progress: {response.status_code}")
        print("Response text:", response.text)
        raise Exception("Progress check failed")

    progress = response.json()
    status = progress.get('status')
    print("status:", status)

    if status == "ready":
        print("Snapshot is ready")
        response2 = requests.get(
            f'https://api.brightdata.com/datasets/v3/snapshot/{snapshot_id}',
            headers=headers
        )
        if response2.status_code != 200:
            print(f"Error fetching snapshot: {response2.status_code}")
            print("Response text:", response2.text)
            raise Exception("Fetching snapshot failed")
        if not os.path.exists(os.getenv("DATASET_STORAGE_FOLDER")):
            os.makedirs(os.getenv("DATASET_STORAGE_FOLDER"))
        with open(os.getenv("DATASET_STORAGE_FOLDER") + "data.txt", "wb") as f:
            f.write(response2.content)
    else:
        print("Snapshot is NOT READY YET — try again later")
