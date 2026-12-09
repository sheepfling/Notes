# When PowerShell 7 breaks a Windows PowerShell child process

> Type: troubleshooting
> Status: current
> Updated: 2026-12-09
> Tags: windows, powershell, subprocess

A script launched from `pwsh` reported that it couldn't read the execution
policy. The useful error was on stderr: Windows PowerShell found
`Get-ExecutionPolicy` in `Microsoft.PowerShell.Security` but couldn't load the
module. In this case, the policy was already `RemoteSigned`.

## Check which process is failing

`pwsh.exe` runs PowerShell 7. `powershell.exe` runs Windows PowerShell 5.1.
A launcher written in Python or another language can inherit PowerShell 7's
`PSModulePath` and pass it unchanged to Windows PowerShell. The child can then
find the wrong edition of a built-in module. A direct launch from `pwsh` may
work because PowerShell 7 filters the module path in that case; reproduce
through the same launcher that failed.

From a fresh Windows PowerShell 5.1 session, run:

```powershell
$PSVersionTable.PSVersion
Get-ExecutionPolicy -List
```

If that succeeds but the launcher still fails, capture the child's exit code
and stderr. Compare its `PSModulePath` with the clean 5.1 session before
changing any policy.

## Fix the launch environment

For a one-off workaround, start the original script from a fresh Windows
PowerShell 5.1 session. For a recurring launcher, supply a 5.1 module path to
that subprocess only. The probe supplies just the built-in module directory.
Windows PowerShell may add its usual 5.1 locations at startup.

```python
import os
import subprocess
from pathlib import Path

system32 = Path(os.environ["SystemRoot"]) / "System32"
legacy_home = system32 / "WindowsPowerShell" / "v1.0"
child_env = os.environ.copy()
child_env["PSModulePath"] = str(legacy_home / "Modules")

result = subprocess.run(
    [
        str(legacy_home / "powershell.exe"),
        "-NoProfile",
        "-NonInteractive",
        "-Command",
        "$ErrorActionPreference = 'Stop'; Get-ExecutionPolicy -Scope CurrentUser",
    ],
    env=child_env,
    capture_output=True,
    text=True,
    check=False,
    timeout=15,
)

policy = result.stdout.strip()
if result.returncode or not policy:
    detail = result.stderr.strip() or "no diagnostic output"
    raise RuntimeError(f"Policy lookup failed (exit {result.returncode}): {detail}")
print(policy)
```

Run the probe from the same PowerShell 7 session as the original launcher.
It should return the current-user policy, including `Undefined` if that
scope isn't configured. `Get-ExecutionPolicy -List` shows the other scopes.
If the launcher also calls 5.1 for other work, check those calls separately;
add compatible module directories only where required. `-NoProfile` keeps
startup scripts out of the probe but doesn't fix an inherited module path by
itself. This fix doesn't require `Bypass` or a change to execution policy.

References: [Microsoft's module-path inheritance notes][path] and
[Windows PowerShell command-line options][exe].

[path]: https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_psmodulepath?view=powershell-5.1
[exe]: https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_powershell_exe?view=powershell-5.1
