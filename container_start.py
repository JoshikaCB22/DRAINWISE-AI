"""Start the local Compose pilot using the prebuilt web bundle."""
import os
import subprocess
import sys
import time
from pathlib import Path

import uvicorn
from dashboard import prepare_data


def prepare():
    for attempt in range(3):
        try:
            prepare_data()
            break
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
            print("Download or processing failed. Retrying with cached inputs.")
            time.sleep(10 * (attempt+1))
    for script in ("history.py", "features.py"):
        subprocess.run([sys.executable,script] + (["--events","events.csv"] if script == "features.py" else []),
                       check=True)


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    os.umask(0o077)
    print("Preparing Chennai pilot layers. First launch needs internet access.")
    prepare()
    from api import app
    import accounts
    code = accounts.enable_setup()
    if code:
        print("First launch only. Enter this setup code in the local dashboard within 30 minutes:", code)
    uvicorn.run(app, host="0.0.0.0", port=8000, proxy_headers=False)
