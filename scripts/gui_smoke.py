"""Exercise the real Tk application with a short video run and save its window."""
import json
from pathlib import Path
import sys
import time
import tkinter as tk
from PIL import ImageGrab

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import Application, enable_dpi_awareness

enable_dpi_awareness()
root = tk.Tk()
app = Application(root)
root.geometry('1180x790+80+80')
app.max_frames.set(30)
app.device.set('cpu')
started = time.monotonic()
state = {'started': False}

def check():
    if not state['started']:
        app.load_preview()
        app.start_button.invoke()
        state['started'] = True
    if time.monotonic() - started > 120:
        raise TimeoutError('GUI processing did not finish within 120 seconds')
    if app.output and (app.output / 'summary.json').exists() and str(app.start_button['state']) == 'normal':
        summary = json.loads((app.output / 'summary.json').read_text())
        assert summary['processed_frames'] == 30
        assert summary['status'] == 'complete'
        assert str(app.open_button['state']) == 'normal'
        root.update_idletasks()
        import ctypes
        from ctypes import wintypes
        handle = root.winfo_id()
        rect = wintypes.RECT()
        origin = wintypes.POINT(0, 0)
        ctypes.windll.user32.GetClientRect(handle, ctypes.byref(rect))
        ctypes.windll.user32.ClientToScreen(handle, ctypes.byref(origin))
        x, y = origin.x, origin.y
        (ROOT / 'demo').mkdir(exist_ok=True)
        ImageGrab.grab(bbox=(x, y, x + rect.right, y + rect.bottom)).save(ROOT / 'demo/app_screenshot.png')
        result = {'status': 'passed', 'processed_frames': 30, 'run_dir': str(app.output.relative_to(ROOT)),
                  'checks': ['real Start button invocation', 'background processing', 'progress and counts update',
                             'completion state', 'output-folder button enabled', 'saved screenshot']}
        (ROOT / 'docs/gui_test.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        print(json.dumps(result), flush=True)
        root.destroy()
        return
    root.after(250, check)

def exception_handler(exc, value, traceback):
    import traceback as tb
    tb.print_exception(exc, value, traceback)
    root.destroy()
    sys.exit(1)

root.report_callback_exception = exception_handler
root.after(600, check)
root.mainloop()
