"""Serve the GovAPI Hub public workspace on loopback."""
import argparse
import hashlib
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qs, urlsplit

from adapters.fit_connect import FitConnectError, TestAdapter
from adapters.fit_connect_bell import FitConnectBell

WEB = Path(__file__).resolve().parent / "web"
FIT_CONNECT_ADAPTERS = {"fit-connect", "fit-connect-v2"}
FIT_CONNECT_DLLS = {
    2: WEB.parent / "adapters/fit-connect/bin/Release/net10.0/GovApi.FitConnect.dll",
    3: WEB.parent / "adapters/fit-connect-v3/bin/Release/net10.0/GovApi.FitConnect.V3.dll",
}
ASSETS = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
}


def require(valid):
    if not valid:
        raise ValueError('Invalid manifest fields.')


def load_plugins(paths):
    plugins = {}
    for path in paths:
        try:
            profile = json.loads(path.read_text(encoding="utf-8-sig"))
            country = profile["id"]
            require(type(profile["schema"]) is int and profile["schema"] == 1)
            require(re.fullmatch(r"[a-z]{2}", country) and country not in plugins)
            require(all(isinstance(profile[key], str) and profile[key].strip()
                       for key in ("country", "platform", "summary")))
            require(type(profile["bell"]) is bool and profile["steps"] and profile["fields"])
            require("test_adapter" not in profile or
                    (country == "de" and profile["test_adapter"] in FIT_CONNECT_ADAPTERS))
            require(isinstance(profile["steps"], list) and isinstance(profile["fields"], dict))
            require(all(re.fullmatch(r"[a-z][a-z_]{0,39}", field) and
                       isinstance(label, str) and label.strip()
                       for field, label in profile["fields"].items()))
            for step in profile["steps"]:
                require(all(isinstance(step[key], str) and step[key].strip()
                           for key in ("title", "detail", "source", "url")))
                url = urlsplit(step["url"])
                require(url.scheme == "https" and url.hostname and not url.username)
        except (KeyError, TypeError, ValueError, OSError) as error:
            raise ValueError(f"Invalid or duplicate plugin: {path}") from error
        plugins[country] = profile
    return plugins


def demo_receipt(profile, fields):
    if not isinstance(fields, dict) or fields.keys() != profile["fields"].keys():
        raise ValueError("Fill in the demo scenario fields.")
    if any(not isinstance(value, str) or not 1 <= len(value.strip()) <= 120
           for value in fields.values()):
        raise ValueError("Each field must contain 1 to 120 characters.")
    canonical = json.dumps({key: value.strip() for key, value in fields.items()}, sort_keys=True)
    digest = hashlib.sha256(f"{profile['id']}:{canonical}".encode()).hexdigest()
    return {"mode": "demo", "country": profile["id"], "receipt": f"DEMO-{digest[:12].upper()}"}


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def json_response(self, status, value):
        self.respond(status, json.dumps(value, ensure_ascii=False).encode(), "application/json")

    def check_host(self):
        port = self.server.server_port
        if self.headers.get("Host") not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
            self.json_response(HTTPStatus.FORBIDDEN, {"error": "Open the local application address."})
            return False
        return True

    def do_GET(self):
        if not self.check_host():
            return
        url = urlsplit(self.path)
        if url.path in ASSETS:
            name, content_type = ASSETS[url.path]
            self.respond(HTTPStatus.OK, (WEB / name).read_bytes(), content_type)
        elif url.path == "/api/plugins":
            profiles = {key: {**profile, "test_enabled": False} for key, profile in self.server.plugins.items()}
            if (adapter := self.server.fit_connect) is not None:
                profiles["de"].update(test_enabled=True, test_api_version=adapter.api_version)
            self.json_response(HTTPStatus.OK, list(profiles.values()))
        elif url.path == "/api/fit-connect/applications":
            self.fit_connect_response()
        elif url.path.startswith("/api/fit-connect/applications/"):
            self.fit_connect_response(url.path.removeprefix("/api/fit-connect/applications/"))
        elif url.path == "/api/fit-connect/notifications":
            if not self.server.fit_connect_bell:
                self.json_response(HTTPStatus.NOT_FOUND, {"error": "Germany TEST Bell is disabled."})
                return
            try:
                feed = self.server.fit_connect_bell.read()
            except FitConnectError:
                self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "The Bell archive is unavailable."})
            else:
                self.json_response(HTTPStatus.OK, feed)
        elif url.path == "/api/feed":
            country = parse_qs(url.query).get("country", [""])[0]
            profile = self.server.plugins.get(country)
            if not profile or not profile["bell"]:
                self.json_response(HTTPStatus.NOT_FOUND, {"error": "Notifications are unavailable for this country."})
                return
            path = self.server.feeds.get(country)
            try:
                if country == "de" and self.server.fit_connect_bell:
                    feed = self.server.fit_connect_bell.refresh()
                else:
                    feed = read_feed(path, country) if path else None
            except (OSError, ValueError, TypeError, FitConnectError, sqlite3.Error):
                self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "The Bell feed is unavailable."})
                return
            self.json_response(HTTPStatus.OK, feed)
        else:
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})

    def do_POST(self):
        if not self.check_host():
            return
        live = self.path == "/api/fit-connect/applications"
        if not live and self.path != "/api/mock":
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
            return
        origin = self.headers.get("Origin")
        if (live or origin) and origin != "http://" + self.headers["Host"]:
            self.json_response(HTTPStatus.FORBIDDEN, {"error": "The request came from a different origin."})
            return
        if self.headers.get_content_type() != "application/json":
            self.json_response(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Expected JSON."})
            return
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 1 <= size <= 8192:
                raise ValueError("The request size must be 1 to 8192 bytes.")
            request = json.loads(self.rfile.read(size))
            if live:
                self.fit_connect_response(request=request)
                return
            profile = self.server.plugins[request["country"]]
            receipt = demo_receipt(profile, request.get("fields"))
        except (json.JSONDecodeError, UnicodeDecodeError, TypeError, KeyError, AttributeError):
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": "Check the country and request structure."})
            return
        except ValueError as error:
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": str(error)})
            return
        self.json_response(HTTPStatus.OK, receipt)

    def fit_connect_response(self, ref=None, request=None):
        adapter = self.server.fit_connect
        if adapter is None:
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "FIT-Connect TEST is disabled."})
            return
        try:
            if self.command == "POST":
                if not isinstance(request, dict) or request.keys() != {"reference", "message"}:
                    raise ValueError("Expected an application reference and synthetic message.")
                result = adapter.send(request["reference"], request["message"])
            else:
                result = adapter.applications() if ref is None else adapter.status(ref)
        except ValueError as error:
            self.json_response(HTTPStatus.BAD_REQUEST, {"error": str(error)})
        except KeyError:
            self.json_response(HTTPStatus.NOT_FOUND, {"error": "Local application reference not found."})
        except (FitConnectError, sqlite3.Error):
            self.json_response(HTTPStatus.SERVICE_UNAVAILABLE, {
                "error": "The TEST request could not be confirmed. Check the application list before sending again."
            })
        else:
            self.json_response(HTTPStatus.OK, result)

    def log_request(self, code="-", size="-"):
        if self.path.startswith("/api/fit-connect/"):
            self.log_message("FIT-Connect TEST %s %s", self.command, code)
        else:
            super().log_request(code, size)

def read_feed(path, country):
    feed = json.loads(path.read_text(encoding="utf-8-sig"))
    if (not isinstance(feed, dict) or feed.get("country") != country or
            type(feed.get("schema")) is not int or feed["schema"] != 1 or
            feed.get("environment") != "demo" or
            not isinstance(feed.get("organization"), str) or
            not isinstance(feed.get("items"), list) or
            any(not isinstance(item, dict) or
                any(not isinstance(item.get(key), str) for key in ("id", "subject", "received_at"))
                for item in feed["items"])):
        raise ValueError(f"Invalid demo feed: {path}")
    return feed


def load_feeds(paths, plugins):
    feeds = {}
    for path in paths:
        # The file is configured by the operator and checked again on refresh.
        country = json.loads(path.read_text(encoding="utf-8-sig"))["country"]
        if country in feeds or not plugins.get(country, {}).get("bell"):
            raise ValueError(f"Unexpected or duplicate country in demo feed: {path}")
        read_feed(path, country)
        feeds[country] = path
    return feeds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plugin", type=Path, action="append", default=[])
    parser.add_argument("--feed", type=Path, action="append", default=[])
    parser.add_argument("--fit-connect-state", type=Path,
                        help="Enable Germany FIT-Connect TEST with a local SQLite database outside this checkout.")
    parser.add_argument("--fit-connect-api", type=int, choices=(2, 3),
                        help="Override the Submission API version for new Germany TEST applications.")
    parser.add_argument("--fit-connect-bell", type=Path, help="Path to the local GovAPI Bell bell.py importer.")
    parser.add_argument("--fit-connect-organization", help="Local organization alias for Germany TEST notifications.")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try:
        plugins = load_plugins(args.plugin)
        feeds = load_feeds(args.feed, plugins)
        fit_connect = None
        fit_connect_bell = None
        if args.fit_connect_state:
            plugin_adapter = plugins.get("de", {}).get("test_adapter")
            if plugin_adapter not in FIT_CONNECT_ADAPTERS:
                raise ValueError("Load the Germany FIT-Connect manifest before enabling TEST.")
            api_version = args.fit_connect_api or (2 if plugin_adapter == "fit-connect-v2" else 3)
            fit_connect = TestAdapter(FIT_CONNECT_DLLS, args.fit_connect_state, api_version)
        if args.fit_connect_bell or args.fit_connect_organization is not None:
            if (not fit_connect or not plugins["de"]["bell"] or not args.fit_connect_bell
                    or not args.fit_connect_organization or "de" in feeds):
                raise ValueError("Configure Germany TEST, the Bell importer and one organization alias together.")
            fit_connect_bell = FitConnectBell(fit_connect, args.fit_connect_bell, args.fit_connect_organization)
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except (OSError, TypeError, ValueError, KeyError, sqlite3.Error, FitConnectError) as error:
        parser.error(str(error))
    with server:
        server.plugins = plugins
        server.feeds = feeds
        server.fit_connect = fit_connect
        server.fit_connect_bell = fit_connect_bell
        print(f"GovAPI Hub · http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
