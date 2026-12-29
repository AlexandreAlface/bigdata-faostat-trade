"""Gera o diagrama vetorial do esquema documental MongoDB (F2, #70).

Mostra todas as coleções da base `faostat_trade` (5 reais da Fase 1 + 1 derivada prevista
para a Fase 2), destacando explicitamente o que está EMBUTIDO (embedded) vs. NORMALIZADO
(referenced) e as respetivas ligações e cardinalidades.

Usa apenas a biblioteca padrão de Python 3 (PDF 1.4 vetorial com fontes Type 1 em
WinAnsiEncoding), sem dependências externas.

Uso:  .venv/Scripts/python.exe relatorio/latex/figuras/gerar_fig_esquema_mongodb.py
Saída: relatorio/latex/figuras/esquema_mongodb_colecoes.pdf
"""
import math
import os
import zlib

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esquema_mongodb_colecoes.pdf")

W, H = 640, 315  # pt (~15 cm x 7,4 cm no relatório)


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

    def text_left(self, x: float, y: float, txt: str, size: float = 7.0, bold: bool = False, mono: bool = False, color=(0.12, 0.14, 0.18)):
        font = "F3" if mono else ("F2" if bold else "F1")
        self._add("q")
        self.set_fill(*color)
        self._add(b"BT /" + font.encode() + f" {size:.2f} Tf {x:.2f} {y:.2f} Td (".encode() + esc(txt) + b") Tj ET")
        self._add("Q")

    def text_center(self, cx: float, y: float, txt: str, size: float = 7.5, bold: bool = False, color=(0.12, 0.14, 0.18)):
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

    def polyline_arrow(self, pts: list[tuple[float, float]], color=(0.25, 0.30, 0.38), lw: float = 0.9, dashed: bool = False):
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
        self.text_center(x + w / 2.0, y + 2.6, txt, size=5.5, bold=True, color=text_color)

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

    # Paleta semântica: Verde = Coleção principal | Laranja = Embedded (aninhado) | Azul = Normalizada (Referenced) | Roxo = Fase 2 derivada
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

    # Título
    c.text_center(W / 2, H - 14,
                  "Esquema Documental MongoDB (faostat_trade): Coleções, Subdocumentos Embedded e Referências Normalizadas",
                  size=8.6, bold=True, color=(0.10, 0.13, 0.18))

    # =========================================================================
    # COLUNA ESQUERDA: Coleções Normalizadas de Domínio (countries, items, flags)
    # =========================================================================

    # 1. countries
    c.rect(12, 224, 146, 62, fill=c_ref_bg, stroke=c_ref_bd, lw=0.9, r=4.0)
    c.text_left(19, 275, "countries", size=7.8, bold=True, color=c_ref_tx)
    c.pill(88, 273, 64, 10, "NORMALIZADA", (0.82, 0.89, 0.98), c_ref_tx)
    c.text_left(19, 263, "221 países (195 declarantes)", size=5.7, color=(0.30, 0.35, 0.42))
    c.text_left(19, 251, "_id: int (cód. FAO, PK)", size=6.1, mono=True)
    c.text_left(19, 241, "name: string", size=6.1, mono=True)
    c.text_left(19, 231, "m49: string (3 dígitos)", size=6.1, mono=True)

    # 2. items
    c.rect(12, 134, 146, 80, fill=c_ref_bg, stroke=c_ref_bd, lw=0.9, r=4.0)
    c.text_left(19, 203, "items", size=7.8, bold=True, color=c_ref_tx)
    c.pill(88, 201, 64, 10, "NORMALIZADA", (0.82, 0.89, 0.98), c_ref_tx)
    c.text_left(19, 191, "572 produtos (558 com dados)", size=5.7, color=(0.30, 0.35, 0.42))
    c.text_left(19, 179, "_id: int (cód. FAO, PK)", size=6.1, mono=True)
    c.text_left(19, 169, "name: string", size=6.1, mono=True)
    c.text_left(19, 159, "cpc: string (ex. \"02122\")", size=6.1, mono=True)
    # Array embutido quantity_units[]
    c.rect(18, 139, 134, 16, fill=c_emb_bg, stroke=c_emb_bd, lw=0.7, r=2.5)
    c.text_left(22, 145, "quantity_units[]: [\"head\",\"t\"]", size=5.7, mono=True, color=c_emb_tx)

    # 3. flags
    c.rect(12, 54, 146, 56, fill=c_ref_bg, stroke=c_ref_bd, lw=0.9, r=4.0)
    c.text_left(19, 99, "flags", size=7.8, bold=True, color=c_ref_tx)
    c.pill(88, 97, 64, 10, "NORMALIZADA", (0.82, 0.89, 0.98), c_ref_tx)
    c.text_left(19, 87, "4 códigos de qualidade FAO", size=5.7, color=(0.30, 0.35, 0.42))
    c.text_left(19, 75, "_id: \"A\" | \"E\" | \"I\" | \"X\"", size=6.1, mono=True)
    c.text_left(19, 64, "description: string", size=6.1, mono=True)

    # =========================================================================
    # CENTRO: Coleção Principal trade_flows (com subdocumentos Embedded!)
    # =========================================================================
    c.rect(192, 54, 240, 232, fill=c_main_bg, stroke=c_main_bd, lw=1.1, r=5.0)
    c.text_left(200, 274, "trade_flows", size=8.4, bold=True, color=(0.08, 0.32, 0.18))
    c.pill(326, 272, 98, 10.5, "COLEÇÃO PRINCIPAL", (0.78, 0.92, 0.82), (0.08, 0.32, 0.18))
    c.text_left(200, 262, "3.319.673 docs | zstd 446,8 MiB + 160,6 MiB índices | $jsonSchema", size=5.6, color=(0.24, 0.32, 0.27))

    # Campos de topo (normalizados / chave natural)
    c.text_left(200, 249, "_id: ObjectId (gerado pelo MongoDB)", size=6.1, mono=True)
    c.text_left(200, 238, "reporter_code: int   -> countries._id", size=6.1, mono=True, color=c_ref_tx)
    c.text_left(200, 228, "partner_code:  int   -> countries._id", size=6.1, mono=True, color=c_ref_tx)
    c.text_left(200, 218, "item_code:     int   -> items._id", size=6.1, mono=True, color=c_ref_tx)
    c.text_left(200, 208, "flow: \"Import\" | \"Export\"", size=6.1, mono=True)
    c.text_left(200, 198, "Chave única: {partner, flow, reporter, item}", size=5.6, bold=True, color=(0.14, 0.38, 0.24))

    # Subbloco aninhado: years[] (EMBEDDED)
    c.rect(200, 62, 224, 130, fill=c_emb_bg, stroke=c_emb_bd, lw=0.95, r=4.0)
    c.text_left(207, 180, "years[]  (1..39 anos; média 7,93)", size=7.0, bold=True, color=c_emb_tx)
    c.pill(362, 178, 56, 10, "EMBEDDED", (0.98, 0.85, 0.68), c_emb_tx)
    c.text_left(207, 168, "year: int (1986 .. ano atual $$NOW)", size=6.0, mono=True)
    c.text_left(207, 158, "value_1000usd: int | long (>= 0)", size=6.0, mono=True)

    # Sub-subbloco aninhado: quantity {} (EMBEDDED)
    c.rect(208, 114, 208, 39, fill=(1.0, 0.99, 0.96), stroke=c_emb_bd, lw=0.75, r=3.0)
    c.text_left(214, 143, "quantity: { ... }   [Embedded — unidades separadas]", size=5.8, bold=True, color=c_emb_tx)
    c.text_left(214, 132, "t?: double | head?: int/long | number?: int/long", size=5.7, mono=True)
    c.text_left(214, 121, "({} se sem quantidade; nunca somar unidades)", size=5.4, color=(0.38, 0.32, 0.26))

    # Campos referenciais dentro de cada ano
    c.text_left(207, 102, "flag_value?, flag_t?, flag_head?, flag_number?", size=5.7, mono=True, color=c_ref_tx)
    c.text_left(212, 92, "-> flags._id (ausente = \"A\" oficial)", size=5.5, color=(0.32, 0.36, 0.42))
    c.text_left(207, 80, "load_id: int               -> loads._id", size=5.8, mono=True, color=c_ref_tx)
    c.text_left(207, 70, "removed_in_load_id?: int   -> loads._id (soft del.)", size=5.7, mono=True, color=c_ref_tx)

    # =========================================================================
    # COLUNA DIREITA: loads (Normalizada) + mirror_flows (Fase 2, derivada)
    # =========================================================================

    # 4. loads (em baixo à direita)
    c.rect(466, 54, 162, 104, fill=c_ref_bg, stroke=c_ref_bd, lw=0.9, r=4.0)
    c.text_left(473, 147, "loads", size=7.8, bold=True, color=c_ref_tx)
    c.pill(558, 145, 64, 10, "NORMALIZADA", (0.82, 0.89, 0.98), c_ref_tx)
    c.text_left(473, 136, "Registo e auditoria de cada carga", size=5.6, color=(0.30, 0.35, 0.42))
    c.text_left(473, 125, "_id: int (1, 2, ... PK)", size=5.9, mono=True)
    c.text_left(473, 115, "release: date | type: full/rev", size=5.8, mono=True)
    c.text_left(473, 105, "started_at / finished_at: date", size=5.8, mono=True)
    c.text_left(473, 95, "rows_read, docs_created/upd.", size=5.8, mono=True)
    # Arrays embutidos na loads
    c.rect(472, 60, 150, 30, fill=c_emb_bg, stroke=c_emb_bd, lw=0.7, r=2.5)
    c.text_left(476, 81, "Embedded em loads:", size=5.5, bold=True, color=c_emb_tx)
    c.text_left(476, 72, "years_loaded[]: [2024]", size=5.6, mono=True, color=c_emb_tx)
    c.text_left(476, 63, "source_files[]: [{file,sha256}]", size=5.5, mono=True, color=c_emb_tx)

    # 5. mirror_flows (em cima à direita — tracejada, Fase 2)
    c.rect(466, 174, 162, 112, fill=c_f2_bg, stroke=c_f2_bd, lw=0.95, r=4.0, dash="3 2")
    c.text_left(473, 275, "mirror_flows", size=7.8, bold=True, color=c_f2_tx)
    c.pill(548, 273, 74, 10, "FASE 2 (DERIV.)", (0.88, 0.83, 0.96), c_f2_tx)
    c.text_left(473, 263, "18,7 M docs | soft state (#22)", size=5.6, color=(0.34, 0.28, 0.44))
    c.text_left(473, 251, "exporter_code, importer_code", size=5.8, mono=True, color=c_ref_tx)
    c.text_left(473, 241, "item_code, year (códigos -> ref.)", size=5.7, mono=True, color=c_ref_tx)
    # Subdocumentos embutidos by_exporter e by_importer
    c.rect(472, 209, 150, 27, fill=c_emb_bg, stroke=c_emb_bd, lw=0.7, r=2.5)
    c.text_left(476, 228, "by_exporter? [Embedded]", size=5.5, bold=True, color=c_emb_tx)
    c.text_left(476, 219, "{quantity, value, flag_*, load_id}", size=5.1, mono=True, color=c_emb_tx)
    c.text_left(476, 211, "(FOB — ausente se não declarou)", size=5.0, color=(0.45, 0.35, 0.26))

    c.rect(472, 178, 150, 27, fill=c_emb_bg, stroke=c_emb_bd, lw=0.7, r=2.5)
    c.text_left(476, 197, "by_importer? [Embedded]", size=5.5, bold=True, color=c_emb_tx)
    c.text_left(476, 188, "{quantity, value, flag_*, load_id}", size=5.1, mono=True, color=c_emb_tx)
    c.text_left(476, 180, "(CIF — ausente se não declarou)", size=5.0, color=(0.45, 0.35, 0.26))

    # =========================================================================
    # SETAS DE REFERÊNCIA NORMALIZADA (com cardinalidades limpas nos corredores)
    # =========================================================================

    # trade_flows (reporter_code / partner_code) -> countries
    c.polyline_arrow([(192, 244), (158, 244)], color=c_arr, lw=0.95)
    c.text_center(175, 249, "N:1 (2x)", size=5.5, bold=True, color=c_arr)

    # trade_flows (item_code) -> items._id
    c.polyline_arrow([(192, 220), (178, 220), (178, 181), (158, 181)], color=c_arr, lw=0.95)
    c.text_center(168, 196, "N:1", size=5.5, bold=True, color=c_arr)

    # trade_flows.years (flag_*) -> flags._id
    c.polyline_arrow([(200, 99), (176, 99), (176, 77), (158, 77)], color=c_arr, lw=0.95)
    c.text_center(167, 102, "0..1", size=5.5, bold=True, color=c_arr)

    # trade_flows.years (load_id / removed_in_load_id) -> loads._id
    c.polyline_arrow([(424, 80), (449, 80), (449, 127), (466, 127)], color=c_arr, lw=0.95)
    c.text_center(441, 105, "N:1", size=5.5, bold=True, color=c_arr)

    # trade_flows -> mirror_flows (geração derivada Fase 2: $merge / Change Streams)
    c.polyline_arrow([(432, 225), (466, 225)], color=c_arr_f2, lw=1.0, dashed=True)
    c.text_center(449, 236, "$merge /", size=5.3, bold=True, color=c_arr_f2)
    c.text_center(449, 229, "Streams", size=5.3, bold=True, color=c_arr_f2)

    # =========================================================================
    # LEGENDA INFERIOR
    # =========================================================================
    c.rect(12, 10, 616, 32, fill=(0.97, 0.98, 0.99), stroke=(0.80, 0.84, 0.88), lw=0.65, r=3.5)
    c.pill(20, 27, 56, 10, "EMBEDDED", (0.98, 0.85, 0.68), c_emb_tx)
    c.text_left(82, 29.5, "Aninhado no documento (lido numa só operação; 1-para-poucos limitado: máx. 4.344 B << 16 MiB)", size=5.9, color=(0.24, 0.28, 0.34))
    c.pill(20, 14, 56, 10, "NORMALIZADA", (0.82, 0.89, 0.98), c_ref_tx)
    c.text_left(82, 16.5, "Coleção separada ligada por código ($lookup no fim; poupa 2.467 MiB de nomes repetidos; < 0,2 MiB total)", size=5.9, color=(0.24, 0.28, 0.34))

    c.save(OUT)
    print(f"Gerado: {OUT} ({os.path.getsize(OUT)} bytes)")


if __name__ == "__main__":
    build()
