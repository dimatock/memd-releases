"""Manual and daily project audits share the installed isolated runner."""
import argparse
import hashlib
import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys
import tempfile

from archivarius_config import contract_in, load_config, local_path, server_origin


RUNNER = Path(__file__).resolve().with_name("memd-archivarius")
RENAME_BUILD_SHA256 = "37bcc046721456e8a2574c38a823da8f72249807aa5ef73a221cca42bf641639"


def runner_evidence(path):
    digest = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    # Only the rename-only build is equivalent to the old runner. Any later edit
    # must invalidate the checkpoint, including edits made by a local operator.
    if path.name == RUNNER.name and digest == RENAME_BUILD_SHA256:
        return [str(path.with_name("memd-archivarius-codex")),
                "d187236f10c291fc82ec5c4dbc56917493d166be2c2c8585e072c7288cf2d325"]
    return [str(path), digest]


def server_target(args):
    site = load_config(required=bool(args.config), path=args.config)
    url = contract_in(args.project) if not args.profile_home or args.explicit_project else ""
    if site:
        personal = site.get("personal", {})
        root = local_path(personal.get("root")).resolve()
        origin = server_origin(personal.get("url", ""))
        if url and (url != origin or not args.project.is_relative_to(root)):
            raise ValueError("Current project is outside the configured personal server or root")
        return root, origin
    if not url:
        raise ValueError("Run from a connected project or configure personal.root and personal.url")
    return args.project.parent, server_origin(url)


def audit_command(args):
    target = (["--server-root", str(args.root), "--server-url", args.url]
              if args.scope == "server" else ["--project", str(args.project)])
    command = [sys.executable, str(RUNNER), *target,
               "--contour", args.contour, "--client", args.client, "--limit", str(args.limit),
               "--mode", args.mode]
    if args.profile_home:
        command += ["--profile-home", str(args.profile_home)]
    if args.truststore_dir:
        command += ["--truststore-dir", str(args.truststore_dir)]
    if args.recall_interval_days:
        command += ["--recall-interval-days", str(args.recall_interval_days)]
    if args.phase:
        command += ["--phase", args.phase]
    if args.config and not args.profile_home:
        command += ["--config", str(args.config)]
    if not args.notify:
        command.append("--no-notify")
    if args.action == "schedule":
        command.append("--wait-lock")
    return command


def job_path(args):
    key = f"{args.project}\0{args.contour}\0{args.phase or ''}"
    if args.scope == "server":
        key = f"server\0{args.root}\0{args.url}"
    if args.profile_home:
        key += f"\0{args.profile_home}"
    digest = hashlib.sha256(key.encode()).hexdigest()[:20]
    return Path.home() / "Library/LaunchAgents" / f"local.memd.archivarius.{digest}.plist"


def job(args, path):
    hour, minute = map(int, args.at.split(":"))
    dirs = [Path(sys.executable).parent, Path.home() / ".local/bin",
            Path("/opt/homebrew/bin"), Path("/usr/local/bin"), Path("/usr/bin"), Path("/bin")]
    logs = Path.home() / "Library/Logs/memd-archivarius"
    logs.mkdir(mode=0o700, parents=True, exist_ok=True)
    log = logs / f"{path.stem}.log"
    if logs.is_symlink() or log.is_symlink():
        raise ValueError("Refusing symlinked launch log")
    return {"StandardOutPath": str(log), "StandardErrorPath": str(log),
            "Label": path.stem, "ProgramArguments": audit_command(args),
            "StartCalendarInterval": {"Hour": hour, "Minute": minute},
            "EnvironmentVariables": {"PATH": os.pathsep.join(map(str, dirs))},
            "ProcessType": "Background", "Umask": 0o077}


def launchctl(*args):
    return subprocess.run(["/bin/launchctl", *args], stdout=subprocess.DEVNULL,
                          stderr=subprocess.PIPE, text=True, timeout=20)


def loaded(target):
    result = launchctl("print", target)
    if result.returncode == 0:
        return True
    if result.returncode == 113 or "Could not find service" in result.stderr:
        return False
    raise ValueError("Cannot determine launchd job status")


def store_job(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        out.write(data)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def manage(args):
    if sys.platform != "darwin":
        raise ValueError("Schedule management requires macOS launchd")
    path = job_path(args)
    domain = f"gui/{os.getuid()}"
    target = f"{domain}/{path.stem}"
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Refusing symlinked LaunchAgent")
    original = path.read_bytes() if path.exists() else None
    existing = plistlib.loads(original) if original is not None else {}
    if original is not None and (path.stat().st_uid != os.getuid() or existing.get("Label") != path.stem):
        raise ValueError("Unrecognized LaunchAgent")
    active = loaded(target)
    if args.action == "status":
        print(f"{path.stem}: installed={bool(existing)} loaded={active}",
              existing.get("StartCalendarInterval", {}))
        return 0
    if active and not existing:
        raise ValueError("Loaded job has no matching plist")
    if args.action == "disable":
        if active and launchctl("bootout", target).returncode:
            raise ValueError("Could not unload job; plist retained")
        path.unlink(missing_ok=True)
        print(f"{path.stem}: disabled")
        return 0

    desired = job(args, path)
    if active and existing == desired:
        print(f"{path.stem}: already scheduled")
        return 0
    if active and launchctl("bootout", target).returncode:
        raise ValueError("Could not unload previous schedule")
    try:
        if existing != desired:
            store_job(path, plistlib.dumps(desired))
        if launchctl("bootstrap", domain, str(path)).returncode:
            raise ValueError("Could not load schedule")
    except (OSError, ValueError, subprocess.SubprocessError):
        if original is None:
            path.unlink(missing_ok=True)
        else:
            store_job(path, original)
            if active and launchctl("bootstrap", domain, str(path)).returncode:
                raise ValueError("Previous plist restored but not loaded")
        raise
    print(f"{path.stem}: scheduled daily at {args.at}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "schedule", "status", "disable"))
    parser.add_argument("--project", type=Path)
    parser.add_argument("--scope", choices=("server", "project"))
    parser.add_argument("--contour", choices=("personal", "work"), default="personal")
    parser.add_argument("--phase", choices=("personal", "common"))
    parser.add_argument("--at")
    parser.add_argument("--client", choices=("codex", "claude", "opencode"), default="codex")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--mode", choices=("report", "revise"), default="revise")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--profile-home", type=Path)
    parser.add_argument("--truststore-dir", type=Path)
    parser.add_argument("--recall-interval-days", type=int)
    parser.add_argument("--validate-config", action="store_true")
    parser.add_argument("--notify", action="store_true")
    args = parser.parse_args(argv)
    args.scope = args.scope or ("project" if args.project or args.contour == "work" else "server")
    if args.scope == "server" and args.contour == "work":
        parser.error("--contour work supports project scope only")
    args.explicit_project = bool(args.project)
    if args.profile_home:
        if args.config:
            parser.error("--profile-home uses its own config")
        args.profile_home = args.profile_home.expanduser().resolve()
        args.config = args.profile_home / ".config/memd/archivarius.local.toml"
        if args.contour == "work" and not args.project:
            site = load_config(required=True, path=args.config)
            args.project = local_path(site.get("work", {}).get("project"))
    elif not args.config and os.environ.get("MEMD_ARCHIVARIUS_CONFIG"):
        args.config = Path(os.environ["MEMD_ARCHIVARIUS_CONFIG"])
    if args.truststore_dir:
        args.truststore_dir = args.truststore_dir.expanduser().resolve()
    if args.validate_config and args.action != "run":
        parser.error("--validate-config requires run")
    if args.recall_interval_days is not None and (
            args.recall_interval_days < 1 or args.mode != "revise" or args.phase
            or args.client == "opencode" or (args.scope == "project" and args.contour != "work")):
        parser.error("Recall requires a positive interval and a full server or work revise run with Codex or Claude")
    args.project = (args.project or Path.cwd()).expanduser().resolve()
    if args.config:
        args.config = args.config.expanduser().resolve()
    if args.phase and args.contour != "work":
        parser.error("--phase requires --contour work")
    if args.limit < 1:
        parser.error("--limit must be positive")
    if args.action == "schedule":
        if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", args.at or ""):
            parser.error("schedule requires --at HH:MM (local time)")
    elif args.at:
        parser.error("--at is only for schedule")
    if args.scope == "server":
        args.root, args.url = server_target(args)
        print(f"scope=server root={args.root} url={args.url}", flush=True)
    if args.action == "run":
        return subprocess.run(audit_command(args) + (["--validate-config"] if args.validate_config else [])).returncode
    if args.action == "schedule":
        subprocess.run([*audit_command(args), "--validate-config"], check=True)
    return manage(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, plistlib.InvalidFileException, subprocess.SubprocessError) as error:
        sys.exit(f"archivarius: {error}")
