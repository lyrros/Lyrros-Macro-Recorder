from tkinter import StringVar, Entry as TkEntry, LEFT
from tkinter.ttk import Frame, Label, Button
from windows.popup import Popup

WIDTH = 530


class Delay(Popup):
    def __init__(self, parent, main_app):
        super().__init__("Loop Delay", WIDTH, 250, parent)
        self.main_app = main_app
        cur = main_app.settings.settings_dict["Playback"]["Repeat"]["Delay"]
        Label(self, text="Delay Between Loops", font=("Helvetica Neue", 15, "bold")).pack(pady=(14, 2))
        Label(self, text="Choose a preset or type custom seconds", font=("Helvetica Neue", 11), foreground="#9e9e9e").pack(pady=(0, 10))
        self.var = StringVar(value=f"{float(cur):g}")
        presets = Frame(self)
        presets.pack(padx=18, pady=(0, 4))
        for label, val in [("0s (None)", "0"), ("0.5s (Half sec)", "0.5"), ("1s (1 sec)", "1"), ("5s (5 secs)", "5")]:
            Button(presets, text=label, command=lambda v=val: self.var.set(v)).pack(side="left", padx=4)

        # fixed-size box: changing the message must never resize the window
        desc_box = Frame(self, width=WIDTH - 36, height=24)
        desc_box.pack(pady=(2, 4))
        desc_box.pack_propagate(False)
        self.desc_lbl = Label(desc_box, text="", font=("Helvetica Neue", 11, "bold"), foreground="#40C4FF")
        self.desc_lbl.pack(expand=True)

        row = Frame(self)
        row.pack(pady=(2, 4))
        Label(row, text="Custom Pause (Seconds)", font=("Helvetica Neue", 11), foreground="#9e9e9e").pack(side=LEFT, padx=(0, 10))
        self.ent = TkEntry(row, textvariable=self.var, width=8, justify="center", font=("Helvetica Neue", 14),
                           bg="#2a2a2a", fg="#ffffff", insertbackground="#ffffff", relief="flat", bd=0,
                           highlightthickness=1, highlightbackground="#454545", highlightcolor="#40C4FF")
        self.ent.pack(side=LEFT, ipady=4)
        conv_box = Frame(row, width=250, height=26)
        conv_box.pack(side=LEFT)
        conv_box.pack_propagate(False)
        self.conv_lbl = Label(conv_box, text="", font=("Helvetica Neue", 11, "bold"), foreground="#40C4FF")
        self.conv_lbl.pack(expand=True)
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

    def _update_desc(self):
        try:
            v = float(self.var.get().strip())
            if v >= 60:
                rem = v
                days = int(rem // 86400); rem %= 86400
                hours = int(rem // 3600); rem %= 3600
                mins = int(rem // 60)
                secs = round(rem % 60, 2)
                parts = []
                if days > 0: parts.append(f"{days} day" if days == 1 else f"{days} days")
                if hours > 0: parts.append(f"{hours} hour" if hours == 1 else f"{hours} hours")
                if mins > 0: parts.append(f"{mins} minute" if mins == 1 else f"{mins} minutes")
                if secs > 0: parts.append(f"{secs:g} second" if secs == 1 else f"{secs:g} seconds")
                formatted = parts[0] if len(parts) == 1 else (", ".join(parts[:-1]) + " and " + parts[-1])
                self.conv_lbl.config(text=f"= {formatted}")
            else:
                self.conv_lbl.config(text="")
            if v == 0:
                self.desc_lbl.config(text="Selected: 0s  \u2022  No pause between loops", foreground="#4CAF50")
            elif v > 0:
                unit = "second" if v == 1 else "seconds"
                self.desc_lbl.config(text=f"Selected: {v:g} {unit} pause before next loop", foreground="#40C4FF")
            else:
                self.desc_lbl.config(text="Enter 0 or a positive number of seconds", foreground="#FF5252")
        except ValueError:
            self.conv_lbl.config(text="")
            self.desc_lbl.config(text="Enter a valid number of seconds", foreground="#FF5252")

    def _confirm_reset(self):
        dlg = Popup("Confirm Reset", 340, 155, self)
        Label(dlg, text="Reset Loop Delay?", font=("Helvetica Neue", 14, "bold")).pack(pady=(18, 4))
        Label(dlg, text="Restore pause between loops to default (0s)?", font=("Helvetica Neue", 11), foreground="#9e9e9e").pack(pady=(0, 16))
        row = Frame(dlg)
        row.pack()
        Button(row, text="Reset", width=10, command=lambda: (self.var.set("0"), dlg.destroy())).pack(side="left", padx=6)
        Button(row, text="Cancel", width=10, command=dlg.destroy).pack(side="left", padx=6)

    def _save(self):
        try:
            val = float(self.var.get().strip())
        except ValueError:
            self._update_desc()
            return
        if val >= 0:
            self.main_app.settings.change_settings("Playback", "Repeat", "Delay", val)
            self.destroy()
        else:
            self._update_desc()
