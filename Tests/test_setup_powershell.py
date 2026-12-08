# Tlamatini Author Banner — Angela López Mendoza · @angelahack1
"""Real Windows helper regressions. Run from a verified visible console."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from setup_windows import run_powershell  # noqa: E402


@unittest.skipUnless(sys.platform == "win32", "Windows PowerShell required")
class SetupPowerShellTests(unittest.TestCase):
    def setUp(self):
        owned = ROOT / "Temp" / "setup-powershell-tests"
        owned.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix="López space-", dir=owned)
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

    def invoke(self, source, *, timeout=20):
        script = self.folder / "helper.ps1"
        script.write_text(source, encoding="utf-8-sig")
        return run_powershell(script, timeout=timeout)

    def test_text_output_preserves_unicode_without_clixml(self):
        output = self.invoke("Write-Host 'Español: acción, López'; Write-Output 'ready'")
        self.assertIn("Español: acción, López", output)
        self.assertIn("ready", output)
        self.assertNotIn("CLIXML", output)
        self.assertNotIn("<Objs", output)

    def test_error_message_is_plain_text(self):
        with self.assertRaises(RuntimeError) as result:
            self.invoke("Write-Host 'before failure'; throw 'REGISTRATION_DENIED: acción'")
        self.assertIn("REGISTRATION_DENIED: acción", str(result.exception))
        self.assertNotIn("CLIXML", str(result.exception))
        self.assertNotIn("<Objs", str(result.exception))
        self.assertFalse((self.folder / "Temp" / ".setup-helpers").exists())

    def test_native_failure_exit_is_not_hidden(self):
        # The failure still stops setup. The window gets words; the setup log keeps the exit code.
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), self.assertRaises(RuntimeError) as raised:
            self.invoke("& cmd.exe /d /c exit 7")
        self.assertNotIn("exit 7", str(raised.exception))
        self.assertIn("exit code 7", printed.getvalue())

    def test_child_uses_owned_scratch_and_parent_environment_is_unchanged(self):
        names = ("TEMP", "TMP", "TMPDIR", "TLAMATINI_TEMP", "PSModuleAnalysisCachePath")
        before = {name: os.environ.get(name) for name in names}
        output = self.invoke(
            "@{temp=$env:TEMP;tmp=$env:TMP;tmpdir=$env:TMPDIR;"
            "tl=$env:TLAMATINI_TEMP;cache=$env:PSModuleAnalysisCachePath} | ConvertTo-Json -Compress")
        paths = json.loads(output)
        scratch = Path(paths["temp"])
        self.assertTrue(scratch.is_relative_to(self.folder / "Temp" / ".setup-helpers"))
        self.assertEqual({paths[name] for name in ("temp", "tmp", "tmpdir", "tl")}, {str(scratch)})
        self.assertEqual(Path(paths["cache"]).parent, scratch)
        self.assertFalse(scratch.exists(), "Completed helper scratch must be cleaned")
        self.assertFalse(scratch.parent.exists(), "No empty helper directory should remain")
        self.assertEqual(before, {name: os.environ.get(name) for name in names})

    def test_hung_helper_is_bounded(self):
        with self.assertRaisesRegex(RuntimeError, "exceeded 1 seconds"):
            self.invoke("Start-Sleep -Seconds 30", timeout=1)

    def test_actual_registration_wrappers_and_notification_without_compiler(self):
        import winreg
        key = r"Software\XAIHT\Tlamatini\FileAssociationTests\Setup_" + uuid.uuid4().hex
        registry = "HKCU:\\" + key
        for name in ("flow_file_associations.ps1", "register_flw.ps1", "register_fpmt.ps1",
                     "unregister_flw.ps1", "unregister_fpmt.ps1", "Tlamatini.ico"):
            shutil.copy2(ROOT / name, self.folder / name)
        (self.folder / "Tlamatini.exe").write_bytes(b"fixture; never executed")
        script = """
$testRoot = '__REGISTRY__'
function Add-Type { throw 'Unexpected disk compiler invocation' }
try {
    & "$PSScriptRoot/register_flw.ps1" -RegistryRoot $testRoot
    foreach($id in 'Tlamatini.FlowFile','Tlamatini.PromptFlowFile') {
        $owner = (Get-Item -LiteralPath "$testRoot/Classes/$id").GetValue('TlamatiniInstallDir')
        if($owner -ne $PSScriptRoot){throw 'Wrong registered owner'}
    }
    . "$PSScriptRoot/flow_file_associations.ps1" -Action Status -RegistryRoot $testRoot | Out-Null
    $blocked = Join-Path $PSScriptRoot 'not-a-temp-directory'
    [IO.File]::WriteAllText($blocked,'not a directory')
    $env:TEMP=$env:TMP=$blocked
    Send-FlowAssociationChange
    Send-FlowAssociationChange
    & "$PSScriptRoot/unregister_flw.ps1" -RegistryRoot $testRoot
    if(Test-Path -LiteralPath "$testRoot/Classes/Tlamatini.FlowFile"){throw 'Registration remains'}
    & "$PSScriptRoot/register_fpmt.ps1" -RegistryRoot $testRoot
    & "$PSScriptRoot/unregister_fpmt.ps1" -RegistryRoot $testRoot
    Write-Output 'PASS actual wrappers and native notification without disk compilation'
} finally {
    if(Test-Path -LiteralPath $testRoot){Remove-Item -LiteralPath $testRoot -Recurse}
}
""".replace("__REGISTRY__", registry)
        self.assertIn("PASS actual wrappers", self.invoke(script))
        with self.assertRaises(FileNotFoundError):
            winreg.OpenKey(winreg.HKEY_CURRENT_USER, key)


if __name__ == "__main__":
    unittest.main(verbosity=2)
