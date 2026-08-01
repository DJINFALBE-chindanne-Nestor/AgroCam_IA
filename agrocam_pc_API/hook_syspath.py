"""
hook_syspath.py — Runtime hook PyInstaller pour AgroCam IA
Compatibilité : Python 3.8+, Windows / Linux / macOS, mode frozen et mode script.
"""

import sys
import os
from pathlib import Path

#  1. MASQUAGE IMMÉDIAT DE LA CONSOLE WINDOWS

def _hide_all_consoles():
    """
    Masque TOUTE fenêtre console/PowerShell sur Windows.
    Appelé avant même l'import de PyQt5.
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        user32   = ctypes.windll.user32

        # Masquer la fenêtre console courante (si elle existe)
        hwnd = kernel32.GetConsoleWindow()
        if hwnd:
            user32.ShowWindow(hwnd, 0)  # SW_HIDE = 0

        # Désactiver complètement l'héritage de console pour ce processus
        # Évite que subprocess/joblib/multiprocessing héritent d'une console visible
        kernel32.FreeConsole()
    except Exception:
        pass


# Exécution immédiate — avant tout le reste
_hide_all_consoles()

#  2. PATCH SUBPROCESS GLOBAL — bloquer toute nouvelle console enfant

def _patch_subprocess_no_window():
    """
    Monkey-patch subprocess.Popen pour ajouter CREATE_NO_WINDOW + SW_HIDE
    sur Windows, sans modifier les args de l'appelant.
    """
    if sys.platform != "win32":
        return
    try:
        import subprocess
        import ctypes

        _CREATE_NO_WINDOW = 0x08000000
        _DETACHED_PROCESS = 0x00000008

        # STARTUPINFO masquant la fenêtre
        si = subprocess.STARTUPINFO()
        si.dwFlags    = subprocess.STARTF_USESHOWWINDOW | subprocess.STARTF_USESTDHANDLES
        si.wShowWindow = 0  # SW_HIDE

        _OrigPopen = subprocess.Popen

        class _SilentPopen(_OrigPopen):
            def __init__(self, *args, **kwargs):
                # Ajouter CREATE_NO_WINDOW si pas déjà set
                flags = kwargs.get('creationflags', 0)
                kwargs['creationflags'] = flags | _CREATE_NO_WINDOW
                # Ajouter STARTUPINFO si pas déjà fourni
                if 'startupinfo' not in kwargs or kwargs['startupinfo'] is None:
                    kwargs['startupinfo'] = si
                # Rediriger stdin/stdout/stderr si pas déjà fait (évite héritage console)
                if kwargs.get('stdout') is None and not kwargs.get('capture_output'):
                    kwargs['stdout'] = subprocess.DEVNULL
                if kwargs.get('stderr') is None and not kwargs.get('capture_output'):
                    kwargs['stderr'] = subprocess.DEVNULL
                if kwargs.get('stdin') is None:
                    kwargs['stdin']  = subprocess.DEVNULL
                super().__init__(*args, **kwargs)

        subprocess.Popen = _SilentPopen

        # Patch aussi os.system → devnull (évite flash console cmd)
        _orig_system = os.system
        def _silent_system(cmd):
            return subprocess.run(
                cmd, shell=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.DEVNULL,
                creationflags=_CREATE_NO_WINDOW,
            ).returncode
        os.system = _silent_system

    except Exception:
        pass


_patch_subprocess_no_window()

#  3. CONFIGURATION MULTIPROCESSING


def _configure_multiprocessing():
    """
    Configure multiprocessing pour le mode frozen (PyInstaller).
    """
    try:
        import multiprocessing
        multiprocessing.freeze_support()

        if sys.platform == "win32":
            try:
                if multiprocessing.get_start_method(allow_none=True) is None:
                    multiprocessing.set_start_method('spawn', force=False)
            except RuntimeError:
                pass  # Contexte déjà défini — ignorer
    except Exception:
        pass


_configure_multiprocessing()

#  4. CONFIGURATION SYS.PATH

def _setup_syspath():
    """Ajoute le dossier racine de l'application en tête de sys.path."""
    if getattr(sys, "frozen", False):
        app_dir = Path(sys.executable).parent
        mei_dir = Path(getattr(sys, "_MEIPASS", str(app_dir)))
        for p in (str(mei_dir), str(app_dir)):
            if p not in sys.path:
                sys.path.insert(0, p)
        os.environ.setdefault("AGROCAM_APP_DIR", str(app_dir))
        os.environ.setdefault("AGROCAM_MEI_DIR", str(mei_dir))
    else:
        try:
            script_dir = str(Path(__file__).resolve().parent)
        except NameError:
            script_dir = os.getcwd()
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)


_setup_syspath()

#  5. NETTOYAGE DOSSIERS TEMPORAIRES (PyInstaller onefile)

def _cleanup_old_mei_dirs():
    """
    Supprime silencieusement les anciens dossiers
    Exécuté au démarrage — évite le warning 'Failed to remove temporary directory'.
    """
    if not getattr(sys, 'frozen', False):
        return
    if sys.platform != 'win32':
        return

    import tempfile
    import shutil
    import threading

    current_mei = getattr(sys, '_MEIPASS', None)
    if not current_mei:
        return

    def _cleanup():
        try:
            tmp_dir = Path(tempfile.gettempdir())
            for item in tmp_dir.iterdir():
                try:
                    # Cibler uniquement les dossiers _MEI anciens (pas le courant)
                    if (item.is_dir()
                            and item.name.startswith('_MEI')
                            and str(item) != current_mei):
                        shutil.rmtree(str(item), ignore_errors=True)
                except Exception:
                    pass
        except Exception:
            pass

    # Lancer en thread daemon pour ne pas bloquer le démarrage
    t = threading.Thread(target=_cleanup, daemon=True, name='_mei_cleanup')
    t.start()


def _suppress_pyinstaller_mei_warning():
    """
    Intercepte et supprime le warning PyInstaller
    """
    try:
        import warnings

        _orig_showwarning = warnings.showwarning

        def _filtered_showwarning(message, category, filename, lineno,
                                   file=None, line=None):
            msg_str = str(message)
            # Supprimer uniquement le warning PyInstaller
            if ('Failed to remove temporary directory' in msg_str
                    or '_MEI' in msg_str
                    or 'Failed to remove' in msg_str):
                return
            _orig_showwarning(message, category, filename, lineno, file, line)

        warnings.showwarning = _filtered_showwarning

        # Filtrer aussi via le système de warnings
        warnings.filterwarnings(
            'ignore',
            message=r'.*Failed to remove temporary directory.*',
        )
        warnings.filterwarnings(
            'ignore',
            message=r'.*_MEI.*',
        )

    except Exception:
        pass


def _patch_stderr_mei_filter():
    """
    Filtre stderr au niveau système pour bloquer les messages
    """
    if sys.platform != 'win32':
        return
    try:
        import io

        class _FilteredStderr(io.TextIOWrapper):
            _BLOCKED = ('Failed to remove temporary directory', '_MEI')

            def write(self, s):
                if any(b in s for b in self._BLOCKED):
                    return len(s)
                return super().write(s)

        # Ne wrapper que si stderr existe et est writable
        if sys.stderr and hasattr(sys.stderr, 'buffer'):
            sys.stderr = _FilteredStderr(
                sys.stderr.buffer,
                encoding=getattr(sys.stderr, 'encoding', 'utf-8') or 'utf-8',
                errors='replace',
            )
    except Exception:
        pass


# Appliquer dans l'ordre : nettoyage préventif → suppression warning
_suppress_pyinstaller_mei_warning()
_patch_stderr_mei_filter()
_cleanup_old_mei_dirs()