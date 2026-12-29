"""Gera o diagrama vetorial da arquitetura Big Data enquadrada nas arquiteturas da aula (F1, #69, D17).

Mostra a Arquitetura Lambda simplificada (apenas Cold Path: Batch Layer + Serving Layer,
com Speed Layer clássica explicitamente dispensada na ingestão) combinada na Fase 2 com o
Padrão Emergente Change Feed (MongoDB Change Streams como camada reativa).

Usa apenas a biblioteca padrão de Python 3 (PDF 1.4 vetorial com fontes Type 1 em
WinAnsiEncoding), sem dependências externas.

Uso:  .venv/Scripts/python.exe relatorio/latex/figuras/gerar_fig_arquitetura_lambda.py
Saída: relatorio/latex/figuras/arquitetura_lambda_changefeed.pdf
"""
import math
import os
import zlib

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arquitetura_lambda_changefeed.pdf")

W, H = 620, 252  # pt (~15 cm x 6,1 cm no relatório)


def esc(text: str) -> bytes:
    """Codifica texto em WinAnsi (cp1252) escapando parênteses e barras para PDF."""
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

    def text_left(self, x: float, y: float, txt: str, size: float = 8.0, bold: bool = False, color=(0.12, 0.14, 0.18)):
        font = "F2" if bold else "F1"
        self._add("q")
        self.set_fill(*color)
        self._add(b"BT /" + font.encode() + f" {size:.2f} Tf {x:.2f} {y:.2f} Td (".encode() + esc(txt) + b") Tj ET")
        self._add("Q")

    def text_center(self, cx: float, y: float, txt: str, size: float = 8.0, bold: bool = False, color=(0.12, 0.14, 0.18)):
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

    def polyline_arrow(self, pts: list[tuple[float, float]], color=(0.25, 0.30, 0.38), lw: float = 0.95, dashed: bool = False):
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
        hl, hw = 4.8, 2.3
        px1 = x2 - hl * math.cos(ang) + hw * math.sin(ang)
        py1 = y2 - hl * math.sin(ang) - hw * math.cos(ang)
        px2 = x2 - hl * math.cos(ang) - hw * math.sin(ang)
        py2 = y2 - hl * math.sin(ang) + hw * math.cos(ang)
        self._add(f"{x2:.2f} {y2:.2f} m {px1:.2f} {py1:.2f} l {px2:.2f} {py2:.2f} l f")
        self._add("Q")

    def box(self, x: float, y: float, w: float, h: float, title: str, lines: list[str],
            fill=(0.95, 0.97, 1.0), stroke=(0.22, 0.42, 0.68), title_color=(0.10, 0.24, 0.45),
            title_size: float = 7.4, body_size: float = 6.2, dash: str = "", lw: float = 0.85):
        self.rect(x, y, w, h, fill=fill, stroke=stroke, lw=lw, r=3.5, dash=dash)
        n_total = 1 + len(lines)
        step = min(8.8, (h - 6.0) / max(n_total, 1))
        top_y = y + h / 2.0 + (n_total - 1) * step / 2.0 - 2.2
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


def build():
    c = PDFCanvas(W, H)

    # Paleta limpa e consistente com gerar_fig_cap5.py
    c_cold_bg = (0.94, 0.97, 0.95)
    c_cold_bd = (0.18, 0.45, 0.30)
    c_batch_bg = (0.94, 0.96, 1.00)
    c_batch_bd = (0.20, 0.42, 0.68)
    c_serv_bg = (0.92, 0.97, 0.94)
    c_serv_bd = (0.16, 0.46, 0.32)
    c_src_bg = (0.97, 0.96, 0.92)
    c_src_bd = (0.62, 0.44, 0.14)
    c_speed_bg = (0.96, 0.96, 0.97)
    c_speed_bd = (0.58, 0.60, 0.64)
    c_cf_bg = (1.00, 0.96, 0.92)
    c_cf_bd = (0.76, 0.38, 0.10)
    c_cli_bg = (0.95, 0.94, 0.99)
    c_cli_bd = (0.38, 0.28, 0.64)
    c_arrow = (0.24, 0.29, 0.36)
    c_orange = (0.78, 0.40, 0.08)

    # Título superior
    c.text_center(W / 2, H - 15,
                  "Arquitetura do Projeto: Lambda Simplificada (Cold Path) + Padrão Emergente Change Feed (Fase 2)",
                  size=8.6, bold=True, color=(0.10, 0.13, 0.18))

    # 1. Coluna esquerda: Fonte de dados (Data Source)
    c.box(10, 128, 92, 84,
          "Data Source",
          ["FAOSTAT Trade Matrix", "Releases em lote (1-2/ano)", "CSV 7,91 GiB + sha256", "Atraso fonte ~1 ano", "(dados imutáveis)"],
          fill=c_src_bg, stroke=c_src_bd, title_color=(0.48, 0.32, 0.08), title_size=7.6, body_size=6.0)

    # 2. Envolvente superior: COLD PATH (Lambda: Batch Layer + Serving Layer)
    c.rect(114, 116, 388, 112, fill=c_cold_bg, stroke=c_cold_bd, lw=0.95, r=5.0)
    c.text_left(122, 216, "COLD PATH — Arquitetura Lambda simplificada (em vigor na Fase 1)",
                size=7.3, bold=True, color=(0.12, 0.36, 0.22))

    # 2a. Sub-bloco Batch Layer
    c.rect(122, 124, 180, 86, fill=(1.0, 1.0, 1.0), stroke=c_batch_bd, lw=0.85, r=4.0)
    c.text_center(212, 199, "Batch Layer (Master Data + Lote)", size=7.1, bold=True, color=(0.12, 0.28, 0.52))

    c.box(128, 131, 80, 62,
          "Master Dataset",
          ["zips FAO + Parquet", "(script 01: 404,0 MiB)", "52,4 M linhas", "imutável / auditável"],
          fill=c_batch_bg, stroke=c_batch_bd, title_color=(0.10, 0.24, 0.45), title_size=6.8, body_size=5.8)

    c.box(216, 131, 80, 62,
          "Batch Processing",
          ["DuckDB (4 GB RAM)", "script 22 + manifesto", "Carregador F1 (23)", "incremental idempot."],
          fill=c_batch_bg, stroke=c_batch_bd, title_color=(0.10, 0.24, 0.45), title_size=6.8, body_size=5.8)

    c.polyline_arrow([(208, 162), (216, 162)], color=c_arrow, lw=0.9)

    # 2b. Sub-bloco Serving Layer (com corredor à esquerda para a seta do oplog não cruzar mirror_flows)
    c.rect(322, 124, 172, 86, fill=(1.0, 1.0, 1.0), stroke=c_serv_bd, lw=0.85, r=4.0)
    c.text_center(408, 199, "Serving Layer (Batch Views — MongoDB)", size=7.1, bold=True, color=(0.10, 0.36, 0.22))

    c.box(328, 161, 160, 33,
          "trade_flows + Referências",
          ["3,32 M docs | 4 índices | zstd | $jsonSchema", "countries, items, flags, loads (607,3 MiB)"],
          fill=c_serv_bg, stroke=c_serv_bd, title_color=(0.08, 0.30, 0.18), title_size=6.7, body_size=5.7)

    c.box(336, 129, 152, 26,
          "mirror_flows (Fase 2, derivada)",
          ["18,7 M docs | dados espelhados (soft state)"],
          fill=(0.98, 0.99, 0.98), stroke=c_serv_bd, title_color=(0.18, 0.38, 0.26), title_size=6.5, body_size=5.6, dash="3 2")

    # Seta Batch Processing -> Serving Layer
    c.polyline_arrow([(296, 177), (328, 177)], color=c_orange, lw=1.15)
    c.text_center(312, 183, "F1", size=6.0, bold=True, color=c_orange)

    # Seta Data Source -> Master Dataset
    c.polyline_arrow([(102, 162), (128, 162)], color=c_arrow, lw=1.0)

    # 3. Bloco inferior esquerdo: SPEED LAYER DISPENSADA (Hot Path)
    c.rect(114, 40, 190, 64, fill=c_speed_bg, stroke=c_speed_bd, lw=0.85, r=4.5, dash="3 2")
    c.text_center(209, 92, "HOT PATH — Speed Layer (DISPENSADA)", size=7.0, bold=True, color=(0.38, 0.40, 0.45))
    c.text_center(209, 80, "Sem broker de streaming na entrada (ex.: Kafka/Storm)", size=5.8, color=(0.32, 0.34, 0.38))
    c.text_center(209, 69, "Justificação: 1-2 releases/ano em lote; sem dados em", size=5.8, color=(0.32, 0.34, 0.38))
    c.text_center(209, 59, "tempo real (Kappa e IoT também rejeitadas).", size=5.8, color=(0.32, 0.34, 0.38))
    c.text_center(209, 47, "(Reprocessamento sobre Parquet é mais simples)", size=5.5, color=(0.45, 0.47, 0.52))

    # Seta tracejada desde Data Source até Speed Layer dispensada
    c.polyline_arrow([(56, 128), (56, 72), (114, 72)], color=(0.64, 0.66, 0.70), lw=0.8, dashed=True)
    c.text_center(85, 77, "não usada", size=5.6, color=(0.50, 0.52, 0.56))

    # 4. Bloco inferior direito: PADRÃO EMERGENTE CHANGE FEED (Fase 2)
    c.rect(322, 40, 180, 64, fill=c_cf_bg, stroke=c_cf_bd, lw=0.95, r=4.5, dash="3 2")
    c.text_center(412, 92, "Padrão Emergente: Change Feed (Fase 2)", size=7.0, bold=True, color=(0.62, 0.28, 0.04))
    c.text_center(412, 80, "MongoDB Change Streams (camada reativa sobre P-S-S)", size=5.8, bold=True, color=(0.32, 0.20, 0.10))
    c.text_center(412, 68, "1. Atualiza mirror_flows (~3,8% em 2024, resume tokens)", size=5.7, color=(0.26, 0.22, 0.18))
    c.text_center(412, 57, "2. Alertas de qualidade (valor unitário; sem corrigir)", size=5.7, color=(0.26, 0.22, 0.18))
    c.text_center(412, 46, "Reage a alterações em trade_flows (carga F1 ou CRUD)", size=5.5, color=(0.45, 0.35, 0.26))

    # Seta reativa 1: trade_flows -> Change Streams (pela margem esquerda livre x=330, SEM cruzar mirror_flows!)
    c.polyline_arrow([(330, 161), (330, 104)], color=c_orange, lw=1.0, dashed=True)
    c.text_left(334, 108, "oplog", size=5.4, bold=True, color=c_orange)

    # Seta reativa 2: Change Streams -> mirror_flows (x=456)
    c.polyline_arrow([(456, 104), (456, 129)], color=c_orange, lw=1.0, dashed=True)
    c.text_left(460, 108, "atualiza", size=5.4, bold=True, color=c_orange)

    # 5. Coluna direita: Analytics Client (Consumo) + Operação / Admin
    c.box(518, 126, 92, 96,
          "Analytics Client",
          ["Análise Descritiva", "CRUD (script 27)", "Consultas C1-C9 (28)", "--- Fase 2 ---", "Agregações P1-P3", "Visualizações (>=3)", "Segurança RBAC"],
          fill=c_cli_bg, stroke=c_cli_bd, title_color=(0.26, 0.18, 0.48), title_size=7.4, body_size=5.8)

    c.polyline_arrow([(488, 177), (518, 177)], color=c_arrow, lw=1.0)
    c.polyline_arrow([(488, 142), (518, 142)], color=c_arrow, lw=0.9, dashed=True)

    # Caixa de Administração / Backup em baixo à direita
    c.box(518, 40, 92, 64,
          "Operação / Admin",
          ["mongodump --gzip", "(17,7 s; 287,7 MiB)", "dbHash + restauro 95 s", "Orquestração: Python", "+ Docker Compose"],
          fill=(0.95, 0.96, 0.98), stroke=(0.38, 0.44, 0.54), title_color=(0.20, 0.25, 0.34), title_size=6.8, body_size=5.6)

    # Seta limpa do Serving Layer (MongoDB) para Operação / Admin sem cruzar nenhuma outra seta
    c.polyline_arrow([(484, 124), (484, 114), (508, 114), (508, 72), (518, 72)], color=(0.40, 0.46, 0.54), lw=0.85)

    # Rodapé de legenda
    c.rect(10, 8, 600, 22, fill=(0.97, 0.98, 0.99), stroke=(0.80, 0.84, 0.88), lw=0.6, r=3.0)
    c.text_center(W / 2, 16.5,
                  "Linha contínua: implementado na Fase 1  |  Tracejado: Fase 2 (Change Streams, mirror_flows, agregações) ou camada dispensada (Speed Layer)",
                  size=6.0, color=(0.28, 0.32, 0.38))

    c.save(OUT)
    print(f"Gerado: {OUT} ({os.path.getsize(OUT)} bytes)")


if __name__ == "__main__":
    build()
