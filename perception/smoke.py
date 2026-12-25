"""Withdrawn window smoke test. Never selects or opens a device."""

from desktop import App, tk
import time
from unittest.mock import patch

top = tk.Toplevel


def hidden(parent):
    win = top(parent)
    win.withdraw()
    return win


root = tk.Tk()
root.withdraw()
with patch("desktop.cameras", return_value=[]):
    app = App(root)
    app.start()
    deadline = time.monotonic() + 10
    while not app.last and time.monotonic() < deadline:
        root.update()
        time.sleep(0.02)
    assert app.last and app.last[1]["answer"] is True, app.answer.cget("text")
    with patch("desktop.tk.Toplevel", side_effect=lambda parent: hidden(parent)):
        app.inspect()
    app.stop()
    assert app.last is None
    app.close()
    root.mainloop()
print("Desktop synthetic start, inspect, stop and close OK")
