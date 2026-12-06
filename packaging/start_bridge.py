"""Frozen Windows bridge entry point; packaged with the MannFL installer."""
import importlib
import os
from pathlib import Path
import sys
import traceback


def _logs():
    root = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'MannFLAI' / 'logs'
    try:
        root.mkdir(parents=True, exist_ok=True)
        return (root / 'companion.log').open('a', encoding='utf-8', buffering=1)
    except OSError:
        return open(os.devnull, 'w')


def main():
    # A windowless PyInstaller application has no console streams. A log keeps
    # startup errors and diagnostics accessible without opening a terminal.
    log = _logs()
    sys.stdout = sys.stderr = log
    try:
        if '--self-test' in sys.argv:
            for module in ('numpy', 'mido', 'mido.backends.pygame', 'pygame.midi', 'soundcard', 'PIL.ImageGrab'):
                importlib.import_module(module)
            from mannfl_ai.server import WEB
            if not WEB.is_file():
                raise RuntimeError('The bundled dashboard is missing')
            print('Companion self-test passed')
            return 0
        from mannfl_ai.server import run_server
        try:
            # A listening TCP socket makes the bridge single-instance: a
            # second launch cannot bind this port and exits without a popup.
            run_server(managed_by_plugin='--managed-by-plugin' in sys.argv)
        except OSError as exc:
            print('Companion could not bind or start:', exc)
            return 1
        return 0
    except Exception:
        traceback.print_exc()
        return 1
    finally:
        log.flush()


if __name__ == '__main__':
    raise SystemExit(main())
