"""Gera o diagrama vetorial da arquitetura Big Data enquadrada nas arquiteturas da aula (FB1, #69, D17).

Dimensionado à largura exata do texto do relatório LaTeX (15 cm = 425 pt), sem título interno
(vai na legenda da figura), garantindo tipografia legível (6,5–8,0 pt reais à escala 1:1).

Mostra:
  - Cold Path (Arquitetura Lambda simplificada: Batch Layer + Serving Layer)
  - Speed Layer clássica explicitamente dispensada (sem broker Kafka/Event Hubs)
  - Criação inicial de mirror_flows por $merge + parte reativa do Change Feed (Change Streams)
  - Faixa transversal Security & Management Fabric (RBAC na base de dados + backup/orquestração)

Usa apenas a biblioteca padrão de Python 3 (PDF 1.4 vetorial com fontes Type 1 em WinAnsiEncoding).

Uso:  .venv/Scripts/python.exe relatorio/latex/figuras/gerar_fig_arquitetura_lambda.py
Saída: relatorio/latex/figuras/arquitetura_lambda_changefeed.pdf
"""
import math
import os
import zlib

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arquitetura_lambda_changefeed.pdf")

# 425 pt = 15,0 cm exatos (largura da mancha de texto no relatório IPBeja -> escala 1:1!)
W, H = 425, 278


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

    def text_left(self, x: float, y: float, txt: str, size: float = 7.2, bold: bool = False, color=(0.12, 0.14, 0.18)):
        font = "F2" if bold else "F1"
        self._add("q")
        self.set_fill(*color)
        self._add(b"BT /" + font.encode() + f" {size:.2f} Tf {x:.2f} {y:.2f} Td (".encode() + esc(txt) + b") Tj ET")
        self._add("Q")

    def text_center(self, cx: float, y: float, txt: str, size: float = 7.2, bold: bool = False, color=(0.12, 0.14, 0.18)):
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

    def polyline_arrow(self, pts: list[tuple[float, float]], color=(0.24, 0.29, 0.36), lw: float = 0.95, dashed: bool = False, both: bool = False):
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

        def head(ax, ay, bx, by):
            ang = math.atan2(by - ay, bx - ax)
            hl, hw = 4.6, 2.2
            px1 = bx - hl * math.cos(ang) + hw * math.sin(ang)
            py1 = by - hl * math.sin(ang) - hw * math.cos(ang)
            px2 = bx - hl * math.cos(ang) - hw * math.sin(ang)
            py2 = by - hl * math.sin(ang) + hw * math.cos(ang)
            self._add(f"{bx:.2f} {by:.2f} m {px1:.2f} {py1:.2f} l {px2:.2f} {py2:.2f} l f")

        head(pts[-2][0], pts[-2][1], pts[-1][0], pts[-1][1])
        if both:
            head(pts[1][0], pts[1][1], pts[0][0], pts[0][1])
        self._add("Q")

    def box(self, x: float, y: float, w: float, h: float, title: str, lines: list[str],
            fill=(0.95, 0.97, 1.0), stroke=(0.22, 0.42, 0.68), title_color=(0.10, 0.24, 0.45),
            title_size: float = 7.4, body_size: float = 6.5, dash: str = "", lw: float = 0.85):
        self.rect(x, y, w, h, fill=fill, stroke=stroke, lw=lw, r=3.5, dash=dash)
        n_total = 1 + len(lines)
        step = min(9.8, (h - 6.0) / max(n_total, 1))
        top_y = y + h / 2.0 + (n_total - 1) * step / 2.0 - 2.4
        self.text_center(x + w / 2.0, top_y, title, size=title_size, bold=True, color=title_color)
        for i, ln in enumerate(lines, start=1):
            self.text_center(x + w / 2.0, top_y - i * step, ln, size=body_size, bold=False, color=(0.20, 0.23, 0.28))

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


def build():
    c = PDFCanvas(W, H)

    c_cold_bg = (0.94, 0.98, 0.95)
    c_cold_bd = (0.16, 0.45, 0.28)
    c_batch_bg = (0.93, 0.96, 1.00)
    c_batch_bd = (0.18, 0.40, 0.68)
    c_serv_bg = (0.91, 0.97, 0.93)
    c_serv_bd = (0.14, 0.46, 0.30)
    c_src_bg = (0.98, 0.96, 0.91)
    c_src_bd = (0.62, 0.44, 0.12)
    c_speed_bg = (0.96, 0.96, 0.97)
    c_speed_bd = (0.56, 0.58, 0.62)
    c_cf_bg = (1.00, 0.96, 0.91)
    c_cf_bd = (0.76, 0.38, 0.08)
    c_cli_bg = (0.95, 0.93, 0.99)
    c_cli_bd = (0.38, 0.26, 0.64)
    c_fab_bg = (0.94, 0.95, 0.98)
    c_fab_bd = (0.34, 0.40, 0.52)
    c_arrow = (0.22, 0.27, 0.35)
    c_orange = (0.78, 0.38, 0.06)

    # =========================================================================
    # LINHA 1 (y = 148..272): Data Source -> COLD PATH (Batch + Serving) -> Analytics Client
    # =========================================================================

    # 1. Data Source (esquerda)
    c.box(4, 162, 74, 96,
          "Data Source",
          ["FAOSTAT", "1-2 releases full", "por ano + revisões", "CSV 7,91 GiB", "(FAO revê anos)"],
          fill=c_src_bg, stroke=c_src_bd, title_color=(0.48, 0.32, 0.06), title_size=7.6, body_size=6.3)

    # 2. Envolvente COLD PATH (Lambda simplificada)
    c.rect(88, 142, 250, 130, fill=c_cold_bg, stroke=c_cold_bd, lw=1.0, r=5.0)
    c.text_left(95, 260, "COLD PATH — Lambda simplificada (Fase 1)", size=7.8, bold=True, color=(0.10, 0.36, 0.20))

    # 2a. Batch Layer
    c.rect(94, 149, 108, 104, fill=(1.0, 1.0, 1.0), stroke=c_batch_bd, lw=0.85, r=4.0)
    c.text_center(148, 242, "Batch Layer", size=7.6, bold=True, color=(0.10, 0.26, 0.50))

    c.box(99, 198, 98, 39,
          "Master Dataset",
          ["zips + sha256 (imutável)", "Parquet 404,0 MiB (52,4 M)"],
          fill=c_batch_bg, stroke=c_batch_bd, title_color=(0.10, 0.24, 0.45), title_size=6.9, body_size=6.0)

    c.box(99, 154, 98, 38,
          "Batch Processing",
          ["DuckDB 4 GB (script 22)", "1.ª insert_many | seg. F1"],
          fill=c_batch_bg, stroke=c_batch_bd, title_color=(0.10, 0.24, 0.45), title_size=6.9, body_size=6.0)

    c.polyline_arrow([(148, 198), (148, 192)], color=c_arrow, lw=0.85)

    # 2b. Serving Layer (MongoDB)
    c.rect(214, 149, 118, 104, fill=(1.0, 1.0, 1.0), stroke=c_serv_bd, lw=0.85, r=4.0)
    c.text_center(273, 242, "Serving Layer (MongoDB)", size=7.5, bold=True, color=(0.08, 0.34, 0.20))

    c.box(219, 196, 108, 41,
          "trade_flows (607,3 MiB)",
          ["3,32 M docs | 4 índices", "zstd | $jsonSchema", "ref.: 4 coleções (0,21 MiB)"],
          fill=c_serv_bg, stroke=c_serv_bd, title_color=(0.08, 0.30, 0.18), title_size=6.7, body_size=5.9)

    c.box(225, 154, 102, 31,
          "mirror_flows (Fase 2)",
          ["18,7 M docs (soft state)", "criação inicial: $merge"],
          fill=(0.98, 0.99, 0.98), stroke=c_serv_bd, title_color=(0.16, 0.38, 0.24), title_size=6.7, body_size=5.9, dash="3 2")

    # Seta criação inicial $merge dentro da Serving Layer (trade_flows -> mirror_flows)
    c.polyline_arrow([(276, 196), (276, 185)], color=c_serv_bd, lw=0.9, dashed=True)
    c.text_left(280, 188, "$merge", size=5.9, bold=True, color=c_serv_bd)

    # Setas principais na Linha 1
    c.polyline_arrow([(78, 217), (99, 217)], color=c_arrow, lw=0.95)
    c.polyline_arrow([(197, 173), (206, 173), (206, 216), (219, 216)], color=c_orange, lw=1.05)

    # 3. Analytics Client (direita)
    c.box(348, 152, 73, 106,
          "Analytics Client",
          ["Data Consumer", "(Análise Descrit.)", "CRUD (27) <->", "Consultas (28)", "--- Fase 2 ---", "Agreg. P1-P3", "Visualiz. (>=3)"],
          fill=c_cli_bg, stroke=c_cli_bd, title_color=(0.26, 0.16, 0.48), title_size=7.3, body_size=6.0)

    # Seta bidirecional em trade_flows (CRUD também escreve!) e leitura em mirror_flows
    c.polyline_arrow([(327, 216), (348, 216)], color=c_arrow, lw=0.95, both=True)
    c.polyline_arrow([(327, 169), (348, 169)], color=c_arrow, lw=0.9, dashed=True)

    # =========================================================================
    # LINHA 2 (y = 68..132): Speed Layer (dispensada) + Change Feed (parte reativa, Fase 2)
    # =========================================================================

    # 4. Speed Layer (dispensada)
    c.rect(88, 68, 118, 62, fill=c_speed_bg, stroke=c_speed_bd, lw=0.85, r=4.0, dash="3 2")
    c.text_center(147, 119, "Speed Layer (DISPENSADA)", size=7.1, bold=True, color=(0.36, 0.38, 0.43))
    c.text_center(147, 106, "Sem broker de streaming", size=6.2, color=(0.30, 0.32, 0.36))
    c.text_center(147, 95, "(ex.: Kafka / Event Hubs).", size=6.2, color=(0.30, 0.32, 0.36))
    c.text_center(147, 84, "1-2 releases full/ano + rev.", size=6.2, color=(0.30, 0.32, 0.36))
    c.text_center(147, 73, "Kappa e IoT rejeitadas.", size=6.1, bold=True, color=(0.38, 0.40, 0.45))

    # Seta tracejada "não usada" desde Data Source
    c.polyline_arrow([(41, 162), (41, 99), (88, 99)], color=(0.60, 0.62, 0.66), lw=0.85, dashed=True)
    c.text_center(64, 104, "não usada", size=6.0, color=(0.48, 0.50, 0.54))

    # 5. Parte reativa do Change Feed (Fase 2)
    c.rect(214, 68, 207, 62, fill=c_cf_bg, stroke=c_cf_bd, lw=0.95, r=4.0, dash="3 2")
    c.text_center(317.5, 119, "Change Feed — só parte reativa (Fase 2)", size=7.2, bold=True, color=(0.60, 0.26, 0.02))
    c.text_center(317.5, 106, "MongoDB Change Streams (oplog do replica set P-S-S)", size=6.2, bold=True, color=(0.30, 0.18, 0.08))
    c.text_center(317.5, 94, "Mantém mirror_flows atualizada (~3,8% em 2024; CRUD)", size=6.1, color=(0.24, 0.20, 0.16))
    c.text_center(317.5, 83, "Alertas de qualidade (valor unitário; sem corrigir dados)", size=6.1, color=(0.24, 0.20, 0.16))
    c.text_center(317.5, 72, "Desacopla a carga de mirror_flows (ganho de rapidez pequeno)", size=5.8, color=(0.42, 0.32, 0.24))

    # Seta oplog: trade_flows -> Change Streams pelo corredor x=221 (sem cruzar mirror_flows!)
    c.polyline_arrow([(221, 196), (221, 130)], color=c_orange, lw=0.95, dashed=True)
    c.text_left(224, 134, "oplog", size=5.9, bold=True, color=c_orange)

    # Seta atualiza: Change Streams -> mirror_flows (x=310)
    c.polyline_arrow([(310, 130), (310, 154)], color=c_orange, lw=0.95, dashed=True)
    c.text_left(313, 134, "atualiza", size=5.9, bold=True, color=c_orange)

    # =========================================================================
    # LINHA 3 (y = 26..58): Faixa transversal Security & Management Fabric (NIST)
    # =========================================================================
    c.rect(4, 26, 417, 32, fill=c_fab_bg, stroke=c_fab_bd, lw=0.85, r=4.0)
    c.text_center(212.5, 47, "Security & Management Fabric (NIST) — transversal à base e à operação", size=7.1, bold=True, color=(0.16, 0.22, 0.34))
    c.text_center(212.5, 34, "Segurança na BD (Fase 2): RBAC / autenticação   |   Operação: mongodump --gzip (17,7 s; dbHash), Python + Docker Compose", size=6.1, color=(0.24, 0.28, 0.36))

    # =========================================================================
    # LEGENDA (y = 4..20)
    # =========================================================================
    c.text_center(212.5, 9.5, "Linha contínua: implementado na Fase 1   |   Tracejado: Fase 2 ($merge, Change Streams, agregações) ou camada dispensada", size=6.1, color=(0.30, 0.34, 0.40))

    c.save(OUT)
    print(f"Gerado: {OUT} ({os.path.getsize(OUT)} bytes)")


if __name__ == "__main__":
    build()
