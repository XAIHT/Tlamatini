# Installer file-association repair · 30 November 2026

Current version: **1.102.0-beta.1**.

Setup registered .flw and .fpmt, then failed while compiling the temporary
Add-Type source used to notify Explorer. The supplied log confirms that the .cs
file was missing; it does not identify what removed it. Recovery restored the
previous files and registrations.

SHChangeNotify is now declared in memory without compiling C# files. Ownership,
UserChoice and other applications' associations retain their existing rules.
The setup helper remains inside its own bounded Windows job, without additional
product windows.

The runner uses a private .ps1 through -File with UTF-8 output and readable
errors. -EncodedCommand emitted CLIXML even with -OutputFormat Text.
TEMP, TMP, TMPDIR, TLAMATINI_TEMP and PowerShell's module-analysis cache use a
unique directory beneath the installation's Temp/.setup-helpers, outside Windows
profiles. It is cleaned after the helper finishes.

Logs use ProgramData/XAIHT/Tlamatini/SetupLogs. If unavailable, setup tries an
application-owned location outside the removal tree and Windows profiles.
If neither location works, logging does not block recovery or removal.
There is no AppData fallback.

These regressions exercise source code and real Windows processes with isolated
registry keys; they do not constitute a product reinstallation. Existing compiled
installers still contain the earlier code: regenerate Installer.exe,
Uninstaller.exe and the package containing the corrected scripts.
Personal installations, databases and private configuration were not modified.
No commits were created.

## Visible verification

**110 checks per edition** passed: 6 real PowerShell helper regressions,
8 log-location tests, 28 recovery/lifecycle tests, 34 installer path tests and
34 isolated Windows registry checks. Python lint also passed. The new tests cover
native shell notification without Add-Type and with unusable TEMP, UTF-8 text,
errors without CLIXML, nonzero exits, timeouts and scratch cleanup.

Older Spanish harnesses retained some English message and test-key expectations;
those fixtures now check the actual Spanish behavior. They do not alter the
user's live associations.

Local evidence: C:/Development/XAIHT/artifacts/setup-registration-20261130/.
No compiled installer was run and no release was rebuilt in this verification.
Version **1.99.0** is unchanged.


