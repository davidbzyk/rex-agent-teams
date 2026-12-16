"""Run one team eval. Read only the declared settings and never execute an env file."""
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import urlsplit

JUDGE_ROUTES = {
    "claude-code": {
        "ANTHROPIC_BASE_URL": "${TEAM_MODEL_UPSTREAM}",
        "ANTHROPIC_AUTH_TOKEN": "${TEAM_MODEL_UPSTREAM_KEY}",
        "ANTHROPIC_API_KEY": "",
        "CLAUDE_CODE_OAUTH_TOKEN": ""
    },
    "agy": {
        "GOOGLE_GEMINI_BASE_URL": "${TEAM_MODEL_UPSTREAM}",
        "GEMINI_API_KEY": "${TEAM_MODEL_UPSTREAM_KEY}",
        "AGY_AUTH_JSON": "",
        "AGY_AUTH_JSON_PATH": ""
    }
}
HERE = Path(__file__).resolve().parent
FIELDS = {
    "TEAM_HARNESS_GIT_URL", "LANE_PROXY_ENV_FILE", "LANE_PROXY", "LANE_PROXY_KEY", "TEAM_MODEL_UPSTREAM",
    "TEAM_MODEL_UPSTREAM_KEY", "TEAM_MODEL_UPSTREAM_AUTH", "REWARDKIT_JUDGE",
    "REWARDKIT_MODEL", "CLAUDE_CODE_MODEL_EFFORT", "AGY_MODEL_EFFORT",
    "REWARDKIT_JUDGE_EFFORT", "REWARDKIT_REASONING_EFFORT",
}


def settings(path):
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        name, sep, value = line.strip().removeprefix("export ").partition("=")
        if sep and name.strip() in FIELDS:
            value = value.strip()
            if len(value) >= 2 and value[0] in "'\"" and value[-1] == value[0]:
                value = value[1:-1]
            if value:
                values[name.strip()] = value
    return values


def runtime(pin):
    if pin == "local":
        return []
    url = os.environ.get("TEAM_HARNESS_GIT_URL")
    if url:
        if not re.fullmatch(r"https://[\w.-]+/[\w./-]+", url):
            sys.exit("Use a credential-free HTTPS clone URL for TEAM_HARNESS_GIT_URL.")
        if not shutil.which("uv"):
            sys.exit("Install uv, then run ./start.sh --setup again.")
        os.environ.pop("PYTHONPATH", None)
        os.environ.pop("PYTHONHOME", None)
        return ["uv", "run", "--no-project", "--isolated", "--no-config", "--python", "3.13",
                "--with", f"team-harness[hub] @ git+{url}@{pin}"]
    workspace = os.environ.get("TRACE_TO_SKILL_WORKSPACE")
    if workspace:
        bindir = Path(workspace).expanduser().resolve() / "eval-env/bin"
        if (bindir / "harbor").is_file():
            os.environ["PATH"] = str(bindir) + os.pathsep + os.environ["PATH"]
            os.environ.pop("PYTHONPATH", None)
            return []
    sys.exit("Set TEAM_HARNESS_GIT_URL in .env or use a prepared TRACE_TO_SKILL_WORKSPACE. See SETUP.md.")


def proxy_pair(values):
    # Never combine an inherited key with a different host from a file.
    for source in (os.environ, values):
        for prefix in ("TEAM_MODEL_UPSTREAM", "LANE_PROXY"):
            if source.get(prefix) or source.get(prefix + "_KEY"):
                return source.get(prefix, "").rstrip("/"), source.get(prefix + "_KEY", "")
    path = os.environ.get("LANE_PROXY_ENV_FILE") or values.get("LANE_PROXY_ENV_FILE")
    if path:
        try:
            lane = settings(HERE / Path(path).expanduser())
        except (OSError, ValueError):
            sys.exit("Cannot read LANE_PROXY_ENV_FILE. Check its path and permissions.")
        return lane.get("LANE_PROXY", "").rstrip("/"), lane.get("LANE_PROXY_KEY", "")
    return "", ""


def configure(path):
    values = settings(path) if path.is_file() else {}
    url, key = proxy_pair(values)
    for name, value in values.items():
        if name not in ("LANE_PROXY", "LANE_PROXY_KEY", "LANE_PROXY_ENV_FILE"):
            os.environ.setdefault(name, value)
    os.environ.update(TEAM_MODEL_UPSTREAM=url, TEAM_MODEL_UPSTREAM_KEY=key)
    return url, key


def check_proxy(endpoint, key):
    cls = http.client.HTTPSConnection if endpoint.scheme == "https" else http.client.HTTPConnection
    try:
        conn = cls(endpoint.hostname, endpoint.port, timeout=10)
        conn.request("GET", endpoint.path + "/v1/models", headers={"Authorization": "Bearer " + key})
        response = conn.getresponse()
        if response.status != 200:
            sys.exit(f"CLI API proxy returned HTTP {response.status}. Check the URL and key.")
        models = json.load(response).get("data")
        if not isinstance(models, list) or not models:
            sys.exit("The CLI API proxy returned no models.")
        print(f"CLI API proxy accepted the key and listed {len(models)} models. No trial started.")
    except (OSError, ValueError, AttributeError, http.client.HTTPException):
        sys.exit("Could not read the CLI API model list. Check connectivity and the proxy URL.")


def main(pin, args):
    path = HERE / ".env"
    if "--env-file" in args or any(a.startswith("--env-file=") for a in args):
        sys.exit("Use .env beside start.sh to configure both the hub and the judge.")
    if args == ["--setup"] and not path.exists():
        with path.open("xb") as out:
            out.write((HERE / ".env.example").read_bytes())
        print("Created .env. Fill in your own settings before a live trial.", flush=True)
    if args == ["--setup"]:
        if path.is_file() and (source := settings(path).get("TEAM_HARNESS_GIT_URL")):
            os.environ.setdefault("TEAM_HARNESS_GIT_URL", source)
        cmd = [*runtime(pin), "python", "-c", "import team_harness.harbor, importlib.metadata as m; "
               "print('Team Harness is ready with Harbor', m.version('harbor'))"]
        os.execvp(cmd[0], cmd)

    url, key = configure(path)
    try:
        endpoint = urlsplit(url)
        _ = endpoint.port
    except ValueError:
        sys.exit("Invalid proxy URL or port.")
    if url and (endpoint.scheme not in ("http", "https") or not endpoint.hostname
                or endpoint.username is not None or endpoint.query or endpoint.fragment):
        sys.exit("Set the proxy root URL without credentials, query parameters or a fragment.")
    judge = os.environ.get("REWARDKIT_JUDGE", "")
    if args == ["--check"]:
        if not (url and key):
            sys.exit("Set LANE_PROXY and LANE_PROXY_KEY in .env before checking the proxy.")
        return check_proxy(endpoint, key)
    if not (url and key) and not any(a in args for a in ("--dry-run", "-h", "--help")):
        sys.exit("Missing proxy URL or key. Copy .env.example to .env and configure the team.")
    if not judge and any((HERE / "task/tests").rglob("judge.toml")) and "--dry-run" not in args:
        sys.exit("Set REWARDKIT_JUDGE in .env for this task's judge.")
    print("Team proxy", "configured" if url and key else "missing",
          "| Judge", judge or "unset", "| Use --check to test the proxy key.", flush=True)
    # The private builder links jobs to the selected round. Give converters the real
    # root so a trusted parent link does not look like a linked session inside it.
    jobs = (HERE / "jobs").resolve()
    cmd = [*runtime(pin), "harbor", "run", "-p", str(HERE / "task"), "-o", str(jobs),
           "-e", "team_harness.harbor:TeamEnvironment", "-a", "team_harness.harbor:TeamAgent"]
    if url and key and judge in ("claude-code", "agy"):
        # Preserve references in job configs. Harbor resolves them inside the verifier.
        route = JUDGE_ROUTES[judge]
        cmd.extend(["--allow-verifier-host", endpoint.hostname])
        for name, value in route.items():
            cmd.extend(["--ve", f"{name}={value}"])
    os.execvp(cmd[0], [*cmd, *args])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
