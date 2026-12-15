"""Shared helpers for the tests (standard library only)."""
import importlib.util, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

_tmp = None


def load_patcher():
    """Import ac_ereader_jp_patch.py as a fresh module (tests may change its constants)."""
    spec = importlib.util.spec_from_file_location("ac_ereader_jp_patch", os.path.join(ROOT, "ac_ereader_jp_patch.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def have_cc():
    return shutil.which(os.environ.get("CC", "gcc")) is not None


def build_host(name):
    """Compile tests/host/<name>.c against hook/ and return the executable's path."""
    global _tmp
    if _tmp is None:
        _tmp = tempfile.mkdtemp(prefix="acejp-tests-")
    exe = os.path.join(_tmp, name + (".exe" if os.name == "nt" else ""))
    if not os.path.exists(exe):
        subprocess.run([os.environ.get("CC", "gcc"), "-O2", "-Wall", "-Wno-unused-function",
                        "-I", os.path.join(ROOT, "hook"), "-o", exe,
                        os.path.join(ROOT, "tests", "host", name + ".c")], check=True)
    return exe


def run_host(exe, text):
    return subprocess.run([exe], input=text, capture_output=True, text=True, check=True).stdout.splitlines()
