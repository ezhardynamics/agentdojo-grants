"""Ask for a Hugging Face token without echoing it, store it for the hf CLI, and check it.

Run on the VM by the owner. The token is typed or pasted by the owner and is never printed.
"""
import getpass
import os
import pathlib
import sys

token = getpass.getpass("Paste the Hugging Face token, then press Enter: ").strip()
if not token.startswith("hf_"):
    sys.exit("That does not look like a Hugging Face token (it should start with hf_). Nothing was saved.")
path = pathlib.Path.home() / ".cache" / "huggingface" / "token"
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(token)
os.chmod(path, 0o600)
print("Saved. Checking it with Hugging Face...")
try:
    from huggingface_hub import whoami

    whoami(token=token)
    print("OK: the token works. You can close this tab.")
except Exception as exc:  # report the kind of failure, never the token
    print(f"Saved, but the check failed ({type(exc).__name__}). Tell Claude.")
