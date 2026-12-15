"""Schaltplan-Generator für BullTrace.

Erzeugt KiCad-10-Schaltplandateien (.kicad_sch) aus einer Beschreibung in
Python (siehe design_lite.py). Jeder Pin bekommt einen kurzen Draht mit Netz-Label;
die Verbindungen entstehen ausschließlich über Netznamen. Dadurch liegt alles
auf dem Raster und die Netzliste ist exakt die, die in der Beschreibung steht.
"""
import math
import os
import re
import uuid

SYMDIR = r"C:\Program Files\KiCad\10.0\share\kicad\symbols"
FPDIR = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
PROJECT = "bulltrace_lite"      # Name des KiCad-Projekts (Dateinamen, Pfade der Symbolinstanzen)
NS = uuid.UUID("6f1d3c52-7a1e-4a53-9a0c-b0117ace0001")
G = 2.54


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(str(p) for p in parts)))


ROOT_UUID = uid("root", PROJECT)


# ───────────────────────── S-Expressions ─────────────────────────
class Q(str):
    """Zeichenkette, die in Anführungszeichen ausgegeben wird."""


def parse(text):
    pos = 0
    n = len(text)
    stack = [[]]
    while pos < n:
        ch = text[pos]
        if ch in " \t\r\n":
            pos += 1
        elif ch == "(":
            new = []
            stack[-1].append(new)
            stack.append(new)
            pos += 1
        elif ch == ")":
            stack.pop()
            pos += 1
        elif ch == '"':
            pos += 1
            buf = []
            while text[pos] != '"':
                if text[pos] == "\\":
                    pos += 1
                    c = text[pos]
                    buf.append({"n": "\n", "t": "\t"}.get(c, c))
                else:
                    buf.append(text[pos])
                pos += 1
            pos += 1
            stack[-1].append(Q("".join(buf)))
        else:
            m = re.compile(r'[^\s()"]+').match(text, pos)
            stack[-1].append(m.group(0))
            pos = m.end()
    return stack[0][0]


def _atom(a):
    if isinstance(a, Q):
        return '"' + a.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(a, float):
        s = ("%.4f" % a).rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(a)


def dump(node, ind=0):
    if not isinstance(node, list):
        return "\t" * ind + _atom(node)
    if all(not isinstance(c, list) for c in node):
        return "\t" * ind + "(" + " ".join(_atom(c) for c in node) + ")"
    out = []
    head = []
    i = 0
    while i < len(node) and not isinstance(node[i], list):
        head.append(_atom(node[i]))
        i += 1
    out.append("\t" * ind + "(" + " ".join(head))
    for c in node[i:]:
        out.append(dump(c, ind + 1))
    out.append("\t" * ind + ")")
    return "\n".join(out)


def find(node, key):
    for c in node:
        if isinstance(c, list) and c and c[0] == key:
            return c
    return None


def findall(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


# ───────────────────────── Symbolbibliotheken ─────────────────────────
_libcache = {}


def _load_lib(lib):
    if lib not in _libcache:
        with open(os.path.join(SYMDIR, lib + ".kicad_sym"), encoding="utf-8") as fh:
            tree = parse(fh.read())
        _libcache[lib] = {str(s[1]): s for s in findall(tree, "symbol")}
    return _libcache[lib]


def _clone(n):
    if isinstance(n, list):
        return [_clone(c) for c in n]
    return n


def std_symbol(lib_id):
    """Standardsymbol laden, 'extends' auflösen, als eingebettetes Symbol zurückgeben."""
    lib, name = lib_id.split(":")
    syms = _load_lib(lib)
    s = _clone(syms[name])
    ext = find(s, "extends")
    if ext is not None:
        parent = _clone(syms[str(ext[1])])
        pname = str(parent[1])
        props = {str(p[1]): p for p in findall(s, "property")}
        new = []
        for c in parent:
            if isinstance(c, list) and c[0] == "property" and str(c[1]) in props:
                new.append(props.pop(str(c[1])))
            elif isinstance(c, list) and c[0] == "symbol":
                c[1] = Q(str(c[1]).replace(pname, name, 1))
                new.append(c)
            else:
                new.append(c)
        new[1] = Q(name)
        s = new
    s[1] = Q(lib_id)
    return s


def _font():
    return ["effects", ["font", ["size", 1.27, 1.27]]]


def _prop(name, value, x, y, hide=False, justify=None):
    p = ["property", Q(name), Q(value), ["at", float(x), float(y), 0]]
    if hide:
        p.append(["hide", "yes"])
    eff = _font()
    if justify:
        eff.append(["justify"] + justify)
    p.append(eff)
    return p


def box_symbol(name, left, right, ref="U", width=None):
    """Rechteck-Symbol aus Pinlisten.

    left/right: Listen aus (nummer, name, typ) oder None (Lücke).
    typ: KiCad-Pintyp (passive, input, output, bidirectional, power_in,
    power_out, open_collector, no_connect ...)
    """
    rows = max(len(left), len(right), 1)
    longest_l = max([len(p[1]) for p in left if p] + [1])
    longest_r = max([len(p[1]) for p in right if p] + [1])
    if width is None:
        need = (longest_l + longest_r) * 1.1 + 6 + len(name) * 0.5
        width = max(4, int(math.ceil(need / (2 * G))) * 2) * G
    half_w = width / 2
    top = (rows + 1) // 2 * G + G
    bottom = top - (rows + 1) * G
    lib_id = "pressure_trace_custom:" + name
    s = ["symbol", Q(lib_id),
         ["pin_names", ["offset", 1.016]],
         ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
         _prop("Reference", ref, -half_w, top + 1.27, justify=["left", "bottom"]),
         _prop("Value", name, -half_w, bottom - 1.27, justify=["left", "top"]),
         _prop("Footprint", "", 0, 0, hide=True),
         _prop("Datasheet", "", 0, 0, hide=True),
         _prop("Description", "", 0, 0, hide=True)]
    body = ["symbol", Q(name + "_0_1"),
            ["rectangle", ["start", -half_w, top], ["end", half_w, bottom],
             ["stroke", ["width", 0.254], ["type", "default"]],
             ["fill", ["type", "background"]]]]
    pins = ["symbol", Q(name + "_1_1")]
    for side, lst in (("L", left), ("R", right)):
        for i, p in enumerate(lst):
            if not p:
                continue
            num, pname, ptype = p
            y = top - (i + 1) * G
            x, ang = (-half_w - G, 0) if side == "L" else (half_w + G, 180)
            pins.append(["pin", ptype, "line", ["at", x, y, ang], ["length", G],
                         ["name", Q(pname), _font()],
                         ["number", Q(str(num)), _font()]])
    s.append(body)
    s.append(pins)
    s.append(["embedded_fonts", "no"])
    return s


def symbol_pins(sym, unit=1):
    """Liste (nummer, name, x, y, winkel, typ) für eine Einheit eines Symbols."""
    out = []
    for sub in findall(sym, "symbol"):
        m = re.match(r".*_(\d+)_(\d+)$", str(sub[1]))
        u = int(m.group(1))
        if u not in (0, unit):
            continue
        for p in findall(sub, "pin"):
            at = find(p, "at")
            out.append((str(find(p, "number")[1]), str(find(p, "name")[1]),
                        float(at[1]), float(at[2]), int(float(at[3])) if len(at) > 3 else 0, str(p[1])))
    return out


# ───────────────────────── Entwurfsmodell ─────────────────────────
class Part:
    def __init__(self, ref, lib_id, value, fp, nets, rot=0, fields=None, dnp=False, on_board=True):
        self.ref, self.lib_id, self.value, self.fp = ref, lib_id, value, fp
        self.nets, self.rot, self.fields = nets, rot, fields or {}
        self.dnp, self.on_board = dnp, on_board
        self.x = self.y = 0.0


class Sheet:
    def __init__(self, design, name, title):
        self.design, self.name, self.title = design, name, title
        self.blocks = []
        self.uuid = uid("sheet", name)

    def block(self, title, note=""):
        self.blocks.append({"title": title, "note": note, "ics": [], "passives": []})
        return self

    def _add(self, kind, part):
        if part.ref in self.design.refs:
            raise ValueError("doppelte Referenz " + part.ref)
        self.design.refs[part.ref] = (self, part)
        self.blocks[-1][kind].append(part)
        return part

    def ic(self, ref, sym, value, fp, nets, **kw):
        """nets: dict Pin-Nummer oder Pin-Name -> Netzname (None/'NC' = unbeschaltet)."""
        lib_id = sym if ":" in sym else "pressure_trace_custom:" + sym
        return self._add("ics", Part(ref, lib_id, value, fp, nets, **kw))

    def two(self, ref, lib_id, value, fp, a, b, **kw):
        return self._add("passives", Part(ref, lib_id, value, fp, {"1": a, "2": b}, **kw))

    def r(self, ref, value, a, b, fp="Resistor_SMD:R_0402_1005Metric", **kw):
        return self.two(ref, "Device:R", value, fp, a, b, **kw)

    def c(self, ref, value, a, b, fp="Capacitor_SMD:C_0402_1005Metric", **kw):
        return self.two(ref, "Device:C", value, fp, a, b, **kw)

    def cpol(self, ref, value, plus, minus, fp, **kw):
        return self.two(ref, "Device:C_Polarized", value, fp, plus, minus, **kw)

    def l(self, ref, value, a, b, fp, **kw):
        return self.two(ref, "Device:L", value, fp, a, b, **kw)

    def fb(self, ref, value, a, b, fp="Inductor_SMD:L_0603_1608Metric", **kw):
        return self.two(ref, "Device:FerriteBead", value, fp, a, b, **kw)

    def d(self, ref, value, k, a, fp, sym="Device:D_Schottky", **kw):
        return self.two(ref, sym, value, fp, k, a, **kw)

    def led(self, ref, value, k, a, fp="LED_SMD:LED_0603_1608Metric", **kw):
        return self.two(ref, "Device:LED", value, fp, k, a, **kw)

    def tp(self, ref, net, fp="TestPoint:TestPoint_Pad_D1.5mm"):
        return self._add("passives", Part(ref, "Connector:TestPoint", net, fp, {"1": net}))

    def flag(self, net):
        n = sum(1 for (_, p) in self.design.refs.values() if p.lib_id == "power:PWR_FLAG")
        return self._add("passives", Part("#FLG%02d" % (n + 1), "power:PWR_FLAG", "PWR_FLAG", "", {"1": net}))


class Design:
    def __init__(self):
        self.sheets = []
        self.refs = {}
        self.custom = {}
        self.global_nets = set()

    def symbol(self, name, left, right, ref="U", width=None):
        self.custom["pressure_trace_custom:" + name] = box_symbol(name, left, right, ref, width)

    def sheet(self, name, title):
        s = Sheet(self, name, title)
        self.sheets.append(s)
        return s

    # ── Auflösung ──
    def libsym(self, lib_id):
        if lib_id in self.custom:
            return self.custom[lib_id]
        if lib_id not in _symcache:
            _symcache[lib_id] = std_symbol(lib_id)
        return _symcache[lib_id]

    def resolve(self, part):
        """dict Pin-Nummer -> Netz (None = NC). Prüft, dass alle Pins belegt sind."""
        pins = symbol_pins(self.libsym(part.lib_id))
        by_num = {}
        used = set()
        for num, name, *_ in pins:
            if num in part.nets:
                by_num[num] = part.nets[num]
                used.add(num)
            elif name in part.nets:
                by_num[num] = part.nets[name]
                used.add(name)
            else:
                raise ValueError("%s: Pin %s (%s) hat keine Netzangabe" % (part.ref, num, name))
        extra = set(part.nets) - used
        if extra:
            raise ValueError("%s: unbekannte Pins %s" % (part.ref, sorted(extra)))
        return {k: (None if v in (None, "NC") else v) for k, v in by_num.items()}

    def netlist(self):
        """dict Netz -> sortierte Liste 'REF.PIN' (ohne PWR_FLAG)."""
        nets = {}
        for ref, (sh, part) in self.refs.items():
            if ref.startswith("#"):
                continue
            for num, net in self.resolve(part).items():
                if net:
                    nets.setdefault(net, []).append("%s.%s" % (ref, num))
        return {k: sorted(v) for k, v in nets.items()}

    def compute_globals(self):
        seen = {}
        for ref, (sh, part) in self.refs.items():
            for net in self.resolve(part).values():
                if net:
                    seen.setdefault(net, set()).add(sh.name)
        # Alle Netze global: so heißen sie auf der Leiterplatte genauso wie im Entwurf (ohne Blattpfad)
        self.global_nets |= set(seen)


_symcache = {}


# ───────────────────────── Ausgabe ─────────────────────────
def _xform(px, py, rot):
    r = math.radians(rot)
    x = px * math.cos(r) - py * math.sin(r)
    y = px * math.sin(r) + py * math.cos(r)
    return round(x, 4), round(-y, 4)


def _label(design, sheet, net, x, y, ang, key):
    just = "left" if ang in (0, 90) else "right"
    if net in design.global_nets:
        return ["global_label", Q(net), ["shape", "bidirectional"], ["at", x, y, ang],
                ["effects", ["font", ["size", 1.27, 1.27]], ["justify", just]],
                ["uuid", Q(uid(sheet.name, "gl", key))],
                ["property", Q("Intersheetrefs"), Q("${INTERSHEET_REFS}"), ["at", x, y, 0],
                 ["hide", "yes"], _font()]]
    return ["label", Q(net), ["at", x, y, ang],
            ["effects", ["font", ["size", 1.27, 1.27]], ["justify", just, "bottom"]],
            ["uuid", Q(uid(sheet.name, "l", key))]]


def _place(design, sheet):
    """Einfaches Flusslayout: pro Block ICs nebeneinander, Zweipole in Reihen darunter."""
    y = 30.48
    max_x = 0.0
    texts = []
    for b in sheet.blocks:
        texts.append((b["title"], 25.4, y - 10.16, 2.0))
        if b["note"]:
            lines = b["note"].count("\n") + 1
            texts.append((b["note"], 25.4, y - 6.35 + 2.2 * lines, 1.27))
            y += 2.54 * (lines + 1)
        for p in b["passives"]:
            pp = symbol_pins(design.libsym(p.lib_id))
            if len(pp) == 2 and pp[0][3] == pp[1][3]:
                p.rot = 270  # liegende Zweipole (Dioden, LEDs, Taster) senkrecht stellen, Pin 1 oben
        x = 76.2
        h_max = 0.0
        for p in b["ics"]:
            pins = symbol_pins(design.libsym(p.lib_id))
            xs = [q[2] for q in pins]
            ys = [q[3] for q in pins]
            half_w = max(abs(min(xs)), abs(max(xs)))
            h = max(ys) - min(ys)
            p.x = round((x + half_w) / 1.27) * 1.27
            p.y = round((y + max(ys) + 2.54) / 1.27) * 1.27
            x = p.x + half_w + 96.52
            h_max = max(h_max, h + 7.62)
            max_x = max(max_x, x)
        if b["ics"]:
            y += h_max + 12.7
        per_row = 14
        for i, p in enumerate(b["passives"]):
            col, row = i % per_row, i // per_row
            p.x = 38.1 + col * 22.86
            p.y = round((y + 30.48 + row * 68.58) / 1.27) * 1.27
            max_x = max(max_x, p.x + 22.86)
        if b["passives"]:
            y += ((len(b["passives"]) - 1) // per_row + 1) * 68.58
        y += 25.4
    return texts, max_x + 25.4, y + 12.7


def _sheet_tree(design, sheet):
    texts, w, h = _place(design, sheet)
    for pname, pw, ph in (("A4", 297, 210), ("A3", 420, 297), ("A2", 594, 420), ("A1", 841, 594), ("A0", 1189, 841)):
        if w <= pw and h <= ph:
            paper = ["paper", Q(pname)]
            break
    else:
        paper = ["paper", Q("User"), round(w + 20, 1), round(h + 20, 1)]
    used_libs = []
    items = []
    for b in sheet.blocks:
        for p in b["ics"] + b["passives"]:
            if p.lib_id not in used_libs:
                used_libs.append(p.lib_id)
            sym = design.libsym(p.lib_id)
            pinmap = design.resolve(p)
            is_pwr = p.ref.startswith("#")
            inst = ["symbol", ["lib_id", Q(p.lib_id)], ["at", p.x, p.y, p.rot], ["unit", 1],
                    ["exclude_from_sim", "no"],
                    ["in_bom", "no" if is_pwr or p.lib_id in ("Connector:TestPoint", "Device:NetTie_2") else "yes"],
                    ["on_board", "yes" if p.on_board else "no"], ["dnp", "yes" if p.dnp else "no"],
                    ["uuid", Q(uid(sheet.name, "sym", p.ref))]]
            two_pin = len(pinmap) <= 2 and p in b["passives"]
            if two_pin:
                rx, vx, jr = p.x + 2.54, p.x + 2.54, ["left"]
                ry, vy = p.y - 1.27, p.y + 1.27
            else:
                ys = [q[3] for q in symbol_pins(sym)]
                rx = vx = p.x
                ry, vy = p.y - max(ys) - 5.08, p.y - min(ys) + 5.08
                jr = None
            inst.append(_prop("Reference", p.ref, rx, ry, hide=is_pwr, justify=jr))
            inst.append(_prop("Value", p.value, vx, vy, justify=jr))
            inst.append(_prop("Footprint", p.fp, p.x, p.y, hide=True))
            inst.append(_prop("Datasheet", "", p.x, p.y, hide=True))
            inst.append(_prop("Description", "", p.x, p.y, hide=True))
            for k, v in p.fields.items():
                inst.append(_prop(k, v, p.x, p.y, hide=True))
            for num in pinmap:
                inst.append(["pin", Q(num), ["uuid", Q(uid(sheet.name, "pin", p.ref, num))]])
            inst.append(["instances", ["project", Q(PROJECT),
                                       ["path", Q("/%s/%s" % (ROOT_UUID, sheet.uuid)),
                                        ["reference", Q(p.ref)], ["unit", 1]]]])
            items.append(inst)
            for num, name, px, py, ang, _t in symbol_pins(sym):
                dx, dy = _xform(px, py, p.rot)
                x0, y0 = round(p.x + dx, 4), round(p.y + dy, 4)
                net = pinmap[num]
                if net is None:
                    items.append(["no_connect", ["at", x0, y0],
                                  ["uuid", Q(uid(sheet.name, "nc", p.ref, num))]])
                    continue
                lang = (ang + p.rot + 180) % 360
                x1 = round(x0 + G * math.cos(math.radians(lang)), 4)
                y1 = round(y0 - G * math.sin(math.radians(lang)), 4)
                items.append(["wire", ["pts", ["xy", x0, y0], ["xy", x1, y1]],
                              ["stroke", ["width", 0], ["type", "default"]],
                              ["uuid", Q(uid(sheet.name, "w", p.ref, num))]])
                items.append(_label(design, sheet, net, x1, y1, lang, p.ref + "." + num))
    for i, (txt, tx, ty, size) in enumerate(texts):
        items.append(["text", Q(txt), ["exclude_from_sim", "no"], ["at", tx, ty, 0],
                      ["effects", ["font", ["size", size, size]], ["justify", "left", "bottom"]],
                      ["uuid", Q(uid(sheet.name, "txt", i))]])
    tree = ["kicad_sch", ["version", 20260306], ["generator", Q("eeschema")],
            ["generator_version", Q("10.0")], ["uuid", Q(sheet.uuid)], paper,
            ["title_block", ["title", Q(sheet.title)], ["company", Q("BullTrace")]],
            ["lib_symbols"] + [design.libsym(l) for l in used_libs]]
    tree += items
    tree.append(["embedded_fonts", "no"])
    return tree


def _root_tree(design):
    items = []
    for i, s in enumerate(design.sheets):
        x = 25.4 + (i % 4) * 63.5
        y = 38.1 + (i // 4) * 50.8
        items.append(["sheet", ["at", x, y], ["size", 50.8, 25.4],
                      ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"], ["dnp", "no"],
                      ["stroke", ["width", 0.1524], ["type", "solid"]],
                      ["fill", ["color", 0, 0, 0, 0.0]],
                      ["uuid", Q(s.uuid)],
                      ["property", Q("Sheetname"), Q(s.name), ["at", x, y - 0.7, 0],
                       ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left", "bottom"]]],
                      ["property", Q("Sheetfile"), Q(s.name + ".kicad_sch"), ["at", x, y + 26.2, 0],
                       ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left", "top"]]],
                      ["instances", ["project", Q(PROJECT),
                                     ["path", Q("/" + ROOT_UUID), ["page", Q(str(i + 2))]]]]])
        items.append(["text", Q(s.title), ["exclude_from_sim", "no"], ["at", x + 2.54, y + 12.7, 0],
                      ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left", "bottom"]],
                      ["uuid", Q(uid("root", "txt", s.name))]])
    tree = ["kicad_sch", ["version", 20260306], ["generator", Q("eeschema")],
            ["generator_version", Q("10.0")], ["uuid", Q(ROOT_UUID)], ["paper", Q("A4")],
            ["title_block", ["title", Q("BullTrace / Pressure Trace")], ["company", Q("BullTrace")]],
            ["lib_symbols"]]
    tree += items
    tree.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
    tree.append(["embedded_fonts", "no"])
    return tree


def write(design, outdir):
    design.compute_globals()
    os.makedirs(os.path.join(outdir, "lib"), exist_ok=True)
    for s in design.sheets:
        with open(os.path.join(outdir, s.name + ".kicad_sch"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(dump(_sheet_tree(design, s)) + "\n")
    with open(os.path.join(outdir, PROJECT + ".kicad_sch"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(dump(_root_tree(design)) + "\n")
    lib = ["kicad_symbol_lib", ["version", 20251024], ["generator", Q("bulltrace_gen")],
           ["generator_version", Q("10.0")]]
    for lib_id, sym in sorted(design.custom.items()):
        s = _clone(sym)
        s[1] = Q(lib_id.split(":")[1])
        lib.append(s)
    with open(os.path.join(outdir, "lib", "pressure_trace_custom.kicad_sym"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(dump(lib) + "\n")


# ───────────────────────── Prüfungen ─────────────────────────
def footprint_pads(fp, project_dir):
    lib, name = fp.split(":")
    cands = [os.path.join(FPDIR, lib + ".pretty", name + ".kicad_mod"),
             os.path.join(project_dir, ".pretty", name + ".kicad_mod")]
    for c in cands:
        if os.path.exists(c):
            with open(c, encoding="utf-8") as fh:
                tree = parse(fh.read())
            return {str(p[1]) for p in findall(tree, "pad") if str(p[1]) != ""}
    return None


def check_footprints(design, project_dir):
    """Jeder Symbol-Pin braucht ein Pad; meldet fehlende Footprints und Abweichungen."""
    problems = []
    for ref, (sh, part) in sorted(design.refs.items()):
        if ref.startswith("#") or not part.on_board:
            continue
        pads = footprint_pads(part.fp, project_dir) if part.fp else None
        if pads is None:
            problems.append("%s: Footprint '%s' nicht gefunden" % (ref, part.fp))
            continue
        pins = set(design.resolve(part))
        if pins - pads:
            problems.append("%s: Pins ohne Pad in %s: %s" % (ref, part.fp, sorted(pins - pads)))
        if pads - pins:
            problems.append("%s: Pads ohne Pin in %s: %s" % (ref, part.fp, sorted(pads - pins)))
    return problems


def read_kicad_netlist(path):
    with open(path, encoding="utf-8") as fh:
        tree = parse(fh.read())
    nets = {}
    for net in findall(find(tree, "nets"), "net"):
        name = str(find(net, "name")[1])
        nodes = sorted("%s.%s" % (find(n, "ref")[1], find(n, "pin")[1]) for n in findall(net, "node"))
        nets[name] = nodes
    return nets


def compare_netlist(design, path):
    """Vergleicht die von KiCad exportierte Netzliste mit dem Entwurf (als Pin-Gruppen)."""
    want = {frozenset(v) for v in design.netlist().values()}
    got_named = read_kicad_netlist(path)
    got = {frozenset(v) for k, v in got_named.items() if not k.startswith("unconnected-")}
    diffs = []
    for g in sorted(want - got, key=sorted):
        diffs.append("fehlt/abweichend in KiCad: " + " ".join(sorted(g)))
    for g in sorted(got - want, key=sorted):
        diffs.append("unerwartet in KiCad: " + " ".join(sorted(g)))
    return diffs
