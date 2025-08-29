# playwright_script_runner.py
import json
import subprocess
import sys
from typing import Dict, Any
from urllib.parse import urlparse

from kameleo.local_api_client import KameleoLocalApiClient
from error_handling.custom_errors.browser_script_error import BrowserScriptError
from config import KAMELEO_HTTP_ENDPOINT, KAMELEO_WS_ENDPOINT


class PlaywrightScriptRunner:
    """
    Starts a Kameleo profile and runs a Python (Playwright) script against it.
    - Scripts are invoked via subprocess using the current interpreter.
    - Assumes scripts accept:
        --ws-endpoint <str>
        --input <JSON string>
    - On success, last stdout line must be JSON (parsed and returned).
    - Always tries to stop the profile in 'finally'.
    """

    def __init__(self) -> None:
        self.client = KameleoLocalApiClient(endpoint=KAMELEO_HTTP_ENDPOINT)


    def run_script(self, profile_uuid: str, script_path: str, args: Dict[str, Any]) -> Dict[str, Any]:
        try:
            # Start the Kameleo profile
            self.client.start_profile(profile_uuid)

            # 3) Serialize input for the child script
            input_json = json.dumps(args, ensure_ascii=False)

            # 4) Execute the Python script
            cmd = [
                sys.executable,
                script_path,
                "--ws-endpoint",
                ws_endpoint,
                "--input",
                input_json,
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=False)

            if result.returncode != 0:
                error_msg = (result.stderr or result.stdout or "Unknown error").strip()
                raise BrowserScriptError(f"Script failed with code {result.returncode}: {error_msg}")

            # 5) Parse last non-empty line as JSON
            output = (result.stdout or "").strip()
            if not output:
                raise BrowserScriptError("Script produced no output")
            last = next((ln for ln in reversed(output.splitlines()) if ln.strip()), "")
            try:
                return json.loads(last)
            except json.JSONDecodeError as e:
                raise BrowserScriptError(f"Failed to parse script output as JSON: {e} - Output: {output}")

        except BrowserScriptError:
            raise
        except Exception as e:
            raise BrowserScriptError(f"Error in script runner: {e}")
        finally:
            try:
                self.client.stop_profile(profile_uuid)
            except Exception:
                # Don't mask the main error
                pass
