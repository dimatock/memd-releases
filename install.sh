#!/bin/sh
# Installs memctl from https://github.com/dimatock/memd-releases into BINDIR
# (default ~/.local/bin). VERSION=vX.Y.Z picks a release, by default the latest.
set -eu

# All in one function: a download cut short by `curl | sh` runs nothing.
main() {
	repo=dimatock/memd-releases
	fail() { echo "memctl install: $*" >&2; exit 1; }
	[ -n "${BINDIR:-}" ] || [ -n "${HOME:-}" ] || fail "HOME is not set: set BINDIR"
	bindir=${BINDIR:-$HOME/.local/bin}
	case $bindir in ?*/) bindir=${bindir%/} ;; esac
	version=${VERSION:-}

	case $(uname -s) in
	Linux) os=linux ;;
	Darwin) os=darwin ;;
	*) fail "no memctl build for $(uname -s)" ;;
	esac
	case $(uname -m) in
	x86_64 | amd64) arch=amd64 ;;
	aarch64 | arm64) arch=arm64 ;;
	*) fail "no memctl build for $(uname -m)" ;;
	esac
	# Under Rosetta uname -m says x86_64 on Apple silicon: take the native build.
	if [ "$os" = darwin ] && [ "$arch" = amd64 ] && [ "$(sysctl -n hw.optional.arm64 2>/dev/null || true)" = 1 ]; then
		arch=arm64
	fi
	asset=memctl-$os-$arch

	if command -v sha256sum >/dev/null 2>&1; then
		digest() { sha256sum "$1" | cut -d' ' -f1; }
	elif command -v shasum >/dev/null 2>&1; then
		digest() { shasum -a 256 "$1" | cut -d' ' -f1; }
	else
		fail "sha256sum or shasum is required"
	fi

	tmp=$(mktemp -d)
	new=
	trap 'rm -rf "$tmp"; [ -z "$new" ] || rm -f "$new"' EXIT
	trap 'exit 1' HUP INT TERM

	if command -v curl >/dev/null 2>&1; then
		fetch() { curl -fsSL -o "$2" "$1"; }
		# The latest release by name, so that the binary and its checksum come from one release.
		if [ -z "$version" ]; then
			latest=$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://github.com/$repo/releases/latest") ||
				fail "cannot reach https://github.com/$repo/releases/latest"
			version=${latest##*/}
			case $version in v[0-9]*) ;; *) fail "no release in https://github.com/$repo/releases" ;; esac
		fi
	elif command -v wget >/dev/null 2>&1; then
		if wget --version >/dev/null 2>&1; then
			# GNU wget: -q would hide why a download failed.
			fetch() { wget -nv -O "$2" "$1" 2>"$tmp/wget.log" || { cat "$tmp/wget.log" >&2; return 1; }; }
		else
			fetch() { wget -q -O "$2" "$1"; }
		fi
		if [ -z "$version" ]; then
			# The last redirect of releases/latest names the release, in GNU and busybox wget alike.
			latest=$(wget -S --spider "https://github.com/$repo/releases/latest" 2>&1 |
				tr -d '\r' | sed -n 's#^ *[Ll]ocation: *\([^ ]*\).*#\1#p' | grep '/releases/tag/' | tail -n 1 || true)
			version=${latest##*/}
			case $version in v[0-9]*) ;; *) version= ;; esac
		fi
	else
		fail "curl or wget is required"
	fi
	if [ -n "$version" ]; then
		base=https://github.com/$repo/releases/download/$version
	else
		base=https://github.com/$repo/releases/latest/download
	fi

	fetch "$base/$asset" "$tmp/$asset" || fail "cannot download $base/$asset"
	fetch "$base/$asset.sha256" "$tmp/$asset.sha256" || fail "cannot download $base/$asset.sha256"
	[ "$(digest "$tmp/$asset")" = "$(cut -c1-64 "$tmp/$asset.sha256")" ] || fail "checksum mismatch for $asset"

	# Hooks run memctl while it is replaced: rename, never rewrite in place.
	mkdir -p "$bindir"
	new=$(mktemp "$bindir/.memctl.XXXXXX")
	cp "$tmp/$asset" "$new"
	chmod 0755 "$new"
	mv -f "$new" "$bindir/memctl"
	new=
	echo "installed memctl ${version:-(latest)} ($os-$arch) into $bindir/memctl"

	case $bindir in
	*[[:space:]]*) echo "warning: $bindir contains spaces; the memory server entry runs memctl by absolute path: install with a BINDIR without spaces" >&2 ;;
	esac
	case ":$PATH:" in
	*":$bindir:"*) ;;
	*) echo "$bindir is not in PATH: add it to your shell profile" ;;
	esac
	found=$(command -v memctl 2>/dev/null || true)
	if [ -n "$found" ] && [ "$found" != "$bindir/memctl" ]; then
		echo "memctl on PATH is $found, not $bindir/memctl: remove it or reorder PATH"
	fi
	if [ -n "${HOME:-}" ] && [ ! -f "$HOME/.config/memd/config.json" ]; then
		echo "first install: memctl login <server-url>"
	fi
}

main "$@"
