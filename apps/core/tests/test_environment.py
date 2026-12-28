import json
import os
import subprocess
import sys


def test_runtime_settings_read_environment():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import json; from config.settings import base as s; "
            "print(json.dumps([s.SESSION_COOKIE_AGE, s.AXES_FAILURE_LIMIT, "
            "s.AXES_COOLOFF_TIME, getattr(s, 'CSRF_TRUSTED_ORIGINS', [])]))",
        ],
        env={
            **os.environ,
            "SESSION_COOKIE_AGE": "900",
            "AXES_FAILURE_LIMIT": "4",
            "AXES_COOLOFF_TIME": "2",
            "CSRF_TRUSTED_ORIGINS": "https://example.com",
        },
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout) == [900, 4, 2, ["https://example.com"]]
