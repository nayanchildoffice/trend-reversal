"""Start the Streamlit dashboard on a free loopback port and open the browser (retained from V11-V14, extended)."""
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path


def available_port(start=8501, stop=8601):
    for port in range(start, stop):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def main():
    root = Path(__file__).resolve().parent
    for attempt in range(3):
        port = available_port(8501 + attempt)
        url = f"http://127.0.0.1:{port}"
        print(f"Starting Trend Intelligence V17 at {url}  (close this window to stop)", flush=True)
        proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run", str(root / "app.py"), "--server.address", "127.0.0.1",
                                 "--server.port", str(port), "--server.headless", "true", "--browser.gatherUsageStats", "false",
                                 "--server.fileWatcherType", "none"], cwd=root)
        try:
            from urllib.request import ProxyHandler, build_opener
            opener = build_opener(ProxyHandler({}))
            for _ in range(180):
                if proc.poll() is not None:
                    break
                try:
                    with opener.open(url + "/_stcore/health", timeout=1) as response:
                        ready = response.status == 200
                except OSError:
                    ready = False
                if ready:
                    print(f"Ready. If the browser does not open, open {url}", flush=True)
                    try:
                        webbrowser.open(url)
                    except Exception as exc:  # noqa: BLE001
                        print(f"Browser launch failed: {exc}. Open the URL manually.")
                    return proc.wait()
                time.sleep(0.5)
            if proc.poll() is None:
                print(f"Startup not confirmed yet. Try opening {url}", flush=True)
                return proc.wait()
            print(f"Server exited ({proc.returncode}); retrying on another port.", flush=True)
        except KeyboardInterrupt:
            proc.terminate()
            return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
