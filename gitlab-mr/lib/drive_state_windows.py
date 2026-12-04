"""Windows private-file ACL boundary for the Driver journal; no external packages."""
from __future__ import annotations

import os
from pathlib import Path
import stat
import subprocess


_ACL_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$created = $false
try {
    $path = $env:GITLAB_MR_STATE_PATH
    $sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
    if ($env:GITLAB_MR_STATE_ACTION -ne 'check') {
        $acl = New-Object System.Security.AccessControl.FileSecurity
        $acl.SetOwner($sid)
        $acl.SetAccessRuleProtection($true,$false)
        $rule = New-Object System.Security.AccessControl.FileSystemAccessRule($sid,'FullControl','Allow')
        $acl.AddAccessRule($rule)
        if ($env:GITLAB_MR_STATE_ACTION -in @('create','new')) {
            try {
                $stream = New-Object System.IO.FileStream($path,[System.IO.FileMode]::CreateNew,
                    [System.Security.AccessControl.FileSystemRights]::FullControl,
                    [System.IO.FileShare]::ReadWrite,4096,[System.IO.FileOptions]::None,$acl)
                $created = $true
                $stream.Dispose()
            } catch {
                if ($env:GITLAB_MR_STATE_ACTION -eq 'new' -or -not [System.IO.File]::Exists($path)) { throw }
            }
        }
    }
    if ([System.IO.File]::GetAttributes($path) -band [System.IO.FileAttributes]::ReparsePoint) { throw 'state_acl_failed' }
    $acl = [System.IO.File]::GetAccessControl($path)
    if ($acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value -ne $sid.Value) { throw 'state_acl_failed' }
    if (-not $acl.AreAccessRulesProtected) { throw 'state_acl_failed' }
    $ownAccess = $false
    foreach ($rule in $acl.GetAccessRules($true,$true,[System.Security.Principal.SecurityIdentifier])) {
        if ($rule.AccessControlType -eq 'Allow') {
            if ($rule.IdentityReference.Value -ne $sid.Value -and $rule.IdentityReference.Value -ne 'S-1-5-18') { throw 'state_acl_failed' }
            if ($rule.IdentityReference.Value -eq $sid.Value) { $ownAccess = $true }
        }
    }
    if (-not $ownAccess) { throw 'state_acl_failed' }
    Write-Output 'PRIVATE'
} catch {
    if ($created -and $env:GITLAB_MR_STATE_ACTION -eq 'new') {
        try { [System.IO.File]::Delete($path) } catch { }
    }
    exit 3
}
"""


def private_file(path: Path, *, action: str = "check") -> None:
    """Check files or atomically create private locks (create) / exclusive temps (new).

    Existing ACLs are never changed. A colliding temporary filename is rejected.
    """
    if action not in {"check", "create", "new"}:
        raise ValueError("state_acl_failed")
    try:
        info = path.lstat()
    except FileNotFoundError:
        if action not in {"create", "new"}:
            raise ValueError("state_acl_failed") from None
    else:
        if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("state_acl_failed")
    # Do not send GitLab tokens or unrelated user credentials to the helper process.
    environment = {key: value for key, value in os.environ.items()
                   if key.upper() in {"SYSTEMROOT", "WINDIR", "TEMP", "TMP"}}
    environment["GITLAB_MR_STATE_PATH"] = str(path.absolute())
    environment["GITLAB_MR_STATE_ACTION"] = action
    executable = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        result = subprocess.run([str(executable), "-NoProfile", "-NonInteractive", "-Command", "-"],
                                input=_ACL_SCRIPT + "\n", text=True, encoding="utf-8", errors="replace",
                                capture_output=True, timeout=30,
                                env=environment, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("state_acl_failed") from None
    if result.returncode != 0 or result.stdout.strip() != "PRIVATE":
        raise ValueError("state_acl_failed")
