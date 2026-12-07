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

W, H = 600, 265  # pt (proporção 2.26:1 -> ~15 cm x 6.6 cm no relatório)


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
        # Retângulo com cantos arredondados via curvas de Bézier cúbicas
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
        # Aproximação de largura de caracteres Helvetica para centragem precisa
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
            hl, hw = 5.0, 2.4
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
            fill=(0.95, 0.97, 1.0), stroke=(0.22, 0.42, 0.68), title_color=(0.10, 0.24, 0.45), title_size: float = 8.0, body_size: float = 6.8):
        self.rect(x, y, w, h, fill=fill, stroke=stroke, lw=0.9, r=4.0)
        n_total = 1 + len(lines)
        step = min(10.0, (h - 6.0) / max(n_total, 1))
        top_y = y + h / 2.0 + (n_total - 1) * step / 2.0 - 2.5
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
c.rect(8, 36, 282, 222, fill=(0.985, 0.99, 0.996), stroke=(0.75, 0.80, 0.87), lw=0.8, r=6)
c.text_left(16, 245, "(a) Replica Set P-S-S (D14 / D16)", size=8.8, bold=True, color=(0.10, 0.24, 0.45))
c.text_left(16, 234, "Quórum 2/3 | Tolera 1 falha | CP em partição", size=6.7, color=(0.32, 0.37, 0.44))

# Clientes painel (a)
c.box(16, 174, 118, 44, "Escritas e Verificações",
      ["23_carregar.py / CRUD", "w: majority, j: true", "verif.: primary + majority"],
      fill=(0.99, 0.96, 0.91), stroke=(0.78, 0.48, 0.16), title_color=(0.56, 0.30, 0.05), title_size=7.4, body_size=6.3)

c.box(16, 62, 118, 48, "Leituras e Serviços",
      ["P1-P3 / mongodump", "Change Streams (Fase 2)", "readPref: secondaryPref.", "readConcern: majority"],
      fill=(0.92, 0.98, 0.94), stroke=(0.20, 0.58, 0.36), title_color=(0.10, 0.40, 0.22), title_size=7.4, body_size=6.2)

# Nós do Replica Set
c.box(168, 174, 114, 44, "Primary (votante)",
      ["Dados + oplog", "Único ponto de escrita", "Atomicidade por doc. (F1)"],
      fill=(0.90, 0.94, 1.0), stroke=(0.16, 0.38, 0.68), title_color=(0.08, 0.22, 0.48), title_size=7.6, body_size=6.3)

c.box(168, 108, 114, 40, "Secondary 1 (votante)",
      ["Dados + oplog", "Leituras P1-P3 / dump"],
      fill=(0.93, 0.97, 0.99), stroke=(0.28, 0.52, 0.72), title_color=(0.12, 0.30, 0.50), title_size=7.5, body_size=6.3)

c.box(168, 52, 114, 40, "Secondary 2 (votante)",
      ["Dados + oplog", "Change Streams / reserva"],
      fill=(0.93, 0.97, 0.99), stroke=(0.28, 0.52, 0.72), title_color=(0.12, 0.30, 0.50), title_size=7.5, body_size=6.3)

# Setas painel (a): Primary -> Secondary 1 e Primary -> Secondary 2 (via oplog)
c.arrow(134, 196, 168, 196, color=(0.72, 0.42, 0.12), lw=1.0)
c.arrow(225, 174, 225, 148, color=(0.18, 0.40, 0.68), lw=0.9)
c.text_left(229, 158, "oplog", size=6.3, bold=True, color=(0.18, 0.40, 0.68))
# Seta angular discreta à direita: Primary -> Secondary 2 (oplog)
c._add("q 0.180 0.400 0.680 RG 0.85 w 282.00 194.00 m 286.50 194.00 l 286.50 72.00 l S Q")
c.arrow(286.5, 72, 282, 72, color=(0.18, 0.40, 0.68), lw=0.85)
c.arrow(134, 94, 168, 124, color=(0.18, 0.55, 0.34), lw=0.9)
c.arrow(134, 78, 168, 72, color=(0.18, 0.55, 0.34), lw=0.9, dashed=True)

# ===== PAINEL (b): Sharded Cluster (Direita) =====
c.rect(300, 36, 292, 222, fill=(0.985, 0.99, 0.996), stroke=(0.75, 0.80, 0.87), lw=0.8, r=6)
c.text_left(308, 245, "(b) Sharded Cluster Alvo (D15 - Fase 2)", size=8.8, bold=True, color=(0.10, 0.24, 0.45))
c.text_left(308, 234, "Preparado para escala futura; 607,3 MiB cabem hoje em 1 nó", size=6.6, color=(0.32, 0.37, 0.44))

# Clientes + mongos + Config RS
c.box(310, 186, 114, 34, "Aplicação / Scripts",
      ["P1-P3, CRUD, 23_carregar.py"],
      fill=(0.99, 0.96, 0.91), stroke=(0.78, 0.48, 0.16), title_color=(0.56, 0.30, 0.05), title_size=7.4, body_size=6.3)

c.box(454, 186, 128, 34, "Config Servers (RS 3 nós)",
      ["Metadados de chunks (128 MB)"],
      fill=(0.96, 0.94, 0.99), stroke=(0.48, 0.32, 0.68), title_color=(0.34, 0.18, 0.52), title_size=7.3, body_size=6.3)

c.box(366, 132, 160, 34, "Router mongos",
      ["Targeted: P3, R1, upserts F1", "Scatter-gather: P1, P2 (paralelo)"],
      fill=(0.90, 0.94, 1.0), stroke=(0.16, 0.38, 0.68), title_color=(0.08, 0.22, 0.48), title_size=7.6, body_size=6.3)

# Shards
c.box(308, 48, 134, 54, "Shard 1 (RS P-S-S)",
      ["Chunks trade_flows", "Coleções aux. (< 0,2 MiB):", "countries, items, flags, loads", "(não-sharded)"],
      fill=(0.92, 0.98, 0.94), stroke=(0.20, 0.58, 0.36), title_color=(0.10, 0.40, 0.22), title_size=7.4, body_size=6.1)

c.box(452, 48, 132, 54, "Shard 2 .. N (RS P-S-S)",
      ["Chunks trade_flows", "Índices locais (flow_item,", "chave_unica, declarante_flow)", "+ mirror_flows (Fase 2)"],
      fill=(0.92, 0.98, 0.94), stroke=(0.20, 0.58, 0.36), title_color=(0.10, 0.40, 0.22), title_size=7.4, body_size=6.1)

# Setas painel (b)
c.arrow(367, 186, 412, 166, color=(0.56, 0.30, 0.05), lw=0.9)
c.arrow(518, 186, 478, 166, color=(0.48, 0.32, 0.68), lw=0.9, both=True)
c.arrow(416, 132, 375, 102, color=(0.16, 0.38, 0.68), lw=0.95)
c.arrow(476, 132, 518, 102, color=(0.16, 0.38, 0.68), lw=0.95)

# ===== FAIXA INFERIOR: Shard keys + Síntese 2 camadas =====
c.rect(8, 6, 584, 24, fill=(0.94, 0.96, 0.985), stroke=(0.68, 0.76, 0.85), lw=0.7, r=4)
c.text_center(
    300, 19.5,
    "Shard keys (D15): trade_flows = {partner_code, flow, reporter_code} (58.215 chaves; máx. 458 docs) | mirror_flows = {exporter_code, importer_code}",
    size=6.6, bold=True, color=(0.10, 0.24, 0.45)
)
c.text_center(
    300, 10.0,
    "Síntese CAP + BASE (D4/D16): CP na replicação (P-S-S + majority) + BASE aplicacional (lotes F1, loads.finished_at e Change Streams)",
    size=6.4, bold=False, color=(0.22, 0.26, 0.32)
)

c.save(OUT)
print(f"Gerado: {OUT} ({os.path.getsize(OUT):,} bytes)")
