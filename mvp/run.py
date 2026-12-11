"""Start FirstSteps:  python run.py   then open http://localhost:8000"""
import argparse
import os

import uvicorn

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    port = parser.parse_args().port
    os.environ["FIRSTSTEPS_BASE_URL"] = f"http://127.0.0.1:{port}"
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    print(f"\n  FirstSteps demo:  http://localhost:{port}\n")
    # One process only: sessions and used tokens live in memory.
    uvicorn.run("app.main:app", host="127.0.0.1", port=port, access_log=False)
