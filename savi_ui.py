"""
One-click launcher for Savi AI Shopping Assistant.

Starts both microservices together cleanly:
  - Retrieval Service -> http://127.0.0.1:8002 (BGE-M3 + 3,000 Qdrant products)
  - Chatbot Service   -> http://127.0.0.1:8001 (Savi API + Visual Product UI)

Then automatically opens http://127.0.0.1:8001/ui in your browser.
Press Ctrl+C to stop both services cleanly.
"""

from __future__ import annotations

import argparse
import signal
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

import httpx

REPO_ROOT = Path(__file__).resolve().parent
RETRIEVAL_MAIN = REPO_ROOT / "services" / "retrieval-service" / "app" / "main.py"
CHATBOT_MAIN = REPO_ROOT / "services" / "chatbot-service" / "app" / "main.py"

RETRIEVAL_HEALTH = "http://127.0.0.1:8002/health"
CHATBOT_HEALTH = "http://127.0.0.1:8001/health"
UI_URL = "http://127.0.0.1:8001/ui"


def wait_for_service(name: str, url: str, timeout: float = 60.0) -> dict:
    """Poll a service /health endpoint until it responds 200 OK."""
    deadline = time.time() + timeout
    with httpx.Client(timeout=2.0) as client:
        while time.time() < deadline:
            try:
                resp = client.get(url)
                if resp.status_code == 200:
                    return resp.json()
            except httpx.HTTPError:
                pass
            time.sleep(0.5)
    raise TimeoutError(f"{name} did not become ready at {url} within {timeout:.0f}s.")


def stop_processes(procs: list[subprocess.Popen]) -> None:
    """Terminate all child server processes cleanly."""
    for proc in procs:
        if proc.poll() is None:
            proc.terminate()
    for proc in procs:
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def main() -> None:
    parser = argparse.ArgumentParser(description="Launch Savi Retrieval + Chatbot UI together.")
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Start both services without automatically opening a browser tab.",
    )
    args = parser.parse_args()

    python_exe = sys.executable
    procs: list[subprocess.Popen] = []

    def _handle_signal(signum, frame):  # noqa: ANN001
        print("\nStopping Savi services...")
        stop_processes(procs)
        sys.exit(0)

    signal.signal(signal.SIGINT, _handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_signal)

    try:
        print("Starting Retrieval Service on port 8002...", flush=True)
        retrieval_proc = subprocess.Popen(
            [
                python_exe,
                "-m",
                "uvicorn",
                "app.main:app",
                "--app-dir",
                str(REPO_ROOT / "services" / "retrieval-service"),
                "--host",
                "127.0.0.1",
                "--port",
                "8002",
            ],
            cwd=str(REPO_ROOT),
        )
        procs.append(retrieval_proc)

        print("Starting Chatbot Service on port 8001...", flush=True)
        chatbot_proc = subprocess.Popen(
            [
                python_exe,
                "-m",
                "uvicorn",
                "app.main:app",
                "--app-dir",
                str(REPO_ROOT / "services" / "chatbot-service"),
                "--host",
                "127.0.0.1",
                "--port",
                "8001",
            ],
            cwd=str(REPO_ROOT),
        )
        procs.append(chatbot_proc)

        ret_health = wait_for_service("Retrieval Service", RETRIEVAL_HEALTH)
        print(
            f"[OK] Retrieval Service ready -> {ret_health.get('indexed_points', 0):,} products indexed "
            f"({ret_health.get('embedding_provider')}/{ret_health.get('embedding_model')})",
            flush=True,
        )

        chat_health = wait_for_service("Chatbot Service", CHATBOT_HEALTH)
        print(
            f"[OK] Chatbot Service ready   -> LLM: {chat_health.get('llm_provider')}/{chat_health.get('llm_model')} | "
            f"Retrieval connected: {chat_health.get('retrieval_connected')}",
            flush=True,
        )

        print(f"\nSavi UI is live at: {UI_URL}", flush=True)
        print("Press Ctrl+C to stop both services.\n", flush=True)

        if not args.no_browser:
            webbrowser.open(UI_URL)

        # Keep running while both child servers stay alive
        while True:
            for proc in procs:
                code = proc.poll()
                if code is not None:
                    raise RuntimeError(f"A service process exited unexpectedly (exit code {code}).")
            time.sleep(1.0)

    except KeyboardInterrupt:
        print("\nStopping Savi services...")
    finally:
        stop_processes(procs)
        print("All Savi services stopped.")


if __name__ == "__main__":
    main()
