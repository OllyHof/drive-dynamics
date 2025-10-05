import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import math
import datetime


# ------------------------
# Helper / Model
# ------------------------
class Transmission:
    """Model voor één overbrenging: bevat massa's, J's, I, en schaalfactor."""
    def __init__(self, name="T"):
        self.name = name
        self.masses = []       # lijst van floats (kg)
        self.inertias = []     # lijst van floats (kg·m²)
        self.I = 1.0           # overbrengingsverhouding (float)
        self.mass_exp = 0      # exponent voor *10^-x

    def total_mass(self):
        """Som van massa's inclusief schaalfactor."""
        factor = 10 ** (-self.mass_exp)
        return sum(self.masses) * factor

    def total_inertia(self):
        return sum(self.inertias)

    def summary(self, index, total_count):
        """Toon volgorde (1 = lastzijde, n = motorzijde)."""
        pos = f"{index+1}/{total_count}"
        return f"{self.name}  |  Positie: {pos}  |  I={self.I}  |  M={self.total_mass():.6e} kg  |  J={self.total_inertia():.6e} kg·m²"


def safe_float_str(s, name="waarde"):
    try:
        return float(s)
    except Exception:
        raise ValueError(f"⚠ Ongeldige invoer voor {name}: '{s}' (verwacht een numerieke waarde)")


# ------------------------
# GUI
# ------------------------
class App:
    def __init__(self, root):
        self.root = root
        root.title("Overbrengings Calculator – Volledige GUI v2")
        root.geometry("900x650")
        root.resizable(True, True)

        self.transmissions = []  # lijst van Transmission objecten

        # --- Top: keuze dropdown ---
        topframe = ttk.Frame(root, padding=10)
        topframe.pack(fill="x")

        ttk.Label(topframe, text="Berekening:", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.calc_choice = ttk.Combobox(
            topframe,
            values=["Inertia Match", "J* (totaal van overbrengingen)", "Ideale I₀"],
            state="readonly",
            width=30
        )
        self.calc_choice.current(1)
        self.calc_choice.pack(side="left", padx=8)

        self.not_dimless = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            topframe,
            text="Een van de overbrengingen is niet dimensieloos",
            variable=self.not_dimless
        ).pack(side="left", padx=8)

        # --- Middle Paned Layout ---
        midframe = ttk.PanedWindow(root, orient="horizontal")
        midframe.pack(fill="both", expand=True, padx=10, pady=10)

        # --- LEFT: lijst van overbrengingen ---
        left = ttk.Frame(midframe, padding=5)
        midframe.add(left, weight=1)

        ttk.Label(left, text="Overbrengingen (volgorde = van last → motor)", font=("Segoe UI", 11, "bold")).pack(anchor="w")

        columns = ("summary",)
        self.tree = ttk.Treeview(left, columns=columns, show="headings", selectmode="browse", height=14)
        self.tree.heading("summary", text="Overbrengingsoverzicht")
        self.tree.column("summary", anchor="w")
        self.tree.pack(fill="both", expand=True, pady=(5, 5))

        btnframe = ttk.Frame(left)
        btnframe.pack(fill="x", pady=(0,5))
        ttk.Button(btnframe, text="+ Voeg overbrenging toe", command=self.add_transmission).pack(side="left", padx=3)
        ttk.Button(btnframe, text="▲ Omhoog", command=lambda: self.move_item(-1)).pack(side="left", padx=3)
        ttk.Button(btnframe, text="▼ Omlaag", command=lambda: self.move_item(1)).pack(side="left", padx=3)
        ttk.Button(btnframe, text="Bewerk", command=self.edit_selected).pack(side="left", padx=3)
        ttk.Button(btnframe, text="Verwijder", command=self.remove_selected).pack(side="left", padx=3)

        # --- RIGHT: invoer en resultaat ---
        right = ttk.Frame(midframe, padding=5)
        midframe.add(right, weight=2)

        detail_frame = ttk.LabelFrame(right, text="Parameters & Resultaat", padding=8)
        detail_frame.pack(fill="both", expand=True)

        inpf = ttk.Frame(detail_frame)
        inpf.pack(fill="x", pady=(0,8))
        ttk.Label(inpf, text="J* (kg·m²):", width=16, anchor="e").grid(row=0, column=0, sticky="e", padx=4, pady=2)
        self.entry_Jstar = ttk.Entry(inpf)
        self.entry_Jstar.grid(row=0, column=1, sticky="we", padx=4, pady=2)
        ttk.Label(inpf, text="J_motor (kg·m²):", width=16, anchor="e").grid(row=1, column=0, sticky="e", padx=4, pady=2)
        self.entry_Jmotor = ttk.Entry(inpf)
        self.entry_Jmotor.grid(row=1, column=1, sticky="we", padx=4, pady=2)

        # Action buttons
        action_frame = ttk.Frame(detail_frame)
        action_frame.pack(fill="x", pady=6)
        ttk.Button(action_frame, text="Bereken", command=self.calculate).pack(side="left", padx=6)
        ttk.Button(action_frame, text="Exporteer .txt", command=self.export_result).pack(side="left", padx=6)

        ttk.Label(detail_frame, text="Resultaat:").pack(anchor="w")
        self.text_output = tk.Text(detail_frame, height=7, state="disabled", wrap="word", bg="#f9f9f9")
        self.text_output.pack(fill="both", expand=True, pady=(4, 0))

        ttk.Label(
            root,
            text="Volgorde: eerste in lijst = lastzijde, laatste = motorzijde. Massaschaling: factor ×10^-x wordt toegepast op alle massa’s van die overbrenging.",
            font=("Segoe UI", 8)
        ).pack(fill="x", padx=10, pady=4)

        self.tree.bind("<Double-1>", lambda e: self.edit_selected())

        self.add_transmission()

    # --- Transmission beheer ---
    def refresh_tree(self):
        self.tree.delete(*self.tree.get_children())
        total = len(self.transmissions)
        for idx, tr in enumerate(self.transmissions):
            tr.name = f"TR{idx+1}"
            self.tree.insert("", "end", iid=str(idx), values=(tr.summary(idx, total),))

    def add_transmission(self):
        self.transmissions.append(Transmission())
        self.refresh_tree()
        self.edit_transmission(len(self.transmissions)-1)

    def move_item(self, direction):
        idx = self.get_selected_index()
        if idx is None:
            return
        new_idx = idx + direction
        if new_idx < 0 or new_idx >= len(self.transmissions):
            return
        self.transmissions[idx], self.transmissions[new_idx] = self.transmissions[new_idx], self.transmissions[idx]
        self.refresh_tree()
        self.tree.selection_set(str(new_idx))

    def get_selected_index(self):
        sel = self.tree.selection()
        if not sel:
            return None
        return int(sel[0])

    def edit_selected(self):
        idx = self.get_selected_index()
        if idx is not None:
            self.edit_transmission(idx)

    def remove_selected(self):
        idx = self.get_selected_index()
        if idx is None:
            return
        if messagebox.askyesno("Verwijderen", f"Verwijder {self.transmissions[idx].name}?"):
            del self.transmissions[idx]
            self.refresh_tree()

    # --- Edit Window ---
    def edit_transmission(self, idx):
        tr = self.transmissions[idx]
        win = tk.Toplevel(self.root)
        win.title(f"Bewerk {tr.name}")
        win.geometry("560x450")
        win.transient(self.root)
        win.grab_set()

        frame = ttk.Frame(win, padding=10)
        frame.pack(fill="both", expand=True)

        # I input
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=4)
        ttk.Label(row, text="Overbrengingsverhouding I:", width=24, anchor="w").pack(side="left")
        entry_I = ttk.Entry(row)
        entry_I.pack(side="left", fill="x", expand=True)
        entry_I.insert(0, str(tr.I))

        # Mass scaling exponent
        exp_frame = ttk.Frame(frame)
        exp_frame.pack(fill="x", pady=(0,6))
        ttk.Label(exp_frame, text="Massa schaalfactor (10^-x):", width=24, anchor="w").pack(side="left")
        entry_exp = ttk.Entry(exp_frame, width=6)
        entry_exp.pack(side="left")
        entry_exp.insert(0, str(tr.mass_exp))

        # Masses
        mass_frame = ttk.LabelFrame(frame, text="Massa’s (kg – vóór schaling)", padding=6)
        mass_frame.pack(fill="both", expand=True, pady=6)
        mass_list = tk.Listbox(mass_frame, height=5)
        mass_list.pack(side="left", fill="both", expand=True, padx=(0,6))
        for m in tr.masses:
            mass_list.insert("end", f"{m:.6f}")
        mass_btns = ttk.Frame(mass_frame)
        mass_btns.pack(side="left", fill="y")
        mass_entry = ttk.Entry(mass_btns)
        mass_entry.pack(pady=(0,6))
        ttk.Button(mass_btns, text="Voeg toe", command=lambda: self._add_to_list(mass_list, mass_entry)).pack(fill="x", pady=2)
        ttk.Button(mass_btns, text="Verwijder", command=lambda: self._listbox_remove(mass_list)).pack(fill="x", pady=2)
        ttk.Button(mass_btns, text="Wis", command=lambda: self._listbox_clear(mass_list)).pack(fill="x", pady=2)

        # Inertias
        j_frame = ttk.LabelFrame(frame, text="Massatraagheden J (kg·m²)", padding=6)
        j_frame.pack(fill="both", expand=True, pady=6)
        j_list = tk.Listbox(j_frame, height=5)
        j_list.pack(side="left", fill="both", expand=True, padx=(0,6))
        for j in tr.inertias:
            j_list.insert("end", f"{j:.6f}")
        j_btns = ttk.Frame(j_frame)
        j_btns.pack(side="left", fill="y")
        j_entry = ttk.Entry(j_btns)
        j_entry.pack(pady=(0,6))
        ttk.Button(j_btns, text="Voeg toe", command=lambda: self._add_to_list(j_list, j_entry)).pack(fill="x", pady=2)
        ttk.Button(j_btns, text="Verwijder", command=lambda: self._listbox_remove(j_list)).pack(fill="x", pady=2)
        ttk.Button(j_btns, text="Wis", command=lambda: self._listbox_clear(j_list)).pack(fill="x", pady=2)

        foot = ttk.Frame(frame)
        foot.pack(fill="x", pady=8)
        ttk.Button(foot, text="Opslaan", command=lambda: self._save_transmission(win, idx, entry_I, entry_exp, mass_list, j_list)).pack(side="left", padx=6)
        ttk.Button(foot, text="Annuleren", command=win.destroy).pack(side="left", padx=4)

    def _add_to_list(self, listbox, entry):
        raw = entry.get().strip()
        if not raw:
            return
        try:
            val = safe_float_str(raw)
        except ValueError as e:
            messagebox.showerror("Fout", str(e))
            return
        listbox.insert("end", f"{val:.6f}")
        entry.delete(0, "end")

    def _listbox_remove(self, listbox):
        sel = listbox.curselection()
        if sel:
            listbox.delete(sel[0])

    def _listbox_clear(self, listbox):
        if messagebox.askyesno("Bevestig", "Wis hele lijst?"):
            listbox.delete(0, "end")

    def _save_transmission(self, win, idx, entry_I, entry_exp, mass_list, j_list):
        tr = self.transmissions[idx]
        try:
            tr.I = safe_float_str(entry_I.get().strip(), "I")
            tr.mass_exp = int(entry_exp.get().strip()) if entry_exp.get().strip() else 0
        except Exception as e:
            messagebox.showerror("Fout", str(e))
            return
        tr.masses = [float(mass_list.get(i)) for i in range(mass_list.size())]
        tr.inertias = [float(j_list.get(i)) for i in range(j_list.size())]
        self.refresh_tree()
        win.destroy()

    # --- Berekeningen ---
    def calculate(self):
        choice = self.calc_choice.get()
        try:
            if choice == "Inertia Match":
                J_star = safe_float_str(self.entry_Jstar.get().strip(), "J*")
                J_motor = safe_float_str(self.entry_Jmotor.get().strip(), "J_motor")
                if J_motor == 0:
                    raise ValueError("J_motor mag niet 0 zijn.")
                ratio = J_star / J_motor
                self._set_output(f"Inertia Match = {ratio:.6f}")

            elif choice == "J* (totaal van overbrengingen)":
                M_total, J_total = self._compute_totals()
                if self.not_dimless.get():
                    J_total += M_total
                self._set_output(
                    f"Totaal gecorrigeerde massa: {M_total:.6e} kg\n"
                    f"Totaal massatraagheid (J*): {J_total:.6e} kg·m²"
                )

            elif choice == "Ideale I₀":
                J_motor = safe_float_str(self.entry_Jmotor.get().strip(), "J_motor")
                if not self.entry_Jstar.get().strip():
                    _, J_total = self._compute_totals()
                else:
                    J_total = safe_float_str(self.entry_Jstar.get().strip(), "J*")
                I0 = math.sqrt(J_total / J_motor)
                ratio = f"{I0:.6f} : 1" if I0 >= 1 else f"1 : {1/I0:.6f}"
                self._set_output(f"Ideale I₀ = {I0:.6f}\n({ratio})")

        except Exception as e:
            messagebox.showerror("Fout", str(e))

    def _compute_totals(self):
        M_total, J_total = 0.0, 0.0
        n = len(self.transmissions)
        for i in range(n - 1, -1, -1):  # van laatste naar eerste
            tr = self.transmissions[i]
            M = tr.total_mass()
            J = tr.total_inertia()
            if i != 0:
                M /= tr.I ** 2
                J /= tr.I ** 2
            M_total += M
            J_total += J
        return M_total, J_total

    def _set_output(self, text):
        self.text_output.config(state="normal")
        self.text_output.delete("1.0", "end")
        self.text_output.insert("end", text)
        self.text_output.config(state="disabled")

    def export_result(self):
        content = self.text_output.get("1.0", "end").strip()
        if not content:
            messagebox.showwarning("Leeg", "Geen berekening om te exporteren.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text", "*.txt")])
        if not path:
            return
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines = [
            f"Exportdatum: {timestamp}",
            f"Berekening: {self.calc_choice.get()}",
            "",
            "Overbrengingen (volgorde last → motor):",
        ]
        for i, tr in enumerate(self.transmissions, start=1):
            lines.append(f"  TR{i}: I={tr.I}, 10^-exp={tr.mass_exp}, M={tr.total_mass():.6e}, J={tr.total_inertia():.6e}")
        lines.append("")
        lines.append("Resultaat:")
        lines.append(content)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        messagebox.showinfo("Succes", f"Export opgeslagen:\n{path}")


# ------------------------
# Run
# ------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
