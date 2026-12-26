"""Tk desktop host. The UI publishes immutable image/result pairs only."""

import json
import threading
import time
import tkinter as tk
from tkinter import filedialog, ttk
from pathlib import Path
from PIL import Image, ImageTk, ImageDraw
from engine import Engine, MODULES, QUESTION
from sources import Latest, cameras, source, publish, record, panel, values

BG = "#0c1421"
CARD = "#162334"
INK = "#edf4fa"
DIM = "#a6bbd1"
ACCENT = "#52e2bb"
WARN = "#ffbb72"


def display(seed):
    root = tk.Tk()
    root.title("AMI  /  Optical target")
    root.configure(bg="white")
    label = tk.Label(root, bg="white")
    label.pack(fill="both", expand=True)

    def advance(event=None):
        nonlocal seed
        image = Image.fromarray(panel(*values(seed)))
        label.photo = ImageTk.PhotoImage(image)
        label.configure(image=label.photo)
        print(json.dumps(dict(seed=seed, readings=values(seed))), flush=True)
        seed += 1

    root.bind("<space>", advance)
    root.bind("<Escape>", lambda event: root.destroy())
    advance()
    root.mainloop()


class Session:
    def __init__(self, revision, name, camera, size, fps, hz, question, module):
        self.revision = revision
        self.name = name
        self.camera = camera
        self.size = size
        self.fps = fps
        self.hz = hz
        self.question = question
        self.module = module
        self.stop = threading.Event()
        self.end = threading.Event()
        self.released = threading.Event()
        self.frames = Latest()
        self.results = Latest()
        self.error = None
        self.done = False
        self.start = time.monotonic()
        self.count = self.processed = 0

    def launch(self):
        for func in (self.infer, self.capture):
            threading.Thread(target=func, daemon=True).start()

    def capture(self):
        try:
            frames = source(self.name, self.revision, self.size, self.fps, self.camera)
            last = None
            deadline = time.monotonic()
            for item in frames:
                if self.stop.is_set():
                    break
                stamp = item.meta["timestamp_ns"]
                if self.camera is None and self.count:
                    interval = (
                        (stamp - last) / 1e9
                        if stamp is not None and last is not None
                        else 1 / self.fps
                    )
                    deadline += max(0, interval)
                    if self.stop.wait(max(0, deadline - time.monotonic())):
                        break
                last = stamp
                self.count += 1
                self.frames.put((item, time.monotonic()))
        except Exception as exc:
            self.error = str(exc)
        finally:
            if "frames" in locals():
                frames.close()
            self.released.set()
            self.end.set()

    def infer(self):
        try:
            with Engine() as engine:
                while not self.stop.is_set():
                    pair = self.frames.take()
                    if pair is None:
                        if self.end.is_set():
                            break
                        self.stop.wait(0.005)
                        continue
                    item, stamp = pair
                    result = engine.run(item, self.question, self.module, True)
                    self.processed += 1
                    self.results.put((item, stamp, result))
                    self.stop.wait(max(0, 1 / self.hz - result["elapsed_ns"] / 1e9))
        except Exception as exc:
            self.error = str(exc)
            self.stop.set()
        finally:
            self.done = True


class App:
    def __init__(self, root):
        self.root = root
        root.title("Almagest   /   Perception lab")
        root.geometry("1180x790")
        root.minsize(980, 690)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.session = None
        self.revision = 0
        self.last = None
        self.stale = 0
        self.retiring = []
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground="#eef4fb", padding=5)

        def block(parent, color=BG, **kw):
            return tk.Frame(parent, bg=color, **kw)

        def label(parent, text, size=10, color=INK, **kw):
            return tk.Label(
                parent,
                text=text,
                font=("Segoe UI", size),
                fg=color,
                bg=parent["bg"],
                anchor="w",
                **kw,
            )

        def button(parent, title, cmd, accent=False):
            return tk.Button(
                parent,
                text=title,
                command=cmd,
                bg=ACCENT if accent else "#2a4059",
                fg=BG if accent else INK,
                font=("Segoe UI", 10, "bold"),
                relief="flat",
                borderwidth=0,
                padx=14,
                pady=7,
                cursor="hand2",
            )

        top = block(root)
        top.pack(fill="x", padx=24, pady=(16, 12))
        label(top, "ALMAGEST", 16, ACCENT).pack(side="left")
        label(top, "    /    Perception lab     M4", 12, DIM).pack(side="left")
        self.indicator = label(top, "Camera off", 11, ACCENT)
        self.indicator.pack(side="right")
        tools = block(root)
        tools.pack(fill="x", padx=24)
        self.options = {"Generated panel": ("synthetic", None)}
        self.pick = ttk.Combobox(tools, state="readonly", width=26)
        self.pick.pack(side="left")
        self.refresh()
        button(tools, "Refresh", self.refresh).pack(side="left", padx=5)
        button(tools, "Open file", self.choose).pack(side="left")
        self.size = ttk.Combobox(
            tools, values=["640x480", "1280x720", "1920x1080"], width=11
        )
        self.size.set("1280x720")
        self.size.pack(side="left", padx=8)
        self.rate = []
        for title, default in [("FPS", "30"), ("Infer Hz", "8")]:
            label(tools, title, 10, DIM).pack(side="left")
            field = tk.Spinbox(tools, from_=1, to=120, width=4, font=("Segoe UI", 11))
            field.delete(0, "end")
            field.insert(0, default)
            field.pack(side="left", padx=6)
            self.rate.append(field)
        button(tools, "Stop", self.stop).pack(side="right")
        button(tools, "Start / Apply", self.start, True).pack(side="right", padx=6)
        ask = block(root)
        ask.pack(fill="x", padx=24, pady=12)
        self.module = ttk.Combobox(ask, values=MODULES, state="readonly", width=12)
        self.module.current(0)
        self.module.pack(side="left")
        self.question = tk.Entry(
            ask, font=("Segoe UI", 12), relief="flat", bg="#edf3fb"
        )
        self.question.insert(0, QUESTION)
        self.question.pack(side="left", fill="x", expand=True, ipady=5, padx=8)
        button(ask, "Save frame...", self.save).pack(side="right")
        label(
            root,
            "    Grammar     read A    /    B above 25 C    /    difference    /    Which instrument has the higher reading?    /    What instruments are visible?",
            10,
            DIM,
        ).pack(anchor="w", padx=16)
        self.footer = label(
            root,
            "CPU    |    Tesseract English    |    No automatic recording",
            10,
            DIM,
        )
        self.footer.pack(side="bottom", fill="x", padx=24, pady=12)
        body = block(root)
        body.pack(fill="both", expand=True, padx=24, pady=(12, 0))
        side = block(body, CARD, width=340)
        side.pack(side="right", fill="y", padx=(14, 0))
        side.pack_propagate(False)
        label(side, "DECISION", 10, ACCENT).pack(fill="x", padx=18, pady=(16, 4))
        self.answer = label(
            side, "Waiting for input", 15, INK, wraplength=300, justify="left"
        )
        self.answer.pack(fill="x", padx=18)
        button(side, "Inspect frame and route", self.inspect).pack(
            side="bottom", fill="x", padx=16, pady=16
        )
        self.detail = tk.Text(
            side,
            font=("Segoe UI", 11),
            bg=CARD,
            fg=INK,
            wrap="word",
            relief="flat",
            padx=16,
            pady=12,
        )
        self.detail.pack(fill="both", expand=True)
        self.canvas = tk.Label(
            body,
            bg="#070e18",
            fg=DIM,
            font=("Segoe UI", 13),
            text="Select a source and press Start",
        )
        self.canvas.pack(fill="both", expand=True)
        self.serial = 0
        self.mode = "Ask"
        for title, cmd in [
            ("Ask", self.ask),
            ("Inspect", self.select),
            ("Explore", self.explore),
        ]:
            button(top, title, cmd).pack(side="right", padx=4)
        self.tick()

    def refresh(self):
        old = self.pick.get()
        self.options = {k: v for k, v in self.options.items() if v[1] is None}
        try:
            for i, title in cameras():
                self.options[f"Camera {i}  /  {title}"] = ("", i)
        except Exception as exc:
            self.indicator.config(text=f"Enumeration unavailable: {exc}")
        self.pick["values"] = list(self.options)
        self.pick.set(old if old in self.options else "Generated panel")

    def choose(self):
        path = filedialog.askopenfilename(title="Image, video or replay.jsonl")
        if path:
            title = "File  /  " + Path(path).name
            self.options[title] = (path, None)
            self.pick["values"] = list(self.options)
            self.pick.set(title)

    def stop(self):
        self.serial += 1
        self.revision += 1
        if self.session:
            self.session.stop.set()
            self.retiring.append(self.session)
        self.session = None
        self.last = None
        self.canvas.config(image="", text="Stopped")
        self.canvas.photo = None
        self.detail.delete("1.0", "end")
        self.answer.config(text="Stopped", fg=DIM)
        self.footer.config(text="CPU    |    Local only    |    No automatic recording")

    def start(self):
        self.stop()
        try:
            name, camera = self.options[self.pick.get()]
            size = tuple(map(int, self.size.get().split("x")))
            fps, hz = [int(x.get()) for x in self.rate]
            if (
                len(size) != 2
                or not all(1 <= x <= 8192 for x in size)
                or not (1 <= fps <= 120 and 1 <= hz <= 120)
            ):
                raise ValueError("Check size and rate limits")
            if camera is not None and any(
                x.camera is not None and not x.released.is_set() for x in self.retiring
            ):
                raise ValueError("Camera closing. Press Start again after release.")
            self.session = Session(
                self.revision,
                name,
                camera,
                size,
                fps,
                hz,
                self.question.get(),
                self.module.get(),
            )
            self.stale = 0
            self.canvas.config(text="Opening source...")
            self.answer.config(text="Starting", fg=DIM)
            if camera is not None:
                self.indicator.config(text="CAMERA ACTIVE", fg=WARN)
                self.root.update_idletasks()
            self.session.launch()
        except Exception as exc:
            self.answer.config(text=str(exc), fg=WARN)

    def show(self, item, result):
        self.last = (item, result)
        img = Image.fromarray(item.rgb)
        draw = ImageDraw.Draw(img)
        for i, region in enumerate(result.get("regions", [])[:8]):
            poly = [tuple(p) for p in region["polygon"]]
            color = (
                ACCENT
                if region == result["selected"] and not result["refusal"]
                else WARN
                if i < 3
                else DIM
            )
            draw.line(poly + [poly[0]], fill=color, width=4)
            draw.text(
                poly[0],
                f"R{i + 1} {region['score']:.2f}",
                fill=color,
                stroke_width=2,
                stroke_fill=BG,
            )
        for tok in [] if "regions" in result else result["tokens"]:
            x, y, w, h = tok["region"]
            draw.rectangle(
                (x, y, x + w - 1, y + h - 1),
                outline=ACCENT if tok["confidence"] >= 50 else WARN,
                width=3,
            )
        img.thumbnail(
            (
                max(1, self.canvas.winfo_width() - 4),
                max(1, self.canvas.winfo_height() - 4),
            )
        )
        self.canvas.photo = ImageTk.PhotoImage(img)
        self.canvas.config(image=self.canvas.photo, text="")
        refusal = result.get("refusal")
        answer = result.get("answer")
        if isinstance(answer, bool):
            answer = "Yes" if answer else "No"
        self.answer.config(text=refusal or str(answer), fg=WARN if refusal else ACCENT)
        lines = [
            result["instruction"],
            "Verify digits against the image.",
            "OCR   /   uncalibrated scores",
        ]
        for tok in result["tokens"]:
            lines.append(f"{tok['text'] or '(empty)'}    {tok['confidence']:.0f}")
        if "regions" in result:
            lines.insert(
                0, f"{len(result['regions'])} proposals / {result['calls']} OCR calls"
            )
        for reading in result["readings"]:
            m = reading["measure"]
            lines.append(
                f"{reading['instrument']}   {m['value']} +/- {m['error']:.4g} {m['unit']}"
            )
        lines += [
            "",
            " > ".join(result["plan"]),
            result["source"].rsplit("/", 1)[0],
            "CPU   /   " + ("Retry" if result["retried"] else "First pass"),
        ]
        lines += [
            "  ".join(f"{key} {result[key + '_ns'] / 1e6:.2f}" for key in keys) + " ms"
            for keys in [("preprocess", "copy"), ("ocr", "planning"), ("reasoning",)]
        ]
        self.detail.delete("1.0", "end")
        self.detail.insert("end", "\n".join(lines))

    def tick(self):
        self.retiring = [
            x for x in self.retiring if not (x.done and x.released.is_set())
        ]
        s = self.session
        active = any(
            x and x.camera is not None and not x.released.is_set()
            for x in [s, *self.retiring]
        )
        self.indicator.config(
            text="CAMERA ACTIVE" if active else "Camera off",
            fg=WARN if active else ACCENT,
        )
        if s and s.error:
            self.stop()
            self.answer.config(text=s.error, fg=WARN)
        elif s:
            value = s.results.take()
            if value:
                item, stamp, r = value
                latency = (time.monotonic() - stamp) * 1000
                if publish(item, r, s.revision, self.revision, latency, 1500):
                    self.shown = stamp
                    self.show(item, r)
                else:
                    self.stale += 1
                elapsed = max(0.001, time.monotonic() - s.start)
                self.footer.config(
                    text=f"CPU    |    Capture {s.count / elapsed:.1f} fps    |    Inference {s.processed / elapsed:.1f} fps    |    Frame to UI {latency + (item.meta.get('acquisition_ns') or 0) / 1e6:.1f} ms    |    Dropped {s.frames.dropped}    |    Skipped previews {s.results.dropped}    |    Stale {self.stale}"
                )
            if (
                self.last
                and s.camera is not None
                and time.monotonic() - self.shown > 1.5
            ):
                self.last = None
                self.canvas.config(image="", text="Stale frame")
                self.answer.config(text="Stale observation", fg=WARN)
                self.detail.delete("1.0", "end")
                self.stale += 1
        self.root.after(25, self.tick)

    def save(self):
        if self.last:
            item = self.last[0]
            folder = filedialog.askdirectory(
                title="Save this frame and metadata locally"
            )
            if folder:
                try:
                    record(item, folder)
                    self.footer.config(text="Saved selected frame to " + folder)
                except Exception as exc:
                    self.footer.config(text=str(exc))

    def explore(self):
        self.mode = "Explore"
        self.question.delete(0, "end")
        self.question.insert(0, "What instruments are visible?")
        self.module.set("ground")
        if self.session and not self.session.done:
            self.session.question = self.question.get()
            self.session.module = "ground"
        elif self.last:
            self.analyse(self.last[0], None)
        else:
            self.answer.config(text="Press Start to explore")

    def ask(self):
        self.mode = "Ask"
        self.module.set("ground")
        if self.session and not self.session.done:
            self.session.question = self.question.get()
            self.session.module = "ground"
        elif self.last:
            self.analyse(self.last[0], None)
        else:
            self.answer.config(text="Press Start to ask")

    def analyse(self, item, points, callback=None):
        from regions import ground

        self.serial += 1
        ticket = self.serial
        q = self.question.get()
        response = []

        def work():
            try:
                with Engine() as engine:
                    response.append(ground(engine, item, q, manual=points))
            except Exception as exc:
                response.append(exc)

        def poll():
            if ticket != self.serial:
                return
            if not response:
                self.root.after(25, poll)
                return
            r = response[0]
            if isinstance(r, Exception):
                self.answer.config(text=str(r))
                return
            if callback:
                callback(r)
            elif self.last and self.last[0] is item:
                self.show(item, r)

        threading.Thread(target=work, daemon=True).start()
        poll()

    def select(self):
        if not self.last:
            return
        from regions import rectify, preprocess

        item, initial = self.last
        win = tk.Toplevel(self.root)
        win.title("Inspect   /   frozen frame   /   drag or click four corners")
        im = Image.fromarray(item.rgb)
        im.thumbnail((780, 520))
        sx = item.rgb.shape[1] / im.width
        sy = item.rgb.shape[0] / im.height
        cv = tk.Canvas(win, width=im.width, height=im.height, highlightthickness=0)
        cv.photo = ImageTk.PhotoImage(im)
        cv.create_image(0, 0, anchor="nw", image=cv.photo)
        cv.grid(row=0, column=0)
        preview = tk.Label(win, text="Select a region")
        preview.grid(row=0, column=1)
        bar = ttk.Frame(win)
        bar.grid(row=1, column=0, columnspan=2)
        output = tk.Text(win, height=10, width=100)
        output.grid(row=2, column=0, columnspan=2, sticky="ew")
        points = []
        four = tk.BooleanVar(value=False)

        def display(r):
            if not win.winfo_exists():
                return
            output.delete("1.0", "end")
            output.insert(
                "end",
                f"Manual {r.get('manual')}   Answer {r.get('answer')}   {r.get('refusal')}\n"
                + json.dumps(r, indent=2),
            )
            candidate = r.get("selected") or next(iter(r.get("regions", [])), None)
            if candidate:
                candidate = candidate.copy()
                child = rectify(item, candidate)
                gray = preprocess(child.rgb, r.get("processed_binary", True))
                view = Image.new("RGB", (440, 440))
                view.paste(Image.fromarray(child.rgb).resize((440, 220)))
                view.paste(Image.fromarray(gray).resize((440, 220)), (0, 220))
                preview.photo = ImageTk.PhotoImage(view)
                preview.config(image=preview.photo)
                preview.bind("<Button-1>", lambda _: zoom(gray))

        def zoom(gray):
            z = tk.Toplevel(win)
            label = tk.Label(z)
            label.photo = ImageTk.PhotoImage(Image.fromarray(gray))
            label.config(image=label.photo)
            label.pack()

        def clear():
            self.serial += 1
            points.clear()
            cv.delete("roi")
            preview.config(image="", text="Select a region")
            preview.unbind("<Button-1>")
            output.delete("1.0", "end")

        def press(ev):
            if len(points) == 4 or not four.get():
                clear()
            points.append((ev.x, ev.y))
            cv.create_oval(
                ev.x - 3, ev.y - 3, ev.x + 3, ev.y + 3, fill=ACCENT, tags="roi"
            )

        def drag(ev):
            if points and not four.get():
                cv.delete("box")
                cv.create_rectangle(
                    *points[0], ev.x, ev.y, outline=ACCENT, width=2, tags=("roi", "box")
                )

        def release(ev):
            if not points:
                return
            if not four.get():
                x, y = points[0]
                points.extend([(ev.x, y), (ev.x, ev.y), (x, ev.y)])
            if len(points) == 4:
                cv.create_polygon(points, outline=ACCENT, fill="", width=2, tags="roi")
                self.analyse(
                    item,
                    [
                        (
                            min(im.width - 1, max(x, 0)) * sx,
                            min(im.height - 1, max(y, 0)) * sy,
                        )
                        for x, y in points
                    ],
                    display,
                )

        cv.bind("<Button-1>", press)
        cv.bind("<B1-Motion>", drag)
        cv.bind("<ButtonRelease-1>", release)
        ttk.Checkbutton(bar, text="Four corners", variable=four, command=clear).pack(
            side="left"
        )
        ttk.Button(bar, text="Clear / redraw", command=clear).pack(side="left")
        ttk.Label(
            bar, text="   Rectified above   /   OCR input below   /   click to zoom"
        ).pack(side="left")
        display(initial)

    def inspect(self):
        if self.last:
            win = tk.Toplevel(self.root)
            win.title("Immutable snapshot   /   " + self.last[0].meta["id"])
            text = tk.Text(win, width=84, height=36)
            text.pack(fill="both", expand=True)
            text.insert("end", json.dumps(self.last[1], indent=2))
            text.config(state="disabled")

    def close(self):
        self.stop()
        self.root.withdraw()
        self.wait_release(time.monotonic() + 3)

    def wait_release(self, limit):
        if time.monotonic() < limit and any(
            not x.released.is_set() or not x.done for x in self.retiring
        ):
            self.root.after(25, lambda: self.wait_release(limit))
        else:
            self.root.destroy()


def launch():
    root = tk.Tk()
    App(root)
    root.mainloop()
