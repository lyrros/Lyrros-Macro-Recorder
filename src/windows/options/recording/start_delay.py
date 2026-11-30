from tkinter import StringVar, Entry as TkEntry, LEFT
from tkinter.ttk import Frame, Label, Button
from windows.popup import Popup

MIN_DELAY, MAX_DELAY = 0, 20
WIDTH = 530


class StartDelay(Popup):
    """Recording start delay, laid out like the Playback Speed / Loop Delay dialogs."""

    def __init__(self, parent, main_app):
        super().__init__("Recording Start Delay", WIDTH, 250, parent)
        self.main_app = main_app
        cur = int(self.main_app.settings.settings_dict.setdefault("Recordings", {}).get("Start_Delay", 0) or 0)
        cur = max(MIN_DELAY, min(MAX_DELAY, cur))

        Label(self, text="Recording Start Delay", font=("Helvetica Neue", 15, "bold")).pack(pady=(14, 2))
        Label(self, text="Choose a preset or type a custom delay", font=("Helvetica Neue", 11), foreground="#9e9e9e").pack(pady=(0, 10))

        self.var = StringVar(value=str(cur))
        presets = Frame(self)
        presets.pack(padx=18, pady=(0, 4))
        for label, val in [("Off (0s)", "0"), ("2s", "2"), ("3s", "3"), ("5s", "5"), ("10s", "10")]:
            Button(presets, text=label, command=lambda v=val: self.var.set(v)).pack(side="left", padx=4)

        # fixed-size box: changing the message must never resize the window
        desc_box = Frame(self, width=WIDTH - 36, height=24)
        desc_box.pack(pady=(2, 4))
        desc_box.pack_propagate(False)
        self.desc_lbl = Label(desc_box, text="", font=("Helvetica Neue", 11, "bold"), foreground="#40C4FF")
        self.desc_lbl.pack(expand=True)

        row = Frame(self)
        row.pack(pady=(2, 4))
        Label(row, text="Custom Delay (0 - 20 seconds)", font=("Helvetica Neue", 11), foreground="#9e9e9e").pack(side=LEFT, padx=(0, 10))
        self.ent = TkEntry(row, textvariable=self.var, width=8, justify="center", font=("Helvetica Neue", 14),
                           bg="#2a2a2a", fg="#ffffff", insertbackground="#ffffff", relief="flat", bd=0,
                           highlightthickness=1, highlightbackground="#454545", highlightcolor="#40C4FF")
        self.ent.pack(side=LEFT, ipady=4)
        self.ent.bind("<Return>", lambda e: self._save())
        self.ent.bind("<Button-1>", lambda e: (self.ent.focus_force(), self.ent.after(10, lambda: (self.ent.select_range(0, "end"), self.ent.icursor("end")))))
        self.ent.bind("<FocusIn>", lambda e: self.ent.after(10, lambda: (self.ent.select_range(0, "end"), self.ent.icursor("end"))))
        self.ent.bind("<FocusOut>", lambda e: self.ent.select_clear())
        self.bind("<Button-1>", lambda e: self.focus_set() if e.widget != self.ent else None)
        self.var.trace_add("write", lambda *_: self._update_desc())
        self._update_desc()

        self.btns = Frame(self)
        self.btns.pack(pady=(8, 10))
        Button(self.btns, text="Reset to Default", width=14, command=self._confirm_reset).pack(side="left", padx=6)
        Button(self.btns, text="Confirm", width=10, command=self._save).pack(side="left", padx=6)
        Button(self.btns, text="Cancel", width=10, command=self.destroy).pack(side="left", padx=6)

        self.bind("<Return>", lambda e: self._save())
        self.bind("<Escape>", lambda e: self.destroy())
        self.minsize(WIDTH, 1)
        self.update_idletasks()
        self.geometry("")

    def _value(self):
        try:
            val = int(float(self.var.get().strip()))
        except ValueError:
            return None
        return val if MIN_DELAY <= val <= MAX_DELAY else None

    def _update_desc(self):
        val = self._value()
        if val is None:
            self.desc_lbl.config(text="Enter a whole number of seconds from 0 to 20", foreground="#FF5252")
        elif val == 0:
            self.desc_lbl.config(text="Selected: no delay  \u2022  capture starts immediately", foreground="#4CAF50")
        else:
            unit = "second" if val == 1 else "seconds"
            self.desc_lbl.config(text=f"Selected: {val} {unit}  \u2022  capture starts after the countdown",
                                 foreground="#40C4FF")

    def _confirm_reset(self):
        dlg = Popup("Confirm Reset", 340, 155, self)
        Label(dlg, text="Reset Recording Start Delay?", font=("Helvetica Neue", 14, "bold")).pack(pady=(18, 4))
        Label(dlg, text="Restore the delay back to default (no delay)?",
              font=("Helvetica Neue", 11), foreground="#9e9e9e").pack(pady=(0, 16))
        row = Frame(dlg)
        row.pack()
        Button(row, text="Reset", width=10, command=lambda: (self.var.set("0"), dlg.destroy())).pack(side="left", padx=6)
        Button(row, text="Cancel", width=10, command=dlg.destroy).pack(side="left", padx=6)

    def _save(self):
        val = self._value()
        if val is None:
            self._update_desc()
            return
        self.main_app.settings.settings_dict.setdefault("Recordings", {})["Start_Delay"] = val
        self.main_app.settings.update_settings()
        try:
            text = "Recording start delay turned off" if val == 0 else f"Recording start delay set to {val}s"
            self.main_app.status_text.configure(text=text)
        except Exception:
            pass
        self.destroy()
