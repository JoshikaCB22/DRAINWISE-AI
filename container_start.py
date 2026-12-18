"""Start the local Compose pilot using the prebuilt web bundle."""
import os
import subprocess
import time
from pathlib import Path

# A fresh Railway mount may belong to root. Drop privileges before
# loading application code or processing any external data.
if __name__ == "__main__" and os.getuid() == 0 and os.getenv("RAILWAY_SERVICE_ID"):
    import pwd
    user = pwd.getpwnam("pilot")
    os.chown("/app/data", user.pw_uid, user.pw_gid)
    os.setgroups([])
    os.setgid(user.pw_gid)
    os.setuid(user.pw_uid)
    os.environ["HOME"] = user.pw_dir

import uvicorn
from dashboard import prepare_data, prepare_features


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
    prepare_features()


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    os.umask(0o077)
    print("Preparing Chennai pilot layers. First launch needs internet access.")
    if os.getenv("RAILWAY_SERVICE_ID"):
        from hosting import public_host
        if not public_host() or os.getenv("RAILWAY_VOLUME_MOUNT_PATH") != "/app/data":
            raise SystemExit("Assign a public domain and mount a volume at /app/data")
    prepare()
    from api import app
    import accounts
    code = accounts.enable_setup()
    if code:
        print("First launch only. Enter this setup code in the local dashboard within 30 minutes:", code)
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")), proxy_headers=False)
