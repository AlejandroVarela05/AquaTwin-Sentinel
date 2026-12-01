"""Genera el P&ID simplificado (SVG) con los MISMOS IDs que el .inp. Uso: python engineering/P_ID/generar_pid.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "app"))
from aquatwin.network import ScenarioConfig, build_network  # noqa: E402
from aquatwin.params import load_params  # noqa: E402

p = load_params()
net = build_network(p, ScenarioConfig())
L = net["links"]
W, H = 1100, 640
s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Arial" font-size="12">',
     '<defs><marker id="ar" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#0b6e99"/></marker></defs>',
     f'<rect width="{W}" height="{H}" fill="white"/>',
     '<text x="20" y="28" font-size="17" font-weight="bold">P&amp;ID simplificado · zona de tres toboganes (AquaTwin Sentinel, parque ficticio)</text>',
     '<text x="20" y="46" fill="#555">IDs idénticos a model/base_aquatwin.inp · cotas en m (datum 100,00 = lámina del vaso R0) · flechas = sentido del flujo</text>']
def line(x1, y1, x2, y2, w=3, c="#0b6e99", arrow=True, dash=""):
    mk = 'marker-end="url(#ar)"' if arrow else ""
    da = f'stroke-dasharray="{dash}"' if dash else ""
    s.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" {mk} {da}/>')
def txt(x, y, t, **k):
    a = " ".join(f'{kk.replace("_", "-")}="{v}"' for kk, v in k.items())
    s.append(f'<text x="{x}" y="{y}" {a}>{t}</text>')
def valve(x, y, lab, kind="gate"):
    s.append(f'<polygon points="{x-9},{y-7} {x+9},{y+7} {x+9},{y-7} {x-9},{y+7}" fill="{"#ffb300" if kind=="tcv" else "white"}" stroke="#333"/>')
    txt(x - 14, y - 12, lab, font_size="11")
def check(x, y, lab):
    s.append(f'<polygon points="{x-9},{y-7} {x+9},{y} {x-9},{y+7}" fill="white" stroke="#333"/><line x1="{x+9}" y1="{y-7}" x2="{x+9}" y2="{y+7}" stroke="#333"/>')
    txt(x - 14, y - 12, lab, font_size="11")
def sensor(x, y, lab):
    s.append(f'<circle cx="{x}" cy="{y}" r="13" fill="#e0f7fa" stroke="#00838f"/>'); txt(x - 11, y + 4, lab, font_size="9")
# vaso R0
s.append('<rect x="30" y="420" width="170" height="90" fill="#b3e5fc" stroke="#0277bd"/>'); txt(40, 445, "R0 vaso de llegada", font_weight="bold"); txt(40, 462, "lámina 100,00 m · 450 m²"); txt(40, 478, "carga constante")
txt(40, 498, "balance fuera de EPANET (S06)", fill="#555", font_size="11")
# aspiración
line(200, 465, 270, 465); txt(205, 455, "T-ASP DN350"); s.append('<rect x="270" y="452" width="34" height="26" fill="#eee" stroke="#333"/>'); txt(272, 445, "PF-01 prefiltro")
line(304, 465, 360, 465); sensor(330, 495, "PT-ASP"); txt(345, 485, "J-ASP 97,0")
# bombas
for i, (pid, y, mod) in enumerate((("P1", 400, "e-NSC 150-315/300 · 30 kW"), ("P2", 530, "e-NSC 125-250/150 · 15 kW"))):
    line(360, 465, 360, y, arrow=False); line(360, y, 400, y)
    s.append(f'<circle cx="420" cy="{y}" r="20" fill="white" stroke="#4b3f72" stroke-width="2"/><polygon points="410,{y-10} 434,{y} 410,{y+10}" fill="#4b3f72"/>')
    txt(400, y - 28, f"{pid}", font_weight="bold"); txt(400, y + 36, mod, font_size="11"); sensor(470, y - 34, f"JT-{pid}")
    line(440, y, 480, y); check(495, y, f"CV-{pid}"); line(505, y, 550, y, arrow=False); line(550, y, 550, 465, arrow=False)
txt(20, 632, "Las válvulas de compuerta de cada bomba están incluidas en la pérdida singular de CV-Px.", fill="#555", font_size="10")
# colector
line(550, 465, 610, 465); sensor(580, 435, "PT-HDR"); txt(568, 548, "J-HDR 97,5 · colector C1")
line(560, 465, 560, 600, c="#888", arrow=False, dash="4 3"); line(560, 600, 115, 600, c="#888", dash="4 3"); line(115, 600, 115, 510, c="#888", dash="4 3")
txt(200, 595, "BP-01 by-pass de caudal mínimo DN20 (válvula de globo) → vaso", fill="#555", font_size="11")
line(610, 465, 660, 465); txt(596, 450, "T-COL DN300"); sensor(640, 495, "FT-TOT"); txt(668, 485, "J-MAN")
# ramales
br = [("A", 150, "TBG-A tubo · 11 m · N-A 112,0", "28 L/s [25-33,3]", "DN150 · 71,5 m"), ("B", 260, "TBG-B velocidad · 14 m · N-B 115,0", "25 L/s [19-33,3]", "DN150 · 101 m"), ("C", 370, "TBG-C familiar · 6 m · N-C 107,0", "50 L/s [42,5-57,5]", "DN200 · 63,5 m")]
line(660, 465, 660, 150, arrow=False)
for b, y, name, q, pipe in br:
    line(660, y, 690, y, arrow=False); valve(700, y, f"VS-{b}"); line(710, y, 800, y); txt(720, y - 8 if b != "A" else y + 18, f"T-{b}1{'a/b' if b=='A' else ''} {pipe}", font_size="11")
    if b == "A":
        s.append(f'<circle cx="755" cy="{y}" r="4" fill="red"/>'); txt(700, y + 66, "J-AL → LK-A (punto de fuga, S04)", fill="#c62828", font_size="10")
    valve(815, y, f"VE-{b}", "tcv"); line(825, y, 860, y); sensor(845, y + 30, f"PT-{b}")
    check(875, y, f"VR-{b}"); line(885, y, 930, y); sensor(905, y + 30, f"FT-{b}"); valve(945, y, f"VA-{b}"); line(955, y, 990, y)
    s.append(f'<path d="M990,{y-14} l18,14 l-18,14 z" fill="#e4572e"/>'); txt(1012, y - 4, f"N-{b}", font_weight="bold"); txt(1012, y + 12, "emisor", font_size="10")
    txt(700, y - 26, name, font_weight="bold"); txt(700, y + 48 if b != "A" else y + 50, f"Q diseño {q}", font_size="11")
# leyenda
ly = 540
txt(640, ly, "Leyenda", font_weight="bold")
s.append(f'<polygon points="645,{ly+12} 663,{ly+26} 663,{ly+12} 645,{ly+26}" fill="white" stroke="#333"/>'); txt(670, ly + 23, "válvula de aislamiento (VS, VA)", font_size="11")
s.append(f'<polygon points="645,{ly+34} 663,{ly+48} 663,{ly+34} 645,{ly+48}" fill="#ffb300" stroke="#333"/>'); txt(670, ly + 45, "válvula de equilibrado TCV (VE)", font_size="11")
s.append(f'<polygon points="645,{ly+56} 663,{ly+63} 645,{ly+70}" fill="white" stroke="#333"/>'); txt(670, ly + 67, "retención (CV, VR)", font_size="11")
s.append(f'<circle cx="654" cy="{ly+85}" r="9" fill="#e0f7fa" stroke="#00838f"/>'); txt(670, ly + 89, "sensor virtual (FT caudal, PT presión, JT potencia)", font_size="11")
txt(870, ly + 23, "Circuito de filtración/desinfección del vaso:", font_size="11"); txt(870, ly + 38, "independiente y solo esquemático", font_size="11"); txt(870, ly + 53, "(RD 742/2013 art. 6; D. 119/2019 art. 12.4)", font_size="11")
s.append("</svg>")
(ROOT / "engineering" / "P_ID" / "pid_zona_toboganes.svg").write_text("\n".join(s))
print("ok", len(L), "tramos")
