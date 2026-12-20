# Nocturne editor start-up (copied to <project>/Content/Python/init_unreal.py by hand; keep the two copies the same).
# Starts the suspect brain on this PC when the editor opens, so pressing Play is enough.
# It uses the Python that ships inside Unreal Engine; nothing is installed. The brain listens on
# 127.0.0.1 only and is stopped when the editor closes.
import atexit, os, socket, subprocess, sys
import unreal

REPO = globals().get('REPO') or os.environ.get('NOCTURNE_REPO') or r'C:\Users\jacob\nocturne'      # NOCTURNE_REPO in the environment on another PC
PORT = 8765

def _running():
    s = socket.socket()
    s.settimeout(0.3)
    try:
        return s.connect_ex(('127.0.0.1', PORT)) == 0
    finally:
        s.close()

def _python():
    root = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.engine_dir()), 'Binaries', 'ThirdParty', 'Python3')
    for folder, _, files in os.walk(root):
        if 'python.exe' in files:
            return os.path.join(folder, 'python.exe')
    return None

if _running():
    unreal.log('[Nocturne] Suspect brain already running on port %d' % PORT)
elif not os.path.isdir(os.path.join(REPO, 'tools', 'suspect_brain')):
    unreal.log_warning('[Nocturne] Suspect brain not found at ' + REPO)
else:
    exe = _python()
    if exe is None:
        unreal.log_warning('[Nocturne] No python.exe inside the engine; start tools/start_brain.ps1 by hand')
    else:
        # --test: the editor's brain answers /give so the automated tests can set a notebook up. A released game does not pass it.
        proc = subprocess.Popen([exe, '-m', 'tools.suspect_brain.server', '--port', str(PORT), '--test'], cwd=REPO,
                                creationflags=0x08000000)   # no console window
        atexit.register(proc.terminate)
        unreal.log('[Nocturne] Suspect brain started (process %d)' % proc.pid)