"""Gera o diagrama vetorial do esquema documental MongoDB (FB2, #70, D18).

Dimensionado à largura exata da mancha de texto do relatório (15 cm = 425 pt), sem título
interno (vai na legenda da figura), garantindo tipografia legível (6,0–7,8 pt reais a 1:1).

Mostra todas as coleções da base `faostat_trade` (5 em produção + `mirror_flows` prevista
para a Fase 2), destacando EMBUTIDO (embedded) vs. NORMALIZADA (referenced), campos exatos
e opcionais (`?`).

Usa apenas a biblioteca padrão de Python 3 (PDF 1.4 vetorial com fontes Type 1 em WinAnsiEncoding).

Uso:  .venv/Scripts/python.exe relatorio/latex/figuras/gerar_fig_esquema_mongodb.py
Saída: relatorio/latex/figuras/esquema_mongodb_colecoes.pdf
"""
import math
import os
import zlib

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esquema_mongodb_colecoes.pdf")

# 425 pt = 15,0 cm exatos (escala 1:1 no relatório LaTeX)
W, H = 425, 362


def esc(text: str) -> bytes:
    raw = text.encode("cp1252")
    out = bytearray()
    for b in raw:
        if b in (40, 41, 92):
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

    def rect(self, x: float, y: float, w: float, h: float, fill=None, stroke=None, lw: float = 0.85, r: float = 4.0, dash: str = ""):
        k = 0.55228475 * r
        self._add("q")
        if fill:
            self.set_fill(*fill)
        if stroke:
            self.set_stroke(*stroke)
            self.set_lw(lw)
            if dash:
                self.set_dash(dash)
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

    def text_left(self, x: float, y: float, txt: str, size: float = 6.8, bold: bool = False, mono: bool = False, color=(0.12, 0.14, 0.18)):
        font = "F3" if mono else ("F2" if bold else "F1")
        self._add("q")
        self.set_fill(*color)
        self._add(b"BT /" + font.encode() + f" {size:.2f} Tf {x:.2f} {y:.2f} Td (".encode() + esc(txt) + b") Tj ET")
        self._add("Q")

    def text_center(self, cx: float, y: float, txt: str, size: float = 7.0, bold: bool = False, color=(0.12, 0.14, 0.18)):
        narrow = set("ijlI1.,;:'!|()[] -/íìîï")
        wide = set("WMm@%&—")
        w_est = 0.0
        for ch in txt:
            if ch in narrow:
                w_est += 0.29
            elif ch in wide:
                w_est += 0.78
            elif ch.isupper():
                w_est += 0.63
            else:
                w_est += 0.51
        w_pt = w_est * size * (1.04 if bold else 1.0)
        self.text_left(cx - w_pt / 2.0, y, txt, size=size, bold=bold, color=color)

    def polyline_arrow(self, pts: list[tuple[float, float]], color=(0.20, 0.36, 0.56), lw: float = 0.9, dashed: bool = False):
        self._add("q")
        self.set_stroke(*color)
        self.set_fill(*color)
        self.set_lw(lw)
        if dashed:
            self.set_dash("3 2")
        segs = [f"{pts[0][0]:.2f} {pts[0][1]:.2f} m"]
        for px, py in pts[1:]:
            segs.append(f"{px:.2f} {py:.2f} l")
        segs.append("S")
        self._add(" ".join(segs))
        self.set_dash("")

        x1, y1 = pts[-2]
        x2, y2 = pts[-1]
        ang = math.atan2(y2 - y1, x2 - x1)
        hl, hw = 4.6, 2.2
        px1 = x2 - hl * math.cos(ang) + hw * math.sin(ang)
        py1 = y2 - hl * math.sin(ang) - hw * math.cos(ang)
        px2 = x2 - hl * math.cos(ang) - hw * math.sin(ang)
        py2 = y2 - hl * math.sin(ang) + hw * math.cos(ang)
        self._add(f"{x2:.2f} {y2:.2f} m {px1:.2f} {py1:.2f} l {px2:.2f} {py2:.2f} l f")
        self._add("Q")

    def pill(self, x: float, y: float, w: float, h: float, txt: str, fill, text_color):
        self.rect(x, y, w, h, fill=fill, stroke=None, r=2.5)
        self.text_center(x + w / 2.0, y + 2.6, txt, size=5.6, bold=True, color=text_color)

    def save(self, path: str):
        raw_stream = b"\n".join(self.ops) + b"\n"
        stream = zlib.compress(raw_stream, level=9)
        objs = [
            b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
            b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
            (f"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.w} {self.h}] "
             f"/Resources << /Font << /F1 4 0 R /F2 5 0 R /F3 6 0 R >> >> /Contents 7 0 R >> endobj\n").encode("ascii"),
            b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >> endobj\n",
            b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >> endobj\n",
            b"6 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >> endobj\n",
            f"7 0 obj << /Filter /FlateDecode /Length {len(stream)} >> stream\n".encode("ascii") + stream + b"\nendstream\nendobj\n",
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


def build():
    c = PDFCanvas(W, H)

    c_main_bg = (0.94, 0.98, 0.95)
    c_main_bd = (0.14, 0.45, 0.28)
    c_emb_bg = (1.00, 0.96, 0.90)
    c_emb_bd = (0.80, 0.42, 0.08)
    c_emb_tx = (0.58, 0.26, 0.02)
    c_ref_bg = (0.93, 0.96, 1.00)
    c_ref_bd = (0.18, 0.40, 0.68)
    c_ref_tx = (0.10, 0.24, 0.46)
    c_f2_bg = (0.96, 0.94, 0.99)
    c_f2_bd = (0.42, 0.28, 0.66)
    c_f2_tx = (0.28, 0.16, 0.48)
    c_arr = (0.20, 0.36, 0.56)
    c_arr_f2 = (0.44, 0.30, 0.66)

    # Layout em 2 colunas largas (425 pt = 15 cm exatos -> fontes 6,2-8,0 pt reais!):
    # Topo (y = 148..356): trade_flows (esquerda, x=4..242) + countries/items/flags (direita, x=268..421)
    # Meio (y = 44..136):  loads (esquerda, x=4..206) + mirror_flows (direita, x=224..421)
    # Base (y = 4..36):    Legenda clara

    # =========================================================================
    # TOPO ESQUERDO: trade_flows (Coleção Principal — x=4..240, y=148..356)
    # =========================================================================
    c.rect(4, 148, 236, 208, fill=c_main_bg, stroke=c_main_bd, lw=1.05, r=4.5)
    c.text_left(11, 344, "trade_flows", size=8.4, bold=True, color=(0.08, 0.32, 0.18))
    c.pill(144, 342, 90, 10.5, "COLEÇÃO PRINCIPAL", (0.78, 0.92, 0.82), (0.08, 0.32, 0.18))
    c.text_left(11, 333, "3.319.673 docs | zstd 607,3 MiB (c/ índices) | $jsonSchema", size=5.9, color=(0.24, 0.32, 0.27))

    c.text_left(11, 321, "_id: ObjectId (gerado pelo MongoDB)", size=6.2, mono=True)
    c.text_left(11, 311, "reporter_code: int -> countries._id", size=6.2, mono=True, color=c_ref_tx)
    c.text_left(11, 301, "partner_code:  int -> countries._id", size=6.2, mono=True, color=c_ref_tx)
    c.text_left(11, 291, "item_code:     int -> items._id", size=6.2, mono=True, color=c_ref_tx)
    c.text_left(11, 281, "flow: \"Import\" | \"Export\"", size=6.2, mono=True)
    c.text_left(11, 271, "Chave única: {partner, flow, reporter, item}", size=6.0, bold=True, color=(0.14, 0.38, 0.24))

    # Subbloco aninhado: years[] (EMBEDDED)
    c.rect(10, 154, 224, 112, fill=c_emb_bg, stroke=c_emb_bd, lw=0.95, r=3.5)
    c.text_left(16, 255, "years[] (1..39 anos; média 7,93)", size=7.0, bold=True, color=c_emb_tx)
    c.pill(174, 253, 54, 10, "EMBEDDED", (0.98, 0.85, 0.68), c_emb_tx)
    c.text_left(16, 243, "year: int (1986 .. ano atual $$NOW)", size=6.1, mono=True)
    c.text_left(16, 233, "value_1000usd: int | long (>= 0)", size=6.1, mono=True)

    # Sub-subbloco aninhado: quantity {} (EMBEDDED)
    c.rect(16, 194, 212, 34, fill=(1.0, 0.99, 0.96), stroke=c_emb_bd, lw=0.75, r=2.8)
    c.text_left(21, 219, "quantity: { ... }  [Embedded]", size=6.2, bold=True, color=c_emb_tx)
    c.text_left(21, 208, "t?: double, head?: int|long, number?: int|long", size=5.8, mono=True)
    c.text_left(21, 198, "({} se sem quantidade; t e head podem coexistir)", size=5.7, color=(0.38, 0.32, 0.26))

    c.text_left(16, 183, "flag_value?, flag_t?, flag_head?, flag_number?", size=5.9, mono=True, color=c_ref_tx)
    c.text_left(21, 174, "-> flags._id (ausente = \"A\" oficial)", size=5.8, color=(0.32, 0.36, 0.42))
    c.text_left(16, 162, "load_id: int, removed_in_load_id?: int -> loads", size=5.9, mono=True, color=c_ref_tx)

    # =========================================================================
    # TOPO DIREITO: 3 Coleções Normalizadas (countries, items, flags)
    # =========================================================================

    # 1. countries (y=298..356)
    c.rect(268, 298, 153, 58, fill=c_ref_bg, stroke=c_ref_bd, lw=0.9, r=4.0)
    c.text_left(274, 345, "countries", size=7.8, bold=True, color=c_ref_tx)
    c.pill(354, 343, 62, 10, "NORMALIZADA", (0.82, 0.89, 0.98), c_ref_tx)
    c.text_left(274, 334, "221 países (195 declarantes)", size=5.9, color=(0.30, 0.35, 0.42))
    c.text_left(274, 322, "_id: int (cód. FAO, PK)", size=6.1, mono=True)
    c.text_left(274, 312, "name: string", size=6.1, mono=True)
    c.text_left(274, 302, "m49: string (3 dígitos)", size=6.1, mono=True)

    # 2. items (y=214..290)
    c.rect(268, 214, 153, 76, fill=c_ref_bg, stroke=c_ref_bd, lw=0.9, r=4.0)
    c.text_left(274, 279, "items", size=7.8, bold=True, color=c_ref_tx)
    c.pill(354, 277, 62, 10, "NORMALIZADA", (0.82, 0.89, 0.98), c_ref_tx)
    c.text_left(274, 268, "572 produtos (558 com dados)", size=5.9, color=(0.30, 0.35, 0.42))
    c.text_left(274, 256, "_id: int (cód. FAO, PK)", size=6.1, mono=True)
    c.text_left(274, 246, "name: string", size=6.1, mono=True)
    c.text_left(274, 236, "cpc: string (ex. \"02122\")", size=6.1, mono=True)
    c.rect(273, 219, 143, 14, fill=c_emb_bg, stroke=c_emb_bd, lw=0.7, r=2.5)
    c.text_left(277, 224, "quantity_units[]: [\"head\",\"t\"]", size=5.8, mono=True, color=c_emb_tx)

    # 3. flags (y=148..206)
    c.rect(268, 148, 153, 58, fill=c_ref_bg, stroke=c_ref_bd, lw=0.9, r=4.0)
    c.text_left(274, 195, "flags", size=7.8, bold=True, color=c_ref_tx)
    c.pill(354, 193, 62, 10, "NORMALIZADA", (0.82, 0.89, 0.98), c_ref_tx)
    c.text_left(274, 184, "4 códigos de qualidade FAO", size=5.9, color=(0.30, 0.35, 0.42))
    c.text_left(274, 171, "_id: \"A\" | \"E\" | \"I\" | \"X\"", size=6.1, mono=True)
    c.text_left(274, 159, "description: string", size=6.1, mono=True)

    # =========================================================================
    # MEIO ESQUERDO: loads (Normalizada — x=4..206, y=42..132)
    # =========================================================================
    c.rect(4, 42, 202, 90, fill=c_ref_bg, stroke=c_ref_bd, lw=0.9, r=4.0)
    c.text_left(11, 121, "loads", size=7.8, bold=True, color=c_ref_tx)
    c.pill(138, 119, 62, 10, "NORMALIZADA", (0.82, 0.89, 0.98), c_ref_tx)
    c.text_left(11, 109, "_id: int (PK) | release: date", size=6.0, mono=True)
    c.text_left(11, 99, "release_type: \"full\"|\"revision\"|\"partial\"", size=5.7, mono=True)
    c.text_left(11, 89, "started_at: date, finished_at?: date", size=5.9, mono=True)
    c.text_left(11, 79, "docs_before?, rows_read?, docs_created?, docs_updated?", size=5.2, mono=True)
    c.rect(10, 47, 190, 27, fill=c_emb_bg, stroke=c_emb_bd, lw=0.7, r=2.5)
    c.text_left(14, 65, "Embedded em loads:", size=5.8, bold=True, color=c_emb_tx)
    c.text_left(14, 57, "years_loaded[]: [2024]", size=5.8, mono=True, color=c_emb_tx)
    c.text_left(14, 49.5, "source_files?[]: [{file, sha256}]", size=5.8, mono=True, color=c_emb_tx)

    # =========================================================================
    # MEIO DIREITO: mirror_flows (Fase 2, derivada — x=218..421, y=42..132)
    # =========================================================================
    c.rect(218, 42, 203, 90, fill=c_f2_bg, stroke=c_f2_bd, lw=0.95, r=4.0, dash="3 2")
    c.text_left(224, 121, "mirror_flows", size=7.8, bold=True, color=c_f2_tx)
    c.pill(342, 119, 74, 10, "FASE 2 (DERIV.)", (0.88, 0.83, 0.96), c_f2_tx)
    c.text_left(224, 110, "18,74 M docs (sem auto-comércio) | soft state", size=5.7, color=(0.34, 0.28, 0.44))
    c.text_left(224, 99, "exporter_code, importer_code, item_code, year", size=5.8, mono=True, color=c_ref_tx)

    c.rect(223, 73, 193, 21, fill=c_emb_bg, stroke=c_emb_bd, lw=0.7, r=2.5)
    c.text_left(227, 85, "by_exporter? [Embedded — FOB]", size=5.8, bold=True, color=c_emb_tx)
    c.text_left(227, 76, "{quantity, value_1000usd, flag_*, load_id}", size=5.5, mono=True, color=c_emb_tx)

    c.rect(223, 47, 193, 21, fill=c_emb_bg, stroke=c_emb_bd, lw=0.7, r=2.5)
    c.text_left(227, 59, "by_importer? [Embedded — CIF]", size=5.8, bold=True, color=c_emb_tx)
    c.text_left(227, 50, "{quantity, value_1000usd, flag_*, load_id}", size=5.5, mono=True, color=c_emb_tx)

    # =========================================================================
    # SETAS DE REFERÊNCIA E DERIVAÇÃO (limpas nos corredores!)
    # =========================================================================

    # trade_flows (reporter_code / partner_code) -> countries._id
    c.polyline_arrow([(240, 314), (254, 314), (254, 324), (268, 324)], color=c_arr, lw=0.9)
    c.text_center(254, 329, "N:1 (2x)", size=5.7, bold=True, color=c_arr)

    # trade_flows (item_code) -> items._id
    c.polyline_arrow([(240, 293), (249, 293), (249, 258), (268, 258)], color=c_arr, lw=0.9)
    c.text_left(252, 274, "N:1", size=5.7, bold=True, color=c_arr)

    # trade_flows.years (flag_*) -> flags._id
    c.polyline_arrow([(234, 184), (254, 184), (254, 173), (268, 173)], color=c_arr, lw=0.9)
    c.text_center(254, 189, "0..1", size=5.7, bold=True, color=c_arr)

    # trade_flows.years (load_id / removed_in_load_id) -> loads._id
    c.polyline_arrow([(95, 154), (95, 132)], color=c_arr, lw=0.9)
    c.text_left(99, 138, "N:1 (load_id)", size=5.7, bold=True, color=c_arr)

    # trade_flows -> mirror_flows (Fase 2: $merge inicial + Change Streams)
    c.polyline_arrow([(220, 148), (220, 140), (260, 140), (260, 132)], color=c_arr_f2, lw=0.95, dashed=True)
    c.text_left(264, 137, "$merge / Change Streams", size=5.7, bold=True, color=c_arr_f2)

    # =========================================================================
    # LEGENDA INFERIOR (y = 4..36)
    # =========================================================================
    c.rect(4, 4, 417, 32, fill=(0.97, 0.98, 0.99), stroke=(0.80, 0.84, 0.88), lw=0.65, r=3.5)
    c.pill(10, 22, 52, 10, "EMBEDDED", (0.98, 0.85, 0.68), c_emb_tx)
    c.text_left(66, 24.5, "Aninhado no documento (máx. 4.344 B << 16 MiB)   |   \"?\" = campo opcional", size=5.9, color=(0.24, 0.28, 0.34))
    c.pill(10, 8, 52, 10, "NORMALIZADA", (0.82, 0.89, 0.98), c_ref_tx)
    c.text_left(66, 10.5, "Coleção separada (0,21 MiB c/ índices; evita 151,4 MiB de nomes em trade_flows)", size=5.9, color=(0.24, 0.28, 0.34))

    c.save(OUT)
    print(f"Gerado: {OUT} ({os.path.getsize(OUT)} bytes)")


if __name__ == "__main__":
    build()
