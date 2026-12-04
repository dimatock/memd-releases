# Installs memctl for Windows from https://github.com/dimatock/memd-releases into
# $env:BINDIR (default %USERPROFILE%\.local\bin) and adds that folder to the user
# PATH. $env:VERSION = 'vX.Y.Z' picks a release, by default the latest.
# Windows PowerShell 5.1 or PowerShell 7:
#   irm https://raw.githubusercontent.com/dimatock/memd-releases/main/install.ps1 | iex

# All in one script block: a download cut short runs nothing.
& {
    Set-StrictMode -Version 2.0
    $ErrorActionPreference = 'Stop'
    # Progress output makes Invoke-WebRequest many times slower in PowerShell 5.1.
    $ProgressPreference = 'SilentlyContinue'
    # PowerShell 5.1 may still offer only TLS 1.0, which GitHub refuses.
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    $repo = 'dimatock/memd-releases'
    # throw, not exit: under iex, exit would close the user's own window.
    function Fail([string]$message) { throw "memctl install: $message" }

    $arch = $env:PROCESSOR_ARCHITEW6432
    if (-not $arch) { $arch = $env:PROCESSOR_ARCHITECTURE }
    # Windows 11 on ARM runs the amd64 build under emulation.
    if ($arch -ne 'AMD64' -and $arch -ne 'ARM64') { Fail "no memctl build for $arch" }
    $asset = 'memctl-windows-amd64.exe'

    # A relative BINDIR is taken from the current folder: PATH needs it absolute.
    if ($env:BINDIR) { $bindir = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($env:BINDIR)) }
    elseif ($env:USERPROFILE) { $bindir = Join-Path $env:USERPROFILE '.local\bin' }
    else { Fail 'USERPROFILE is not set: set $env:BINDIR' }
    # A drive root keeps its backslash: C: alone is the current folder of drive C.
    if ($bindir -notmatch '^[A-Za-z]:\\$') { $bindir = $bindir.TrimEnd('\') }
    $bindirKey = $bindir.TrimEnd('\')
    $version = $env:VERSION

    if (-not $version) {
        # The latest release by name, so that the binary and its checksum come from one release.
        try {
            $r = Invoke-WebRequest -UseBasicParsing -Method Head -Uri "https://github.com/$repo/releases/latest"
        } catch {
            Fail "cannot reach https://github.com/$repo/releases/latest: $($_.Exception.Message)"
        }
        $res = $r.BaseResponse
        if ($res.PSObject.Properties['ResponseUri']) { $final = $res.ResponseUri } else { $final = $res.RequestMessage.RequestUri }
        $version = ([string]$final).TrimEnd('/').Split('/')[-1]
        if ($version -notmatch '^v[0-9]') { Fail "no release in https://github.com/$repo/releases" }
    }
    $base = "https://github.com/$repo/releases/download/$version"

    $tmp = Join-Path ([IO.Path]::GetTempPath()) ('memctl-install-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $tmp | Out-Null
    $new = $null
    try {
        foreach ($name in @($asset, "$asset.sha256")) {
            try {
                Invoke-WebRequest -UseBasicParsing -Uri "$base/$name" -OutFile (Join-Path $tmp $name)
            } catch {
                Fail "cannot download $base/${name}: $($_.Exception.Message)"
            }
        }
        $want = ([IO.File]::ReadAllText((Join-Path $tmp "$asset.sha256")).Trim() -split '\s+')[0].ToLowerInvariant()
        $got = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $tmp $asset)).Hash.ToLowerInvariant()
        if ($got -ne $want) { Fail "checksum mismatch for $asset" }

        New-Item -ItemType Directory -Force -Path $bindir | Out-Null
        $target = Join-Path $bindir 'memctl.exe'
        $new = Join-Path $bindir ('.memctl-' + [guid]::NewGuid().ToString('N') + '.exe')
        Copy-Item -LiteralPath (Join-Path $tmp $asset) -Destination $new
        # Copies set aside by earlier installs; one still running stays until next time.
        Get-ChildItem -LiteralPath $bindir -Filter 'memctl.exe.old-*' -ErrorAction SilentlyContinue |
            Remove-Item -Force -ErrorAction SilentlyContinue
        # Hooks may be running memctl.exe: Windows refuses to overwrite a running
        # exe but lets it be renamed, so the old one is moved aside first.
        $old = $null
        if (Test-Path -LiteralPath $target) {
            $old = "$target.old-" + [guid]::NewGuid().ToString('N')
            Move-Item -LiteralPath $target -Destination $old
        }
        try {
            Move-Item -LiteralPath $new -Destination $target
        } catch {
            if ($old) { Move-Item -LiteralPath $old -Destination $target -ErrorAction SilentlyContinue }
            throw
        }
        $new = $null
        if ($old) { Remove-Item -LiteralPath $old -Force -ErrorAction SilentlyContinue }
    } finally {
        Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue
        if ($new) { Remove-Item -LiteralPath $new -Force -ErrorAction SilentlyContinue }
    }
    Write-Host "installed memctl $version (windows-amd64) into $target"

    if ($bindir -match '\s') {
        Write-Warning "$bindir contains spaces; the memory server entry runs memctl by absolute path: install with a BINDIR without spaces"
    }

    # The user PATH is read and written unexpanded: values such as %USERPROFILE%
    # in it must stay as they are.
    $key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Environment')
    try {
        $userPath = [string]$key.GetValue('Path', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
        $listed = @($userPath -split ';' | Where-Object { $_ } |
            Where-Object { [Environment]::ExpandEnvironmentVariables($_).TrimEnd('\') -ieq $bindirKey })
        if ($listed.Count -eq 0) {
            $kind = [Microsoft.Win32.RegistryValueKind]::ExpandString
            if ($userPath) { $key.SetValue('Path', $userPath.TrimEnd(';') + ';' + $bindir, $kind) }
            else { $key.SetValue('Path', $bindir, $kind) }
            # Setting and removing a variable through .NET tells running programs
            # that the environment changed; new terminals then see the PATH.
            [Environment]::SetEnvironmentVariable('MEMD_INSTALL_REFRESH', '1', 'User')
            [Environment]::SetEnvironmentVariable('MEMD_INSTALL_REFRESH', $null, 'User')
            Write-Host "added $bindir to the user PATH: open a new terminal to use memctl"
        }
    } finally {
        $key.Close()
    }
    if (-not (@($env:Path -split ';') | Where-Object { $_.TrimEnd('\') -ieq $bindirKey })) {
        $env:Path = "$env:Path;$bindir"
    }

    $found = Get-Command memctl.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found -and $found.Path -ine $target) {
        Write-Host "memctl on PATH is $($found.Path), not $($target): remove it or reorder PATH"
    }
    if ($env:USERPROFILE -and -not (Test-Path -LiteralPath (Join-Path $env:USERPROFILE '.config\memd\config.json'))) {
        Write-Host 'first install: memctl login <server-url>'
    }
}
