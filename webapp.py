"""Launch the JFET Analyzer web app (stdlib http.server + matplotlib).

Usage:
    python webapp.py            # serves http://127.0.0.1:5000/ and opens the browser
    python webapp.py --port 8080 --no-browser
"""
from src.web_app import main

if __name__ == "__main__":
    main()
