"""Gera a figura vetorial da arquitetura distribuída do Capítulo 5 (T4.2–T4.4, D14–D16).

Usa apenas a biblioteca padrão de Python 3 (PDF 1.4 vetorial com fontes padrão Type 1 em
WinAnsiEncoding), sem dependências externas.

Uso:  .venv/Scripts/python.exe relatorio/latex/figuras/gerar_fig_cap5.py
Saída: relatorio/latex/figuras/arquitetura_distribuida_cap5.pdf
"""
import math
import os
import zlib

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arquitetura_distribuida_cap5.pdf")

W, H = 600, 184  # pt (proporção 3.26:1 -> ~15 cm x 4.6 cm no relatório)


def esc(text: str) -> bytes:
    """Codifica texto em WinAnsi (cp1252) escapando parênteses e barras para PDF."""
    raw = text.encode("cp1252")
    out = bytearray()
    for b in raw:
        if b in (40, 41, 92):  # '(', ')', '\'
            out.append(92)
        out.append(b)
    return bytes(out)


class PDFCanvas:
    def __init__(self, w: int, h: int):
        self.w = w
        self.h = h
        self.ops: list[bytes] = []

    def _add(self, s: str | bytes):
        self.ops.append(s.encode("ascii") if isinstance(s, str) else s)

    def set_fill(self, r: float, g: float, b: float):
        self._add(f"{r:.3f} {g:.3f} {b:.3f} rg")

    def set_stroke(self, r: float, g: float, b: float):
        self._add(f"{r:.3f} {g:.3f} {b:.3f} RG")

    def set_lw(self, lw: float):
        self._add(f"{lw:.2f} w")

    def set_dash(self, dash: str = ""):
        self._add(f"[{dash}] 0 d")

    def rect(self, x: float, y: float, w: float, h: float, fill=None, stroke=None, lw: float = 0.8, r: float = 4.0):
        k = 0.55228475 * r
        self._add("q")
        if fill:
            self.set_fill(*fill)
        if stroke:
            self.set_stroke(*stroke)
            self.set_lw(lw)
        path = [
            f"{x+r:.2f} {y:.2f} m",
            f"{x+w-r:.2f} {y:.2f} l",
            f"{x+w-r+k:.2f} {y:.2f} {x+w:.2f} {y+r-k:.2f} {x+w:.2f} {y+r:.2f} c",
            f"{x+w:.2f} {y+h-r:.2f} l",
            f"{x+w:.2f} {y+h-r+k:.2f} {x+w-r+k:.2f} {y+h:.2f} {x+w-r:.2f} {y+h:.2f} c",
            f"{x+r:.2f} {y+h:.2f} l",
            f"{x+r-k:.2f} {y+h:.2f} {x:.2f} {y+h-r+k:.2f} {x:.2f} {y+h-r:.2f} c",
            f"{x:.2f} {y+r:.2f} l",
            f"{x:.2f} {y+r-k:.2f} {x+r-k:.2f} {y:.2f} {x+r:.2f} {y:.2f} c",
        ]
        self._add(" ".join(path))
        if fill and stroke:
            self._add("B")
        elif fill:
            self._add("f")
        elif stroke:
            self._add("S")
        self._add("Q")

    def text_center(self, cx: float, y: float, txt: str, size: float = 8.0, bold: bool = False, color=(0.12, 0.14, 0.18)):
        narrow = set("ijlI1.,;:'!|()[] ")
        wide = set("WMm@%&")
        w_est = 0.0
        for ch in txt:
            if ch in narrow:
                w_est += 0.28
            elif ch in wide:
                w_est += 0.78
            elif ch.isupper():
                w_est += 0.62
            else:
                w_est += 0.51
        w_pt = w_est * size * (1.04 if bold else 1.0)
        self.text_left(cx - w_pt / 2.0, y, txt, size=size, bold=bold, color=color)

    def text_left(self, x: float, y: float, txt: str, size: float = 8.0, bold: bool = False, color=(0.12, 0.14, 0.18)):
        font = "F2" if bold else "F1"
        self._add("q")
        self.set_fill(*color)
        self._add(b"BT /" + font.encode() + f" {size:.2f} Tf {x:.2f} {y:.2f} Td (".encode() + esc(txt) + b") Tj ET")
        self._add("Q")

    def arrow(self, x1: float, y1: float, x2: float, y2: float, color=(0.25, 0.30, 0.38), lw: float = 0.9, dashed: bool = False, both: bool = False):
        self._add("q")
        self.set_stroke(*color)
        self.set_fill(*color)
        self.set_lw(lw)
        if dashed:
            self.set_dash("3 2")
        self._add(f"{x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")
        self.set_dash("")

        def head(ax, ay, bx, by):
            ang = math.atan2(by - ay, bx - ax)
            hl, hw = 4.6, 2.2
            px1 = bx - hl * math.cos(ang) + hw * math.sin(ang)
            py1 = by - hl * math.sin(ang) - hw * math.cos(ang)
            px2 = bx - hl * math.cos(ang) - hw * math.sin(ang)
            py2 = by - hl * math.sin(ang) + hw * math.cos(ang)
            self._add(f"{bx:.2f} {by:.2f} m {px1:.2f} {py1:.2f} l {px2:.2f} {py2:.2f} l f")

        head(x1, y1, x2, y2)
        if both:
            head(x2, y2, x1, y1)
        self._add("Q")

    def box(self, x: float, y: float, w: float, h: float, title: str, lines: list[str],
            fill=(0.95, 0.97, 1.0), stroke=(0.22, 0.42, 0.68), title_color=(0.10, 0.24, 0.45), title_size: float = 7.4, body_size: float = 6.2):
        self.rect(x, y, w, h, fill=fill, stroke=stroke, lw=0.85, r=3.5)
        n_total = 1 + len(lines)
        step = min(8.6, (h - 5.0) / max(n_total, 1))
        top_y = y + h / 2.0 + (n_total - 1) * step / 2.0 - 2.3
        self.text_center(x + w / 2.0, top_y, title, size=title_size, bold=True, color=title_color)
        for i, ln in enumerate(lines, start=1):
            self.text_center(x + w / 2.0, top_y - i * step, ln, size=body_size, bold=False, color=(0.22, 0.25, 0.30))

    def save(self, path: str):
        raw_stream = b"\n".join(self.ops) + b"\n"
        stream = zlib.compress(raw_stream, level=9)
        objs = [
            b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
            b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
            (f"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.w} {self.h}] "
             f"/Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >> endobj\n").encode("ascii"),
            b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >> endobj\n",
            b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >> endobj\n",
            f"6 0 obj << /Filter /FlateDecode /Length {len(stream)} >> stream\n".encode("ascii") + stream + b"\nendstream\nendobj\n",
        ]
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = [0]
        for obj in objs:
            offsets.append(len(out))
            out.extend(obj)
        xref_pos = len(out)
        out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
        out.extend((f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n").encode("ascii"))
        with open(path, "wb") as f:
            f.write(out)


c = PDFCanvas(W, H)

# Fundo branco limpo
c.rect(0, 0, W, H, fill=(1, 1, 1), r=0)

# ===== PAINEL (a): Replica Set P-S-S (Esquerda) =====
c.rect(4, 4, 288, 176, fill=(0.985, 0.99, 0.996), stroke=(0.75, 0.80, 0.87), lw=0.8, r=5)
c.text_left(12, 168, "(a) Replica Set P-S-S (D14 / D16)", size=8.4, bold=True, color=(0.10, 0.24, 0.45))
c.text_left(12, 158, "Quórum 2/3 | Tolera 1 falha | CP em partição", size=6.5, color=(0.32, 0.37, 0.44))

# Clientes painel (a)
c.box(12, 110, 120, 40, "Escritas e Verificações",
      ["23_carregar.py / CRUD", "w: majority, j: true", "verif.: primary + majority"],
      fill=(0.99, 0.96, 0.91), stroke=(0.78, 0.48, 0.16), title_color=(0.56, 0.30, 0.05), title_size=7.2, body_size=6.1)

c.box(12, 20, 120, 44, "Leituras e Serviços",
      ["P1-P3 / mongodump", "Change Streams (Fase 2)", "secondaryPref. + majority"],
      fill=(0.92, 0.98, 0.94), stroke=(0.20, 0.58, 0.36), title_color=(0.10, 0.40, 0.22), title_size=7.2, body_size=6.1)

# Nós do Replica Set
c.box(164, 114, 116, 36, "Primary (votante)",
      ["Dados + oplog", "Escritas (F1 atómica)"],
      fill=(0.90, 0.94, 1.0), stroke=(0.16, 0.38, 0.68), title_color=(0.08, 0.22, 0.48), title_size=7.4, body_size=6.1)

c.box(164, 62, 116, 34, "Secondary 1 (votante)",
      ["Dados + oplog", "Leituras P1-P3 / dump"],
      fill=(0.93, 0.97, 0.99), stroke=(0.28, 0.52, 0.72), title_color=(0.12, 0.30, 0.50), title_size=7.3, body_size=6.1)

c.box(164, 14, 116, 34, "Secondary 2 (votante)",
      ["Dados + oplog", "Change Streams / reserva"],
      fill=(0.93, 0.97, 0.99), stroke=(0.28, 0.52, 0.72), title_color=(0.12, 0.30, 0.50), title_size=7.3, body_size=6.1)

# Setas painel (a)
c.arrow(132, 132, 164, 132, color=(0.72, 0.42, 0.12), lw=0.95)
c.arrow(222, 114, 222, 96, color=(0.18, 0.40, 0.68), lw=0.85)
c.text_left(226, 102, "oplog", size=6.1, bold=True, color=(0.18, 0.40, 0.68))
c._add("q 0.180 0.400 0.680 RG 0.85 w 280.00 132.00 m 286.00 132.00 l 286.00 31.00 l S Q")
c.arrow(286.0, 31, 280, 31, color=(0.18, 0.40, 0.68), lw=0.85)
c.arrow(132, 48, 164, 78, color=(0.18, 0.55, 0.34), lw=0.85)
c.arrow(132, 34, 164, 31, color=(0.18, 0.55, 0.34), lw=0.85, dashed=True)

# ===== PAINEL (b): Sharded Cluster (Direita) =====
c.rect(300, 4, 296, 176, fill=(0.985, 0.99, 0.996), stroke=(0.75, 0.80, 0.87), lw=0.8, r=5)
c.text_left(308, 168, "(b) Sharded Cluster Alvo (D15 - Fase 2)", size=8.4, bold=True, color=(0.10, 0.24, 0.45))
c.text_left(308, 158, "Preparado para crescimento; 607,3 MiB cabem hoje em 1 nó", size=6.4, color=(0.32, 0.37, 0.44))

# Clientes + Config RS + mongos
c.box(308, 120, 118, 30, "Aplicação / Scripts",
      ["P1-P3, CRUD, 23_carregar.py"],
      fill=(0.99, 0.96, 0.91), stroke=(0.78, 0.48, 0.16), title_color=(0.56, 0.30, 0.05), title_size=7.2, body_size=6.1)

c.box(454, 120, 134, 30, "Config Servers (RS 3 nós)",
      ["Metadados de chunks (128 MB)"],
      fill=(0.96, 0.94, 0.99), stroke=(0.48, 0.32, 0.68), title_color=(0.34, 0.18, 0.52), title_size=7.1, body_size=6.1)

c.box(366, 74, 164, 30, "Router mongos",
      ["Targeted: P3, R1, F1 | Scatter: P1, P2"],
      fill=(0.90, 0.94, 1.0), stroke=(0.16, 0.38, 0.68), title_color=(0.08, 0.22, 0.48), title_size=7.3, body_size=6.1)

# Shards
c.box(308, 14, 136, 44, "Shard 1 (RS P-S-S)",
      ["Chunks trade_flows (D15)", "Aux. (<0,2 MiB) não-sharded:", "countries, items, flags, loads"],
      fill=(0.92, 0.98, 0.94), stroke=(0.20, 0.58, 0.36), title_color=(0.10, 0.40, 0.22), title_size=7.2, body_size=5.9)

c.box(454, 14, 134, 44, "Shard 2 .. N (RS P-S-S)",
      ["Chunks trade_flows (D15)", "Índices locais + mirror_flows", "{exporter, importer} (F2)"],
      fill=(0.92, 0.98, 0.94), stroke=(0.20, 0.58, 0.36), title_color=(0.10, 0.40, 0.22), title_size=7.2, body_size=5.9)

# Setas painel (b)
c.arrow(367, 120, 412, 104, color=(0.56, 0.30, 0.05), lw=0.85)
c.arrow(521, 120, 482, 104, color=(0.48, 0.32, 0.68), lw=0.85, both=True)
c.arrow(418, 74, 376, 58, color=(0.16, 0.38, 0.68), lw=0.9)
c.arrow(478, 74, 521, 58, color=(0.16, 0.38, 0.68), lw=0.9)

c.save(OUT)
print(f"Gerado: {OUT} ({os.path.getsize(OUT):,} bytes)")
