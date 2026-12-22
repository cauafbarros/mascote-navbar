"""Mascote de mesa: uma labrador champanhe e uma beagle tricolor sobre a barra de tarefas.

Clique esquerdo numa delas: balão com "App", "Navegador" e "Terminal". Arraste para mover.
Clique direito: menu (ficar paradas, brincar agora, iniciar com o Windows, sair).
Só usa a biblioteca padrão. Requer Python 3.10+ (Windows 10/11).
"""
import ctypes
import datetime
import os
import random
import shutil
import subprocess
import sys
import time
import tkinter as tk
import unicodedata
import webbrowser
from pathlib import Path

IS_WINDOWS = sys.platform == "win32"
if IS_WINDOWS:
    import winreg
    from ctypes import wintypes

# opcional: 1ª linha = nome da labrador, 2ª = nome da beagle (o git ignora este arquivo)
ARQUIVO_NOMES = Path(__file__).resolve().with_name("nomes.txt")
TERMINAL = "windows"  # onde o Claude Code está instalado: "windows" ou "wsl"
URL_WEB = "https://claude.ai/new"
URL_INSTALAR = "https://code.claude.com/docs/en/setup"
CHAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
NOME_RUN = "MascoteClaude"
QUADRO_MS = 90
NOITE = (0, 8)  # das 00h às 8h elas só dormem
SONO_S = 180  # à noite, segundos até voltarem a dormir depois de um clique
OCIOSO_S = 600  # segundos sem mouse e teclado no PC até dormirem
COCHILO_S = (60, 180)  # duração de um cochilo de dia
ENTRE_COCHILOS_S = (1200, 2400)  # tempo acordadas entre os cochilos
PALCO_L, PALCO_A = 104, 46  # tamanho do palco, em células do desenho
TOPO = 7  # linhas livres acima da cabeça, para os chapéus
FOLGA = 36  # quanto a dupla, junta, pode se deslocar dentro do palco
PASSEIO = 0.7  # células por quadro
TRANSPARENTE = "#010203" if IS_WINDOWS else "#bfe3f5"
_mutex = None  # precisa continuar vivo enquanto o programa roda

# ---------------------------------------------------------------- pixel art
CORES = {
    "1": "#7a5434",  # contorno da labrador
    "2": "#43291c",  # contorno da beagle
    # labrador champanhe
    "K": "#ecd6a8", "k": "#f8ebcb", "g": "#cfac70", "d": "#dbb677",
    "n": "#94605a", "p": "#a9786a", "R": "#d0342c", "r": "#98211d",
    # beagle tricolor
    "T": "#bd7130", "t": "#94521f", "W": "#fbf7ee", "w": "#d9cdbd",
    "S": "#35303a", "N": "#1c1618", "V": "#a9dc2a", "u": "#6c9a14", "C": "#e3c9a4",
    # comuns
    "E": "#3a1f12", "b": "#ffffff", "z": "#4a74bd", "B": "#e8483f", "y": "#ffd45c",
    # fantasias
    "P": "#8a4fc4", "A": "#3f9fd8", "G": "#2f9e4f", "Y": "#f5c52f", "O": "#e8c56a", "o": "#c2933a",
    "H": "#f08fb0", "L": "#ee8a2b", "Q": "#4b2e6e", "q": "#6f479c",
}


def _g(texto):
    """Uma parte do desenho: linhas separadas por espaço."""
    return texto.split()


# Partes desenhadas viradas para a direita. O contorno é acrescentado por código.
LABRADOR = {
    "cabeca": _g("""....kkkkk....... ..KKKKKKKK...... .KKKKKKKKKK..... .KKKKKKKKEbK....
        KKKKKKKKKEEKKK.. KKKKKKKKKKKkkknn KKKKKKKKKKkkkknn KKKKKKKKKkkkkkkk
        .KKKKKKKkkkkkpp. ..gKKKKKKgggg... ...gggKKK......."""),
    "orelha": _g(".ddd.. ddddd. dddddd dddddd .ddddd .ddddg ..dddg ...gg."),
    "frente": _g("""...kkkkkkk... .KKKkkkkkKKK. .KKKKKkKKKKK. KKKKKKkKKKKKK
        KKKEbKkKEbKKK KKKEEKkKEEKKK KKKKkkkkkKKKK KKKkknnnkkKKK
        .KKkkknkkkKK. .gKkkkpkkkKg. ..ggkkkkkgg.. ....ggggg...."""),
    "orelha_f": _g("..dddd .ddddd dddddd ddddg. ddddg. dddg.. .gg..."),
    "pescoco": _g("...KKKKKK ..KKKKKKK .KKKKKKKK KKKKKKKKk KKKKKKKkk KKKKKKkk."),
    "coleira": _g("RR...... rRRR.... ..rRRRR. ....rRRR .....RR. .....RR. .....rR."),
    "coleira_f": _g("RRr.....rRR .rRRRRRRRr. ....rRRr... .....RR.... .....RR.... ......RR... ......rR..."),
    "torso": _g("""...KKKKKKKKKK..... .KKKKKKKKKKKKKKK.. KKKKKKKKKKKKKKKKK. KKKKKKKKKKKKKKKKKK
        KKKKKKKKKKKKKKKKKk KKKKKKKKKKKKKKKKkk gKKKKKKKKKKKKKKKkk ggKKKKKKKKKKKKKKk.
        .gggggKKKKggggg..."""),
    "sentado": _g("""........KKKKK.. .......KKKKKKK. ......KKKKKKKKK .....KKKKKKKKKk
        ....KKKKKKKKKkk ...KKKKKKKKKKkk ..KKKKKKKKKKkkk .KKKKKKKKKKKkkk
        .KKKKKKKKKKKkk. KKKKKKKKKKKKkk. KKKKKKKKKKKKk.. gKKKKKKKKKKg..."""),
    "deitado": _g("""....KKKKKKKKKK...... ..KKKKKKKKKKKKKKK... .KKKKKKKKKKKKKKKKKk.
        KKKKKKKKKKKKKKKKKkkk KKKKKKKKKKKKKKKKkkkk KKKKKKKKKKKKKKKKkkkk
        gKKKKKKKKKKKKKKKKkk. .gggggggggggggggg..."""),
    "reverencia": _g("""..KKKK............ .KKKKKKKK......... KKKKKKKKKKK....... KKKKKKKKKKKKK.....
        KKKKKKKKKKKKKKK... KKKKKKKKKKKKKKKKK. gKKKKKKKKKKKKKKKKK .ggKKKKKKKKKKKKKKK
        ....ggKKKKKKKKKKkk .......gggKKKKKkk."""),
    "coxa": _g("..KKKKK.. .KKKKKKK. KKKKKKKKK KKKKKKKKK KKKKKKKKg gKKKKKKgg .ggKKKgg."),
    "pata_deitada": _g("KKKKKKK... KKKKKKKKK. gKKKKKKkkk"),
    "pingente": _g("RRR .RR .rR"),
    "rabo": [_g("KK..... KKK.... .KKK... .KKKK.. ..KKKK. ...KKKK ....KKK"),
             _g("....... KK..... KKKK... .KKKKK. ..KKKKK ....KKK .....KK")],
    "rabo_chao": [_g("KK....... KKKK..... .KKKKKKKK ...KKKKKK"),
                  _g("......... ......... KKKKKKKKK .KKKKKKKK")],
    # patas: (cor de cima, cor de baixo, linhas com a cor de cima) perto e longe
    "perto": [("K", "K", 0), ("K", "K", 0)],
    "longe": [("g", "g", 0), ("g", "g", 0)],
    "contorno": "1", "fundo": "K",
    "tam": (38, 31),
    # âncoras (x, y) de cada pose; o chão é a penúltima linha
    "em_pe": {"torso": (8, 13), "rabo": (3, 9), "patas": (9, 21, 12, 23), "perna": 9,
              "pescoco": (20, 10), "coleira": (21, 12), "cabeca": (21, 3), "orelha": (22, 5)},
    "senta": {"torso": (9, 18), "coxa": (8, 23), "rabo": (1, 26), "pata": (13, 28),
              "patas": (20, 23), "cabeca": (16, 6)},
    "deita": {"torso": (4, 21), "coxa": (5, 22), "rabo": (1, 25), "patas": (22, 26),
              "cabeca": (20, 10)},
    "dorme": {"cabeca": (20, 18), "orelha": (21, 20)},
    "brinca": {"torso": (8, 14), "rabo": (3, 9), "patas": (9, 13), "chao": (21, 26),
               "cabeca": (21, 15), "orelha": (22, 16), "pingente": (24, 25)},
    "boca": (34, 13),
}

BEAGLE = {
    "cabeca": _g("""...TTTTTT..... .TTTTTTTTWW... .TTTTTTTTWW... TTTTTTTTTEbW..
        TTTTTTTTTEEWW. TTTTTTTTWWWWNN TTTTTTTWWWWWNN .TTTTTWWWWWWW.
        ..TTTWWWWWWw.. ...tWWWww....."""),
    "orelha": _g(".tt.. tttt. ttttt ttttt ttttt .tttt .tttt ..tt."),
    "frente": _g("""....TTWWTT.... ..TTTTWWTTTT.. .TTTTTWWTTTTT. TTTTTTWWTTTTTT
        TTTEbTWWTEbTTT TTTEETWWTEETTT TTTTTWWWWTTTTT TTTWWWNNWWWTTT
        .TTWWWNNWWWTT. .tWWWwwwwWWWt. ..wWWWppWWWw.. ...wwwwwwww..."""),
    "orelha_f": _g("..ttt .tttt ttttt ttttt ttttt ttttt ttttt .tttt .tttt ..tt."),
    "pescoco": _g("...TTTTW ..TTTWWW .SSTWWWW SSSWWWWW SSWWWWW. SWWWWW.."),
    "coleira": _g("CC...... .CCC.... ...CCCC. .....CVV .....VVu ......V."),
    "coleira_f": _g("CC.......CC .CCCCCCCCC. VVu........ uVVV....... .VuV....... ..V........"),
    "torso": _g("""..SSSSSSSSS..... .SSSSSSSSSSSSS.. TSSSSSSSSSSSSSW. TTSSSSSSSSSSSWWW
        TTTSSSSSSSSSTWWW TTTTSSSSSSSTTWWW TTTTWWWWWWWTWWWW .WWWWWWWWWWWWWW.
        ..wwwwwwwwwwww.."""),
    "sentado": _g(""".......SSWW.. ......SSSWWW. .....SSSSWWWW ....SSSSSWWWW
        ...SSSSSTWWWW ..SSSSSTTWWWW .SSSSSSTWWWWW .SSSSSTTWWWWw
        TSSSSTTWWWWw. TTTTTWWWWWw.."""),
    "deitado": _g("""...SSSSSSSSS..... .SSSSSSSSSSSSS... SSSSSSSSSSSSSSWW. TSSSSSSSSSSSSWWWW
        TTSSSSSSSSSTWWWWW TTTTSSSSSTTWWWWWW wwWWWWWWWWWWWWWw. .wwwwwwwwwwwwww.."""),
    "reverencia": _g("""..SSSS.......... .SSSSSSSS....... TSSSSSSSSSS..... TTSSSSSSSSSSS...
        TTTSSSSSSSSSSTW. WTTTSSSSSSSSTWWW .WWWWTTSSSSTWWWW ....wWWWWTTWWWWW
        .......wwWWWWWw."""),
    "coxa": _g("..TTTT.. .TTTTTT. TTTTTTTT TTTTTTTT TTTTTTWW .WWWWWWW ..wwwww."),
    "pata_deitada": _g("WWWWWW.. WWWWWWWW wWWWWWWW"),
    "pingente": _g("VVu .V."),
    "rabo": [_g("WW... WWW.. .WW.. .TT.. .TTT. ..SSS ..SSS"),
             _g("..... WW... WWW.. .WTT. ..TTS ...SS ...SS")],
    "rabo_chao": [_g("WW...... WWTT.... ..TTSSSS ....SSSS"),
                  _g("........ ........ WWTTSSSS WWTTSSSS")],
    "perto": [("T", "W", 2), ("W", "W", 0)],
    "longe": [("t", "w", 2), ("w", "w", 0)],
    "contorno": "2", "fundo": "T",
    "tam": (36, 26),
    "em_pe": {"torso": (6, 11), "rabo": (4, 6), "patas": (7, 17, 10, 19), "perna": 7,
              "pescoco": (16, 9), "coleira": (16, 11), "cabeca": (17, 3), "orelha": (18, 5)},
    "senta": {"torso": (8, 15), "coxa": (7, 18), "rabo": (1, 21), "pata": (11, 23),
              "patas": (16, 19), "cabeca": (16, 3)},
    "deita": {"torso": (4, 16), "coxa": (4, 17), "rabo": (1, 20), "patas": (22, 21),
              "cabeca": (18, 6)},
    "dorme": {"cabeca": (19, 14), "orelha": (20, 16)},
    "brinca": {"torso": (6, 12), "rabo": (4, 7), "patas": (7, 11), "chao": (17, 21),
               "cabeca": (18, 11), "orelha": (19, 13), "pingente": (21, 20)},
    "boca": (29, 11),
}
RACAS = {"labrador": LABRADOR, "beagle": BEAGLE}

# meio da cabeça (coluna), de lado e de frente: onde os chapéus são centralizados
LABRADOR["meio"], BEAGLE["meio"] = (6, 6), (5, 6)

# Fantasias: (coluna que fica no meio da cabeça, desenho). A última linha encosta na testa.
FANTASIAS = {
    "Natal": (7, _g("""...RRRRR..... ..RRRRRRRR... .RRRrRRRRRR.. .RRr.RRRRRRR. WWW.RRRRRRRR.
        WWW.RRRRRRRR. ...WWWWWWWWWW ...WWWWWWWWWW""")),
    "Ano Novo": (4, _g("""...Y.Y... ....Y.... ...YYY... ....P.... ...PPA... ...PAA... ..PAAPP.. ..AAPPA..
        .YYYYYYY.""")),
    "Carnaval": (5, _g(""".....A..... ..P..A..G.. .PPP.A.GGG. .PPPAAAGGG. ..PPPAGGG.. ...PPAGG...
        ..YYYYYYY.. ..YRYAYRY..""")),
    "Páscoa": (4, _g(".WW...WW. WHW...WHW WHW...WHW WHW...WHW WHW...WHW .WHW.WHW. .WWWWWWW.")),
    "Dia das Mães": (6, _g(".H.H.. HHHHH. .HYH.. HHHHH. .HGH.. ...GG.")),
    "Dia dos Namorados": (5, _g("""RR.RR.RR.RR RRRRR.RRRRR .RRR...RRR. ..R.....R.. ..S.....S.. ...S...S...
        ..rrrrrrr..""")),
    "São João": (7, _g("""....OOOOOO..... ...OOOoOOOO.... ...OoOOOoOO.... ...RRRRRRRR.... .OOOOOOOOOOOOO.
        OoOOoOOoOOoOOoO""")),
    "Dia dos Pais": (6, _g("....SS.SS.... ...SSSSSSS... ...SSSSSSS... ...wwwwwww... SSSSSSSSSSSSS")),
    "Independência": (4, _g("...GGG..... .GGGYGGG... GGGYYYGGG.. GGYYAYYGG.. GGGYYYGGG.. YYYYYYYYYYY")),
    "Dia das Crianças": (4, _g("RRRR.AAAA ....S.... ...YYY... .RRYYYAA. RRRYYYAAA RRRYYYAAA")),
    "Halloween": (6, _g("""..QQQ........ ...QQQQ...... ....QQQQ..... ....QQQQQ.... ...QQQQQQ....
        ...LLYYLLL... ..QQQQQQQQQ.. qQqQqQqQqQqQq""")),
}


def pascoa(ano):
    """Domingo de Páscoa (algoritmo gregoriano anônimo)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    l = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes, dia = divmod(h + l - 7 * m + 114, 31)
    return datetime.date(ano, mes, dia + 1)


def segundo_domingo(ano, mes):
    primeiro = datetime.date(ano, mes, 1)
    return primeiro + datetime.timedelta(days=(6 - primeiro.weekday()) % 7 + 7)


def datas_do_ano(ano):
    """[(fantasia, primeiro dia, último dia)] de cada data comemorativa."""
    dia, p = lambda mes, d: datetime.date(ano, mes, d), pascoa(ano)
    antes = lambda n: p - datetime.timedelta(days=n)
    maes, pais = segundo_domingo(ano, 5), segundo_domingo(ano, 8)
    return [
        ("Ano Novo", datetime.date(ano - 1, 12, 31), dia(1, 1)),
        ("Carnaval", antes(50), antes(46)),  # sábado até a Quarta-feira de Cinzas
        ("Páscoa", antes(2), p),  # Sexta-feira Santa até o domingo
        ("Dia das Mães", maes, maes),
        ("Dia dos Namorados", dia(6, 12), dia(6, 12)),
        ("São João", dia(6, 23), dia(6, 24)),
        ("Dia dos Pais", pais, pais),
        ("Independência", dia(9, 7), dia(9, 7)),
        ("Dia das Crianças", dia(10, 12), dia(10, 12)),
        ("Halloween", dia(10, 31), dia(10, 31)),
        ("Natal", dia(12, 24), dia(12, 25)),
        ("Ano Novo", dia(12, 31), datetime.date(ano + 1, 1, 1)),
    ]


def fantasia_do_dia(hoje):
    """Fantasia de 1 dia antes até o fim da data, ou None nos dias comuns."""
    vespera = datetime.timedelta(days=1)
    for nome, inicio, fim in datas_do_ano(hoje.year):
        if inicio - vespera <= hoje <= fim:
            return nome
    return None


# fase do passo: (avanço da pata, quanto ela levanta)
PASSO = [(2, 0), (0, 0), (-2, 0), (0, 2)]
BOLA = _g(".BBB. ByBBB BBBBB BBBBB .BBB.")
LETRA_Z = _g("zzzz ..z. .z.. zzzz")


def _pata(cores, x, y, pe, avanco=0):
    """Pata do quadril (x, y) até o pé na linha 'pe'; só a metade de baixo dobra."""
    cima, baixo, n = cores
    pixels = {}
    for i, linha in enumerate(range(y, pe + 1)):
        t = i / max(1, pe - y)
        desvio = round(avanco * max(0.0, t * 2 - 1) + avanco * min(t, 0.5))
        largura = 4 if linha == pe else 3  # a última linha é a patinha
        for dx in range(largura):
            pixels[x + desvio + dx, linha] = cima if i < n else baixo
    return pixels


def _parte(linhas, pos):
    return {(pos[0] + x, pos[1] + y): c
            for y, linha in enumerate(linhas) for x, c in enumerate(linha) if c != "."}


def _fechar_olhos(linhas, cor):
    """Olho fechado: some a linha de cima e a de baixo vira um risco."""
    novo, vistos = [], 0
    for linha in linhas:
        if "E" in linha:
            vistos += 1
            linha = linha.replace("b", "E")
            if vistos == 1:
                linha = linha.replace("E", cor)
        novo.append(linha)
    return novo


def _compor(raca, camadas):
    """Empilha as partes. Cada camada é (pixels, linha a partir da qual o contorno
    cobre o que está embaixo); None = contorno só onde não há nada."""
    larg, alt = raca["tam"][0], raca["tam"][1] + TOPO
    grade = [["."] * larg for _ in range(alt)]
    for pixels, cobre in camadas:
        pixels = {(x, y + TOPO): cor for (x, y), cor in pixels.items()}
        topo = min(y for _, y in pixels)
        borda = {(x + i, y + j) for x, y in pixels
                 for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))} - pixels.keys()
        for x, y in borda:
            if 0 <= x < larg and 0 <= y < alt:
                if grade[y][x] == "." or (cobre is not None and y - topo >= cobre):
                    grade[y][x] = raca["contorno"]
        for (x, y), cor in pixels.items():
            if 0 <= x < larg and 0 <= y < alt:
                grade[y][x] = cor
    return ["".join(linha) for linha in grade]


def _quadro(raca, pose, fase=0, fechado=False, rabo=0, fantasia=None):
    """Monta um quadro da cachorra virada para a direita."""
    chao = raca["tam"][1] - 2
    cabeca = _fechar_olhos(raca["cabeca"], raca["fundo"]) if fechado else raca["cabeca"]
    frente = _fechar_olhos(raca["frente"], raca["fundo"]) if fechado else raca["frente"]
    longe, perto = raca["longe"], raca["perto"]
    a = raca["em_pe"]

    def chapeu(pos, vista):
        if not fantasia:
            return []
        meio, desenho = FANTASIAS[fantasia]
        return [(_parte(desenho, (pos[0] + raca["meio"][vista] - meio, pos[1] + 2 - len(desenho))), 0)]

    def cabeca_de_frente(pos):  # olhando para quem está na tela
        larg = len(frente[0])
        ex, ey = pos[0], pos[1] + 1
        orelha = raca["orelha_f"]
        return [(_parte(raca["coleira_f"], (pos[0] + (larg - 11) // 2, pos[1] + len(frente) - 1)), 0),
                (_parte(frente, pos), 0),
                (_parte(orelha, (ex - len(orelha[0]) + 2, ey)), 0),
                (_parte([l[::-1] for l in orelha], (ex + larg - 2, ey)), 0)] + chapeu(pos, 1)

    def cabeca_de_lado(anc):
        return [(_parte(cabeca, anc["cabeca"]), 0), (_parte(raca["orelha"], anc["orelha"]), 0)] + chapeu(anc["cabeca"], 0)

    if pose in ("pe", "andar", "salto"):
        sobe = 1 if pose == "andar" and fase % 2 else 0
        dy = lambda p: (p[0], p[1] - sobe)
        hx1, hx2, px1, px2 = a["patas"]  # traseira/dianteira: longe, longe, perto, perto
        y_quadril = chao - a["perna"] + 1 - sobe
        patas = []
        for x, cores, atraso, dianteira in ((hx1, longe[0], 2, False), (hx2, longe[1], 3, True),
                                            (px1, perto[0], 0, False), (px2, perto[1], 1, True)):
            avanco, erguida = PASSO[(fase + atraso) % 4] if pose == "andar" else (0, 0)
            pe = chao - erguida
            if pose == "salto":
                avanco, pe = (3 if dianteira else -3), chao - 3
            patas.append(_pata(cores, x, y_quadril, pe, avanco))
        camadas = [(patas[0], 0), (patas[1], 0),
                   (_parte(raca["rabo"][rabo], dy(a["rabo"])), 0),
                   (_parte(raca["torso"], dy(a["torso"])), None),
                   (patas[2], 3), (patas[3], 3),
                   (_parte(raca["pescoco"], dy(a["pescoco"])), None)]
        lado = cabeca_de_lado({"cabeca": dy(a["cabeca"]), "orelha": dy(a["orelha"])})
        camadas += [lado[0], (_parte(raca["coleira"], dy(a["coleira"])), 0), *lado[1:]]
    elif pose == "senta":
        s = raca["senta"]
        x, y = s["patas"]
        camadas = [(_parte(raca["rabo_chao"][rabo], s["rabo"]), 0),
                   (_pata(longe[1], x + 4, y, chao), 0),
                   (_parte(raca["sentado"], s["torso"]), 0),
                   (_parte(raca["coxa"], s["coxa"]), 0),
                   (_parte(["KKKKKK"] if raca["fundo"] == "K" else ["WWWWWW"], (s["pata"][0], chao)), 0),
                   (_pata(perto[1], x, y, chao), 2)]
        camadas += cabeca_de_frente(s["cabeca"])
    elif pose in ("deita", "dorme"):
        d = raca["deita"]
        x, y = d["patas"]
        camadas = [(_parte(raca["rabo_chao"][rabo], d["rabo"]), 0),
                   (_parte(raca["pata_deitada"], (x + 5, y - 1)), 0),
                   (_parte(raca["deitado"], d["torso"]), 0),
                   (_parte(raca["coxa"], d["coxa"]), 0),
                   (_parte(raca["pata_deitada"], (x, y + 1)), 0)]
        if pose == "deita":
            camadas += cabeca_de_frente(d["cabeca"])
        else:  # cabeça apoiada nas patas
            camadas += cabeca_de_lado(raca["dorme"])
    else:  # reverência de brincar: peito no chão, traseiro no alto
        r = raca["brinca"]
        hx1, hx2 = r["patas"]
        y = r["torso"][1] + 6
        x, yp = r["chao"]
        camadas = [(_pata(longe[0], hx2 + 1, y, chao), 0),
                   (_parte(raca["pata_deitada"], (x + 5, yp - 1)), 0),
                   (_parte(raca["rabo"][rabo], r["rabo"]), 0),
                   (_parte(raca["reverencia"], r["torso"]), None),
                   (_pata(perto[0], hx1 + 1, y, chao), 3),
                   (_parte(raca["pata_deitada"], (x, yp + 1)), 0)]
        lado = cabeca_de_lado(r)
        camadas += lado + [(_parte(raca["pingente"], r["pingente"]), 0)]  # pontinha sob o queixo
    return _compor(raca, camadas)


POSES = {
    "pe": {}, "pisca": {"pose": "pe", "fechado": True},
    "abana": {"pose": "pe", "rabo": 1},
    **{f"andar{i}": {"pose": "andar", "fase": i} for i in range(4)},
    "senta": {}, "senta_pisca": {"pose": "senta", "fechado": True},
    "senta_abana": {"pose": "senta", "rabo": 1},
    "deita": {}, "deita_pisca": {"pose": "deita", "fechado": True},
    "deita_abana": {"pose": "deita", "rabo": 1},
    "dorme": {"fechado": True},
    "reverencia": {}, "reverencia_abana": {"pose": "reverencia", "rabo": 1},
    "salto": {},
}


def montar_grades(fantasia=None):
    """Devolve {(cachorra, quadro, espelhado): linhas}."""
    grades = {}
    for nome, raca in RACAS.items():
        for quadro, opcoes in POSES.items():
            linhas = _quadro(raca, **{"pose": quadro, "fantasia": fantasia, **opcoes})
            grades[nome, quadro, False] = linhas
            grades[nome, quadro, True] = [l[::-1] for l in linhas]
    return grades


def criar_imagem(mestre, linhas, zoom):
    """Grade de texto -> PhotoImage; pixels não pintados ficam transparentes."""
    img = tk.PhotoImage(master=mestre, width=len(linhas[0]), height=len(linhas))
    for y, linha in enumerate(linhas):
        for x, ch in enumerate(linha):
            if ch != ".":
                img.put(CORES[ch], (x, y))
    return img.zoom(zoom)


# ---------------------------------------------------------------- fonte em pixel art
# Cada letra: linhas separadas por "/", da altura das maiúsculas até a base (7 linhas);
# as que descem abaixo da linha têm 9. Acentos são desenhados à parte e somados.
FONTE = {
    "A": ".###./#...#/#...#/#####/#...#/#...#/#...#", "B": "####./#...#/#...#/####./#...#/#...#/####.",
    "C": ".###./#...#/#..../#..../#..../#...#/.###.", "D": "####./#...#/#...#/#...#/#...#/#...#/####.",
    "E": "#####/#..../#..../####./#..../#..../#####", "F": "#####/#..../#..../####./#..../#..../#....",
    "G": ".###./#...#/#..../#.###/#...#/#...#/.###.", "H": "#...#/#...#/#...#/#####/#...#/#...#/#...#",
    "I": "###/.#./.#./.#./.#./.#./###", "J": "..###/...#./...#./...#./...#./#..#./.##..",
    "K": "#...#/#..#./#.#../##.../#.#../#..#./#...#", "L": "#..../#..../#..../#..../#..../#..../#####",
    "M": "#...#/##.##/#.#.#/#.#.#/#...#/#...#/#...#", "N": "#...#/##..#/#.#.#/#..##/#...#/#...#/#...#",
    "O": ".###./#...#/#...#/#...#/#...#/#...#/.###.", "P": "####./#...#/#...#/####./#..../#..../#....",
    "Q": ".###./#...#/#...#/#...#/#.#.#/#..#./.##.#", "R": "####./#...#/#...#/####./#.#../#..#./#...#",
    "S": ".####/#..../#..../.###./....#/....#/####.", "T": "#####/..#../..#../..#../..#../..#../..#..",
    "U": "#...#/#...#/#...#/#...#/#...#/#...#/.###.", "V": "#...#/#...#/#...#/#...#/#...#/.#.#./..#..",
    "W": "#...#/#...#/#...#/#.#.#/#.#.#/#.#.#/.#.#.", "X": "#...#/#...#/.#.#./..#../.#.#./#...#/#...#",
    "Y": "#...#/#...#/.#.#./..#../..#../..#../..#..", "Z": "#####/....#/...#./..#../.#.../#..../#####",
    "a": "...../...../.###./....#/.####/#...#/.####", "b": "#..../#..../####./#...#/#...#/#...#/####.",
    "c": "..../..../.###/#.../#.../#.../.###", "d": "....#/....#/.####/#...#/#...#/#...#/.####",
    "e": "...../...../.###./#...#/#####/#..../.###.", "f": "..##/.#../####/.#../.#../.#../.#..",
    "g": "...../...../.####/#...#/#...#/#...#/.####/....#/.###.",
    "h": "#..../#..../####./#...#/#...#/#...#/#...#", "i": "#/./#/#/#/#/#",
    "j": "..#/.../..#/..#/..#/..#/..#/..#/##.", "k": "#.../#.../#..#/#.#./##../#.#./#..#",
    "l": "#./#./#./#./#./#./.#", "m": "...../...../##.#./#.#.#/#.#.#/#.#.#/#.#.#",
    "n": "...../...../####./#...#/#...#/#...#/#...#", "o": "...../...../.###./#...#/#...#/#...#/.###.",
    "p": "...../...../####./#...#/#...#/#...#/####./#..../#....",
    "q": "...../...../.####/#...#/#...#/#...#/.####/....#/....#",
    "r": "..../..../#.##/##../#.../#.../#...", "s": "..../..../.###/#.../.##./...#/###.",
    "t": ".#../.#../####/.#../.#../.#../..##", "u": "...../...../#...#/#...#/#...#/#...#/.####",
    "v": "...../...../#...#/#...#/#...#/.#.#./..#..", "w": "...../...../#...#/#...#/#.#.#/#.#.#/.#.#.",
    "x": "...../...../#...#/.#.#./..#../.#.#./#...#",
    "y": "...../...../#...#/#...#/#...#/#...#/.####/....#/.###.", "z": "..../..../####/...#/.##./#.../####",
    "0": ".###./#...#/#..##/#.#.#/##..#/#...#/.###.", "1": ".#./##./.#./.#./.#./.#./###",
    "2": ".###./#...#/....#/..##./.#.../#..../#####", "3": "####./....#/....#/.###./....#/....#/####.",
    "4": "...#./..##./.#.#./#..#./#####/...#./...#.", "5": "#####/#..../####./....#/....#/#...#/.###.",
    "6": ".###./#..../#..../####./#...#/#...#/.###.", "7": "#####/....#/...#./..#../..#../..#../..#..",
    "8": ".###./#...#/#...#/.###./#...#/#...#/.###.", "9": ".###./#...#/#...#/.####/....#/....#/.###.",
    " ": ".../.../.../.../.../.../...", ".": "././././././#", ",": "../../../../../.#/.#/#.",
    "!": "#/#/#/#/#/./#", "?": ".###./#...#/....#/..##./..#../...../..#..", "-": ".../.../.../###/.../.../...",
    "'": "#/#/./././././", ":": "././#/./././#", "&": ".##../#..#./#.#../.#.../#.#.#/#..#./.##.#",
}
FONTE = {letra: desenho.rstrip("/").split("/") for letra, desenho in FONTE.items()}
ACENTOS = {"\u0301": ["..#", ".#."], "\u0300": ["#..", ".#."], "\u0302": [".#.", "#.#"],
           "\u0303": [".#.#", "#.#."], "\u0308": ["#.#", "..."]}
CEDILHA = "\u0327"
TEXTO_A = 12  # 3 linhas de acento + 7 da letra + 2 abaixo da base
CAIXA = ["#######", "#.....#", "#.....#", "#.....#", "#.....#", "#.....#", "#######"]
CAIXA_MARCADA = ["#######", "#....##", "#...###", "##.##.#", "#####.#", "#.##..#", "#######"]


def pixels_texto(texto, negrito=False):
    """Texto -> (conjunto de pixels (x, y), largura em pixels)."""
    pixels, x, colocadas = set(), 0, []
    for ch in unicodedata.normalize("NFD", texto):
        if unicodedata.combining(ch):
            if not colocadas:
                continue
            inicio, larg, letra = colocadas[-1]
            if ch == CEDILHA:
                meio = inicio + larg // 2
                pixels |= {(meio, 10), (meio - 1, 11), (meio, 11)}
            elif ch in ACENTOS:
                topo = 0 if letra.isupper() else 2
                if letra == "i":  # o acento fica no lugar do pingo
                    pixels.discard((inicio, 3))
                marca = ACENTOS[ch]
                esq = inicio + round((larg - len(marca[0])) / 2)
                pixels |= {(esq + i, topo + j) for j, l in enumerate(marca)
                           for i, c in enumerate(l) if c == "#"}
            continue
        desenho = FONTE.get(ch, FONTE["?"])
        larg = len(desenho[0])
        pixels |= {(x + i, 3 + j) for j, l in enumerate(desenho) for i, c in enumerate(l) if c == "#"}
        colocadas.append((x, larg, ch))
        x += larg + (2 if negrito else 1)
    if negrito:
        pixels |= {(i + 1, j) for i, j in pixels}
    return pixels, max((i for i, _ in pixels), default=0) + 1


def quebrar_linhas(texto, largura):
    """Divide o texto em linhas que caibam na largura (em pixels da fonte)."""
    linhas = [""]
    for palavra in texto.split():
        tentativa = f"{linhas[-1]} {palavra}".strip()
        if linhas[-1] and pixels_texto(tentativa)[1] > largura:
            linhas.append(palavra)
        else:
            linhas[-1] = tentativa
    return linhas


def imagem_texto(mestre, linhas, cor, zoom, negrito=False):
    """Uma ou mais linhas centralizadas, com fundo transparente."""
    prontas = [pixels_texto(l, negrito) for l in linhas]
    larg = max(l for _, l in prontas)
    img = tk.PhotoImage(master=mestre, width=larg, height=TEXTO_A * len(linhas))
    for n, (pixels, l) in enumerate(prontas):
        for x, y in pixels:
            img.put(cor, (x + (larg - l) // 2, y + n * TEXTO_A))
    return img.zoom(zoom)


def imagem_botao(mestre, texto, larg, zoom, cores, marca=None):
    """Botão com cantos recortados. 'marca' (True/False) desenha uma caixinha à esquerda."""
    fundo, borda, sombra, letra = cores
    alt = 19
    img = tk.PhotoImage(master=mestre, width=larg, height=alt)
    img.put(borda, to=(1, 0, larg - 1, alt))
    img.put(borda, to=(0, 1, larg, alt - 1))
    img.put(fundo, to=(1, 1, larg - 1, alt - 1))
    img.put(sombra, to=(1, alt - 2, larg - 1, alt - 1))
    pixels, l = pixels_texto(texto)
    x0, y0 = (larg - l) // 2, 3
    if marca is not None:  # item de menu: alinhado à esquerda
        x0 = 18
        pixels = {(x + x0, y) for x, y in pixels}
        if marca != "vazio":
            caixa = CAIXA_MARCADA if marca else CAIXA
            pixels |= {(6 + i, 3 + j) for j, li in enumerate(caixa) for i, c in enumerate(li) if c == "#"}
        x0 = 0
    for x, y in pixels:
        img.put(letra, (x + x0, y + y0))
    return img.zoom(zoom)


class BotaoPixel(tk.Label):
    """Botão desenhado: funciona com mouse, Tab, setas, Enter e espaço."""

    NORMAL = ("#f1e3cc", "#cdb48c", "#dcc7a2", CORES["2"])
    DESTAQUE = ("#ffd866", CORES["2"], "#e0b23c", CORES["2"])

    def __init__(self, pai, texto, acao, larg, zoom, marca=None):
        self.imagens = [imagem_botao(pai, texto, larg, zoom, c, marca)
                        for c in (self.NORMAL, self.DESTAQUE)]
        super().__init__(pai, image=self.imagens[0], bg=pai["bg"], bd=0, padx=0, pady=0,
                         highlightthickness=0, takefocus=1, cursor="hand2")
        self.acao = acao
        self.bind("<FocusIn>", lambda e: self.configure(image=self.imagens[1]))
        self.bind("<FocusOut>", lambda e: self.configure(image=self.imagens[0]))
        self.bind("<Enter>", lambda e: self.focus_set())
        self.bind("<ButtonRelease-1>", self.soltou)
        for tecla in ("<Return>", "<KP_Enter>", "<space>"):
            self.bind(tecla, lambda e: self.invoke())

    def soltou(self, ev):  # soltar fora do botão cancela
        if 0 <= ev.x < self.winfo_width() and 0 <= ev.y < self.winfo_height():
            self.invoke()

    def invoke(self):
        self.acao()


# ---------------------------------------------------------------- Windows
def instancia_unica():
    """False se já houver outro mascote rodando."""
    global _mutex
    if not IS_WINDOWS:
        return True
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    k32.CreateMutexW.restype = wintypes.HANDLE
    _mutex = k32.CreateMutexW(None, False, "Local\\MascoteClaude")
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS


def ativar_dpi():
    if IS_WINDOWS:
        try:
            ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)
        except (OSError, AttributeError):
            pass


def area_util(root):
    """(esquerda, topo, direita, base) do monitor principal, sem a barra de tarefas."""
    if IS_WINDOWS:
        spi = ctypes.WinDLL("user32").SystemParametersInfoW
        spi.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
        spi.restype = wintypes.BOOL
        r = wintypes.RECT()
        if spi(0x0030, 0, ctypes.byref(r), 0):  # SPI_GETWORKAREA
            return r.left, r.top, r.right, r.bottom
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - 48


def inicio_da_bandeja():
    """Onde começa a área da setinha, dos ícones e do relógio (None se não achar)."""
    if not IS_WINDOWS:
        return None
    u32 = ctypes.WinDLL("user32")
    u32.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    u32.FindWindowExW.restype = wintypes.HWND
    u32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    u32.GetWindowRect.restype = wintypes.BOOL
    barra = u32.FindWindowExW(None, None, "Shell_TrayWnd", None)
    bandeja = u32.FindWindowExW(barra, None, "TrayNotifyWnd", None) if barra else None
    r = wintypes.RECT()
    if bandeja and u32.GetWindowRect(bandeja, ctypes.byref(r)) and r.right - r.left > 40:
        return r.left
    return None


def tela_cheia():
    """True com jogo, vídeo em tela cheia ou modo de apresentação."""
    if not IS_WINDOWS:
        return False
    try:
        consulta = ctypes.WinDLL("shell32").SHQueryUserNotificationState
        consulta.argtypes = [ctypes.POINTER(ctypes.c_int)]
        consulta.restype = ctypes.c_long
        estado = ctypes.c_int()
        return consulta(ctypes.byref(estado)) == 0 and estado.value in (2, 3, 4)
    except (OSError, AttributeError):
        return False


def segundos_ocioso():
    """Há quantos segundos ninguém usa o mouse ou o teclado (só o tempo, nada do que foi digitado)."""
    if not IS_WINDOWS:
        return 0

    class UltimoUso(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]

    info = UltimoUso(ctypes.sizeof(UltimoUso), 0)
    u32, k32 = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    u32.GetLastInputInfo.argtypes = [ctypes.POINTER(UltimoUso)]
    u32.GetLastInputInfo.restype = wintypes.BOOL
    k32.GetTickCount.restype = wintypes.DWORD
    if not u32.GetLastInputInfo(ctypes.byref(info)):
        return 0
    return ((k32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000  # o contador dá a volta


def eh_noite():
    inicio, fim = NOITE
    hora = datetime.datetime.now().hour
    return inicio <= hora < fim if inicio <= fim else hora >= inicio or hora < fim


def inicia_com_windows():
    if not IS_WINDOWS:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHAVE_RUN) as chave:
            winreg.QueryValueEx(chave, NOME_RUN)
        return True
    except OSError:
        return False


def definir_inicio(ativar):
    """Grava ou remove o valor no registro (só quando o usuário pede)."""
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHAVE_RUN, 0, winreg.KEY_SET_VALUE) as chave:
        if ativar:
            pythonw = Path(sys.executable).with_name("pythonw.exe")
            exe = pythonw if pythonw.exists() else Path(sys.executable)
            comando = f'"{exe}" "{Path(__file__).resolve()}"'
            winreg.SetValueEx(chave, NOME_RUN, 0, winreg.REG_SZ, comando)
        elif inicia_com_windows():
            winreg.DeleteValue(chave, NOME_RUN)


def pasta_de_trabalho():
    """Documentos/CLAUDE se existir (mesmo redirecionado ao OneDrive), senão a home."""
    candidatas = [Path.home() / "Documents"]
    if IS_WINDOWS:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows"
                                r"\CurrentVersion\Explorer\User Shell Folders") as chave:
                valor = winreg.QueryValueEx(chave, "Personal")[0]
            candidatas.insert(0, Path(winreg.ExpandEnvironmentStrings(valor)))
        except OSError:
            pass
    for documentos in candidatas:
        if (documentos / "CLAUDE").is_dir():
            return str(documentos / "CLAUDE")
    return str(Path.home())


def comando_terminal():
    """Lista de argumentos para o Claude Code, ou None se não estiver instalado."""
    if TERMINAL == "wsl":
        return ["wsl.exe", "bash", "-lic", "claude"] if shutil.which("wsl.exe") else None
    achado = shutil.which("claude")
    if not achado:
        local = Path.home() / ".local" / "bin" / "claude.exe"
        achado = str(local) if local.is_file() else None
    return [achado] if achado else None


# ---------------------------------------------------------------- aplicação
def ler_nomes():
    """(labrador, beagle); vazios se o arquivo não existir."""
    try:
        linhas = ARQUIVO_NOMES.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        linhas = []
    linhas = [l.strip()[:20] for l in linhas] + ["", ""]
    return linhas[0], linhas[1]


class Cachorra:
    """Posição e pose de uma cachorra dentro do palco (em células)."""

    def __init__(self, raca, nome, x, fase):
        self.raca, self.nome, self.x, self.fase = raca, nome, float(x), fase
        self.larg, self.alt = RACAS[raca]["tam"][0], RACAS[raca]["tam"][1] + TOPO
        self.y = 0  # altura do salto
        self.pose, self.espelhada = "pe", False
        self.item = None
        self.desenhado = None

    @property
    def centro(self):
        return self.x + self.larg / 2

    def olhar(self, direcao):
        if direcao:
            self.espelhada = direcao < 0

    def passo(self, t, ritmo=2):
        """Pose de caminhada; a 'fase' tira as duas de sincronia."""
        self.pose = f"andar{(t // ritmo + self.fase) % 4}"

    def boca(self):
        x, y = RACAS[self.raca]["boca"]
        if self.espelhada:
            x = self.larg - 1 - x
        return self.x + x, self.alt - TOPO - y + self.y


class Mascote:
    def __init__(self, root):
        self.root = root
        dpi = root.winfo_fpixels("1i")
        self.escala = dpi / 96
        self.zoom = max(2, round(3 * self.escala))
        self.zoom_letra = max(2, round(2 * self.escala))
        self.escolha = "automática"  # ou "nenhuma", ou o nome de uma fantasia
        self.duas = ()
        self.vestir()
        self.img_bola = criar_imagem(root, BOLA, self.zoom)
        self.img_z = criar_imagem(root, LETRA_Z, self.zoom)
        self.larg, self.alt = PALCO_L * self.zoom, PALCO_A * self.zoom

        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.configure(bg=TRANSPARENTE)
        try:
            root.wm_attributes("-transparentcolor", TRANSPARENTE)
        except tk.TclError:
            pass  # só existe no Windows
        self.tela = tk.Canvas(root, width=self.larg, height=self.alt, bg=TRANSPARENTE,
                              highlightthickness=0, bd=0, cursor="hand2")
        self.tela.pack()

        nome_lab, nome_bea = ler_nomes()
        self.lab = Cachorra("labrador", nome_lab, 14, 0)
        self.bea = Cachorra("beagle", nome_bea, 46, 2)
        self.duas = (self.lab, self.bea)
        for c in self.duas:  # a beagle é criada depois: fica na frente
            c.item = self.tela.create_image(0, 0, anchor="nw")
        self.bola = self.tela.create_image(0, 0, anchor="nw", image=self.img_bola, state="hidden")
        self.z = self.tela.create_image(0, 0, anchor="nw", image=self.img_z, state="hidden")
        self.placa = self.tela.create_rectangle(0, 0, 0, 0, fill="#fffaf0",
                                                outline=CORES["2"], state="hidden")
        self.placa_texto = self.tela.create_image(0, 0, state="hidden")
        self.img_nomes = {c: imagem_texto(root, [c.nome], CORES["2"], self.zoom_letra)
                          for c in self.duas if c.nome}

        self.area = area_util(root)
        self.x = self.area[2] - self.larg  # posição da janela
        self.base = 14  # onde a dupla descansa dentro do palco (0 a FOLGA)
        self.ultima_interacao = time.monotonic()
        if eh_noite():
            self.ultima_interacao -= SONO_S  # aberto de madrugada: já começam dormindo
        self.com_sono = eh_noite()
        self.marcar_cochilo()
        self.segundos = 0
        self.balao = None
        self.fechado_por_foco = 0.0
        self.arrasto = None  # (x do ponteiro, x inicial, arrastou?, balão aberto?)
        self.oculto = False
        self.sob_mouse = None
        self.espera_nome = None
        self.nome_cena, self.cena = "", None

        self.paradas = False  # opção "Ficar paradas"

        self.tela.bind("<ButtonPress-1>", self.apertou)
        self.tela.bind("<B1-Motion>", self.arrastou)
        self.tela.bind("<ButtonRelease-1>", self.soltou)
        self.tela.bind("<Button-3>", self.abrir_menu)
        self.tela.bind("<Motion>", self.passou_mouse)
        self.tela.bind("<Leave>", lambda e: self.esconder_nome())

        self.trocar_cena("descanso")
        self.posicionar()
        self.animar()
        self.vigiar()

    # ----- fantasias
    def vestir(self):
        """Redesenha as duas só quando a fantasia muda."""
        nova = {"automática": fantasia_do_dia(datetime.date.today()), "nenhuma": None}.get(
            self.escolha, self.escolha)
        if hasattr(self, "imagens") and nova == self.fantasia:
            return
        self.fantasia = nova
        self.grades = montar_grades(nova)
        antigas = getattr(self, "imagens", None)  # vivas até as novas entrarem na tela
        self.imagens = {k: criar_imagem(self.root, g, self.zoom) for k, g in self.grades.items()}
        for c in self.duas:
            c.desenhado = None
        if self.duas:
            self.desenhar()
        del antigas

    def provar_fantasia(self):
        """Passa para a próxima fantasia e mantém o menu aberto."""
        opcoes = ["automática", *FANTASIAS, "nenhuma"]
        self.escolha = opcoes[(opcoes.index(self.escolha) + 1) % len(opcoes)]
        self.vestir()
        self.abrir_menu(None, foco=2)

    # ----- posição e desenho
    def posicionar(self):
        _, _, dir_, base = self.area
        self.x = min(max(self.x, self.limite_esquerdo()), dir_ - self.larg)
        self.root.geometry(f"{self.larg}x{self.alt}+{int(self.x)}+{base - self.alt}")

    def limite_esquerdo(self):
        """Elas ficam só em cima da bandeja, da setinha até o relógio."""
        esq, _, dir_, _ = self.area
        bandeja = inicio_da_bandeja()
        if bandeja is None or not esq <= bandeja < dir_:
            return dir_ - self.larg
        return max(esq, min(bandeja, dir_ - self.larg))

    def por(self, item, x, y, altura):
        """Coloca um item com a base a 'y' células do chão."""
        self.tela.coords(item, round(x) * self.zoom, (PALCO_A - altura - round(y)) * self.zoom)

    def desenhar(self):
        for c in self.duas:
            c.x = min(max(c.x, 0), PALCO_L - c.larg)  # nunca cortadas pelo palco
            estado = (c.pose, c.espelhada, round(c.x), round(c.y))
            if estado != c.desenhado:
                c.desenhado = estado
                self.tela.itemconfigure(c.item, image=self.imagens[c.raca, c.pose, c.espelhada])
                self.por(c.item, c.x, c.y, c.alt)

    def esconder_extras(self):
        for item in (self.bola, self.z):
            self.tela.itemconfigure(item, state="hidden")
        for c in self.duas:
            c.y = 0

    # ----- cenas: cada uma é um gerador que avança um quadro por 'yield'
    def trocar_cena(self, nome):
        self.esconder_extras()
        self.nome_cena = nome
        self.cena = getattr(self, "cena_" + nome)()

    def proxima_cena(self):
        nomes, pesos = ["descanso", "passeio", "brincadeira", "bolinha"], [60, 20, 12, 8]
        if self.paradas:
            pesos[1] = 0  # só cenas que não deslocam a janela
        if self.nome_cena != "descanso":  # sempre uma pausa entre as agitadas
            return self.trocar_cena("descanso")
        if time.monotonic() >= self.hora_do_cochilo:
            return self.trocar_cena("cochilo")
        self.trocar_cena(random.choices(nomes, pesos)[0])

    def pausa(self, quadros, pose):
        """Fica na pose, piscando e abanando o rabo de vez em quando."""
        pisca, abana = {c: 0 for c in self.duas}, {c: 0 for c in self.duas}
        for t in range(quadros):
            for c in self.duas:
                if random.random() < 0.025:
                    pisca[c] = 2
                if random.random() < 0.012:
                    abana[c] = random.randint(12, 24)
                sufixo = ""
                if abana[c] > 0 and (t // 2) % 2:
                    sufixo = "_abana"
                if pisca[c] > 0:
                    sufixo = "_pisca"
                pisca[c] -= 1
                abana[c] -= 1
                if pose == "pe":
                    c.pose = {"": "pe", "_abana": "abana", "_pisca": "pisca"}[sufixo]
                else:
                    c.pose = pose + sufixo
            yield

    def ir_para(self, alvo_lab, alvo_bea, vel=PASSEIO):
        """Anda dentro do palco até as posições pedidas."""
        alvos = ((self.lab, alvo_lab), (self.bea, alvo_bea))
        t = 0
        while any(c.x != a for c, a in alvos):
            for c, a in alvos:
                if c.x == a:
                    c.pose = "pe"
                    continue
                c.olhar(1 if a > c.x else -1)
                c.x = min(c.x + vel, a) if a > c.x else max(c.x - vel, a)
                c.passo(t, 2 if vel <= 1 else 1)
            t += 1
            yield

    def frente_a_frente(self):
        esquerda, direita = sorted(self.duas, key=lambda c: c.centro)
        esquerda.olhar(1)
        direita.olhar(-1)

    def cena_descanso(self):
        pose = random.choice(["pe", "senta", "senta", "deita", "deita"])
        # como na foto: labrador à esquerda, beagle à direita, cabeças próximas
        yield from self.ir_para(self.base, self.base + 32)
        self.lab.olhar(1)
        self.bea.olhar(-1)
        yield from self.pausa(random.randint(70, 140), pose)

    def cena_passeio(self):
        dir_, esq = self.area[2], self.limite_esquerdo()
        if dir_ - self.larg - esq < 120 * self.escala:  # sem espaço para mover a janela
            yield from self.passeio_no_palco()
            return
        folga_esq, folga_dir = self.x - esq, dir_ - self.larg - self.x
        direcao = random.choice((-1, 1))
        if min(folga_esq, folga_dir) < 150 * self.escala:  # perto da borda: vai para o outro lado
            direcao = 1 if folga_dir > folga_esq else -1
        frente, atras = random.choice([(64, 20), (44, 14)])
        lider, outra = random.sample(self.duas, 2)
        x = {lider: frente, outra: atras} if direcao > 0 else {
            lider: PALCO_L - frente - lider.larg, outra: PALCO_L - atras - outra.larg}
        yield from self.ir_para(x[self.lab], x[self.bea])
        for c in self.duas:
            c.olhar(direcao)
        for t in range(random.randint(40, 90)):
            novo = self.x + direcao * PASSEIO * self.zoom
            if not esq <= novo <= dir_ - self.larg:
                break
            self.x = novo
            self.posicionar()
            for c in self.duas:
                c.passo(t)
            yield
        yield from self.pausa(15, "pe")

    def passeio_no_palco(self):
        """Passeio curto, de um lado para o outro da bandeja."""
        for _ in range(random.randint(1, 2)):
            opcoes = [b for b in range(FOLGA + 1) if abs(b - self.base) >= 12]
            self.base = random.choice(opcoes)
            yield from self.ir_para(self.base, self.base + 32)
            yield from self.pausa(random.randint(10, 25), "pe")

    def cena_brincadeira(self):
        a, b = sorted(self.duas, key=lambda c: c.centro)  # a = a que está à esquerda
        x = {a: 16, b: 54}
        yield from self.ir_para(x[self.lab], x[self.bea], 1.2)
        self.frente_a_frente()
        for t in range(12):  # reverência: "vamos brincar?"
            for c in self.duas:
                c.pose = "reverencia_abana" if t // 2 % 2 else "reverencia"
            yield
        arco = [1, 3, 5, 6, 5, 3, 1, 0]
        for pulo in range(3):  # saltinhos alternados
            quem, outra = (a, b) if pulo % 2 == 0 else (b, a)
            outra.pose = "reverencia"
            for altura in arco:
                quem.pose, quem.y = ("salto" if altura else "pe"), altura
                yield
        # perseguição: uma corre para o outro lado, a outra vai atrás, e trocam de lugar
        foge, pega = random.sample((a, b), 2)
        sentido = 1 if foge is a else -1
        ida = PALCO_L - foge.larg if sentido > 0 else 0
        for t in range(34):
            foge.olhar(sentido)
            foge.x = max(min(foge.x + 2.4 * sentido, max(ida, 0)), 0)
            foge.passo(t, 1)
            if t > 6:
                destino = x[a] if foge is a else x[b]  # o lugar que a outra deixou
                pega.olhar(1 if destino > pega.x else -1)
                pega.x += max(-2.0, min(2.0, destino - pega.x))
                pega.passo(t, 1)
            else:
                pega.pose = "salto" if t // 3 % 2 else "pe"
            yield
        novo = {pega: x[foge], foge: x[pega]}
        yield from self.ir_para(novo[self.lab], novo[self.bea], 1.4)
        self.frente_a_frente()
        yield from self.pausa(14, "senta")

    def cena_bolinha(self):
        yield from self.ir_para(4, 68, 1.2)
        self.lab.olhar(1)
        self.bea.olhar(-1)
        sentido = random.choice((-1, 1))
        bx, altura, vy = 50.0, 30.0, 0.0
        parar = 50 + sentido * random.randint(4, 12)
        self.tela.itemconfigure(self.bola, state="normal")
        quicando = True
        t = 0
        while quicando:  # quica até parar; as duas vão atrás
            vy -= 1.1
            altura += vy
            if altura <= 0:
                altura, vy = 0, -vy * 0.68
                quicando = vy > 2
            bx += (parar - bx) * 0.08
            self.por(self.bola, bx, altura, len(BOLA))
            if t > 8:
                for c, lado in ((self.lab, -1), (self.bea, 1)):
                    alvo = bx + 2 + lado * 8 - c.centro
                    c.olhar(-lado)
                    if abs(alvo) > 1:
                        c.x += max(-1.2, min(1.2, alvo))
                        c.passo(t, 1)
                    else:
                        c.pose = "salto" if c.y else "pe"
            t += 1
            yield
        quem, outra = random.sample(self.duas, 2)
        # uma alcança a bola: escolhe o lado de chegada antes de andar, para não ficar virando
        boca = RACAS[quem.raca]["boca"][0]
        lado = 1 if bx > quem.centro else -1
        alvo = bx + 2 - (boca if lado > 0 else quem.larg - 1 - boca)
        if not 0 <= alvo <= PALCO_L - quem.larg:  # não cabe no palco: chega pelo outro lado
            lado = -lado
            alvo = bx + 2 - (boca if lado > 0 else quem.larg - 1 - boca)
        alvo = min(max(alvo, 0), PALCO_L - quem.larg)
        outra.pose = "pe"
        while quem.x != alvo:
            quem.olhar(1 if alvo > quem.x else -1)
            quem.x = min(quem.x + 1.4, alvo) if alvo > quem.x else max(quem.x - 1.4, alvo)
            quem.passo(t, 1)
            t += 1
            yield
        quem.olhar(lado)
        outra.pose = "senta"
        for t in range(36):  # com a bola na boca, abanando o rabo
            quem.pose = "abana" if t // 2 % 2 else "pe"
            x, y = quem.boca()
            self.por(self.bola, x - 2, y - 3, len(BOLA))
            yield
        self.tela.itemconfigure(self.bola, state="hidden")

    def marcar_cochilo(self):
        self.hora_do_cochilo = time.monotonic() + random.uniform(*ENTRE_COCHILOS_S)

    def cena_cochilo(self):
        """Sono curto de dia: acordam sozinhas."""
        acordar = time.monotonic() + random.uniform(*COCHILO_S)
        for _ in self.cena_dormir():
            if time.monotonic() >= acordar:
                break
            yield
        self.marcar_cochilo()
        self.esconder_extras()
        self.lab.pose = self.bea.pose = "deita"
        yield from self.pausa(25, "deita")

    def cena_dormir(self):
        if self.lab.pose != "dorme":  # se já cochilavam, só continuam
            yield from self.ir_para(self.base, self.base + 32)
            self.lab.olhar(1)
            self.bea.olhar(-1)
            self.lab.pose = self.bea.pose = "deita"
            for _ in range(15):
                yield
        self.lab.pose = self.bea.pose = "dorme"  # encostadas
        self.tela.itemconfigure(self.z, state="normal")
        t = 0
        while True:  # quem acorda é o clique, o "animar" ou o fim do cochilo
            sobe = t // 4 % 8
            self.por(self.z, self.base + 34 + sobe // 2, (23 if self.fantasia else 14) + sobe, len(LETRA_Z))
            t += 1
            yield

    def cena_atencao(self):
        """Balão aberto: sentam viradas uma para a outra e abanam o rabo."""
        esquerda, direita = sorted(self.duas, key=lambda c: c.centro)
        if direita.centro - esquerda.centro < 22:  # muito juntas: abrem espaço
            x = {esquerda: 18, direita: 56}
            yield from self.ir_para(x[self.lab], x[self.bea], 2.0)
        self.frente_a_frente()
        t = 0
        while True:
            for c in self.duas:
                c.pose = "senta_abana" if (t // 2 + c.fase // 2) % 2 else "senta"
            t += 1
            yield

    def brincar_agora(self):
        self.fechar_balao()
        self.ultima_interacao = time.monotonic()
        self.trocar_cena(random.choice(["brincadeira", "bolinha"]))

    def animar(self):
        self.root.after(QUADRO_MS, self.animar)
        if self.oculto or self.arrasto:
            return
        if self.com_sono and not self.balao and self.nome_cena != "dormir":
            self.trocar_cena("dormir")
        elif self.nome_cena == "dormir" and not self.com_sono:  # amanheceu ou você voltou
            self.marcar_cochilo()
            self.trocar_cena("descanso")
        elif self.paradas and self.nome_cena == "passeio":
            self.trocar_cena("descanso")
        try:
            next(self.cena)
        except StopIteration:
            self.proxima_cena()
        self.desenhar()

    def sentir_sono(self):
        """Dormem à noite e quando ninguém está usando o PC."""
        sem_clique = time.monotonic() - self.ultima_interacao
        self.com_sono = segundos_ocioso() >= OCIOSO_S or (eh_noite() and sem_clique >= SONO_S)

    def vigiar(self):
        """A cada segundo: tela cheia; a cada 3 s: área útil e sempre-no-topo."""
        self.root.after(1000, self.vigiar)
        cheia = tela_cheia()
        if cheia != self.oculto:
            self.oculto = cheia
            if cheia:
                self.fechar_balao()
                self.root.withdraw()
            else:
                self.root.deiconify()
                self.root.attributes("-topmost", True)
        self.sentir_sono()
        self.segundos += 1
        if self.segundos % 60 == 0:  # virou o dia?
            self.vestir()
        if not cheia and self.segundos % 3 == 0:
            self.area = area_util(self.root)
            self.posicionar()
            self.root.attributes("-topmost", True)
            if self.balao:
                self.balao.lift()

    # ----- nomes ao passar o mouse
    def cachorra_em(self, px, py):
        """Qual cachorra tem um pixel pintado neste ponto do palco."""
        for c in (self.bea, self.lab):  # a da frente primeiro
            x = px // self.zoom - round(c.x)
            y = py // self.zoom - (PALCO_A - c.alt - round(c.y))
            if 0 <= x < c.larg and 0 <= y < c.alt:
                if self.grades[c.raca, c.pose, c.espelhada][y][x] != ".":
                    return c
        return None

    def passou_mouse(self, ev):
        c = self.cachorra_em(ev.x, ev.y)
        if c is self.sob_mouse:
            return
        self.esconder_nome()
        self.sob_mouse = c
        if c and c.nome:
            self.espera_nome = self.root.after(600, self.mostrar_nome, c)

    def mostrar_nome(self, c):
        x = c.centro * self.zoom
        y = TEXTO_A * self.zoom_letra // 2 + 2
        self.tela.coords(self.placa_texto, x, y)
        self.tela.itemconfigure(self.placa_texto, image=self.img_nomes[c], state="normal")
        x0, y0, x1, y1 = self.tela.bbox(self.placa_texto)
        folga = round(4 * self.escala)
        self.tela.coords(self.placa, x0 - folga, y0 - 1, x1 + folga, y1 + 1)
        self.tela.itemconfigure(self.placa, state="normal")

    def esconder_nome(self):
        if self.espera_nome:
            self.root.after_cancel(self.espera_nome)
        self.espera_nome = self.sob_mouse = None
        for item in (self.placa, self.placa_texto):
            self.tela.itemconfigure(item, state="hidden")

    # ----- mouse
    def apertou(self, ev):
        self.ultima_interacao = time.monotonic()
        self.esconder_nome()
        # o FocusOut pode fechar o balão antes deste clique chegar
        aberto = bool(self.balao) or time.monotonic() - self.fechado_por_foco < 0.3
        self.arrasto = (ev.x_root, self.x, False, aberto)
        self.x_antes = [c.x for c in self.duas]
        self.com_sono = False
        if self.nome_cena in ("dormir", "cochilo"):
            self.marcar_cochilo()
            self.trocar_cena("descanso")

    def arrastou(self, ev):
        if not self.arrasto:
            return
        inicio, x0, moveu, aberto = self.arrasto
        if moveu or abs(ev.x_root - inicio) >= 5:
            self.fechar_balao()
            self.arrasto = (inicio, x0, True, aberto)
            querido = self.x = x0 + ev.x_root - inicio
            self.posicionar()
            # o que a janela não andou, elas andam dentro do palco
            resto = (querido - self.x) / self.zoom
            menor = min(self.x_antes)
            maior = max(x + c.larg for x, c in zip(self.x_antes, self.duas))
            resto = min(max(resto, -menor), PALCO_L - maior)
            for x, c in zip(self.x_antes, self.duas):
                c.x = x + resto
            self.base = min(max(round(self.lab.x), 0), FOLGA)
            self.desenhar()

    def soltou(self, _ev):
        if not self.arrasto:
            return
        _, _, moveu, estava_aberto = self.arrasto
        self.arrasto = None
        self.ultima_interacao = time.monotonic()
        if not moveu:
            if estava_aberto:
                self.fechar_balao()
                self.fechado_por_foco = 0.0
            else:
                self.abrir_balao()

    def abrir_menu(self, _ev, foco=0):
        """Menu do botão direito, no mesmo estilo do balão."""
        self.ultima_interacao = time.monotonic()
        self.esconder_nome()
        self.nova_janela()
        itens = [("Ficar paradas", self.alternar_paradas, self.paradas),
                 ("Brincar agora", self.brincar_agora, "vazio"),
                 (f"Fantasia: {self.escolha}", self.provar_fantasia, "vazio"),
                 ("Iniciar com o Windows", self.alternar_inicio, inicia_com_windows()),
                 ("Sair", self.root.destroy, "vazio")]
        larg = max(pixels_texto(texto)[1] for texto in ("Iniciar com o Windows", "Fantasia: Dia dos Namorados")) + 26
        for texto, acao, marca in itens:
            self.botoes.append(BotaoPixel(self.quadro, texto, acao, larg, self.zoom_letra, marca))
            self.botoes[-1].pack(pady=self.zoom_letra)
        self.mostrar_janela(foco)

    def alternar_paradas(self):
        self.paradas = not self.paradas
        self.fechar_balao()

    def alternar_inicio(self):
        try:
            definir_inicio(not inicia_com_windows())
        except (OSError, NameError):  # NameError: fora do Windows
            self.avisar("Não consegui alterar a inicialização do Windows.")
        else:
            self.fechar_balao()

    # ----- balão
    def nova_janela(self):
        """Moldura vazia em pixel art, com os cantos recortados."""
        self.fechar_balao()
        z, fundo, borda = self.zoom_letra, "#fffaf0", CORES["2"]
        self.balao = b = tk.Toplevel(self.root, bg=borda)
        b.withdraw()
        b.overrideredirect(True)
        b.attributes("-topmost", True)
        try:
            b.wm_attributes("-transparentcolor", TRANSPARENTE)
        except tk.TclError:
            pass  # só existe no Windows
        self.quadro = tk.Frame(b, bg=fundo, padx=7 * z, pady=6 * z)
        self.quadro.pack(padx=z, pady=z)
        for x in (0, 1):
            for y in (0, 1):
                tk.Frame(b, bg=TRANSPARENTE, width=z, height=z).place(
                    relx=x, rely=y, anchor=("n" if y == 0 else "s") + ("w" if x == 0 else "e"))
        self.botoes, self.aviso, self.instalar = [], None, None
        b.bind("<Escape>", lambda e: self.fechar_balao())
        b.bind("<FocusOut>", lambda e: self.root.after(80, self.conferir_foco))
        for tecla, delta in (("Left", -1), ("Up", -1), ("Right", 1), ("Down", 1)):
            b.bind(f"<{tecla}>", lambda e, d=delta: self.andar_foco(d))

    def mostrar_janela(self, foco=0):
        self.trocar_cena("atencao")
        self.posicionar_balao()
        self.balao.deiconify()
        self.balao.lift()
        self.botoes[foco].focus_force()

    def texto(self, linhas, cor, negrito=False):
        """Label com texto em pixel art (a imagem fica guardada no próprio label)."""
        img = imagem_texto(self.root, linhas, cor, self.zoom_letra, negrito)
        label = tk.Label(self.quadro, image=img, bg=self.quadro["bg"], bd=0)
        label.imagem = img
        return label

    def abrir_balao(self):
        self.nova_janela()
        z = self.zoom_letra
        self.texto(["Abrir o Claude onde?"], CORES["2"], negrito=True).pack(pady=(0, 3 * z))
        linha = tk.Frame(self.quadro, bg=self.quadro["bg"])
        linha.pack()
        for texto, acao in (("App", self.abrir_app), ("Navegador", self.abrir_navegador),
                            ("Terminal", self.abrir_terminal)):
            self.botoes.append(BotaoPixel(linha, texto, acao, 62, z))
            self.botoes[-1].pack(side="left", padx=2 * z)
        self.mostrar_janela()

    def andar_foco(self, delta):
        todos = self.botoes + ([self.instalar] if self.instalar else [])
        atual = self.balao.focus_get()
        i = todos.index(atual) if atual in todos else 0
        todos[(i + delta) % len(todos)].focus_set()

    def posicionar_balao(self):
        b = self.balao
        b.update_idletasks()
        w, h = b.winfo_reqwidth(), b.winfo_reqheight()
        esq, topo, dir_, base = self.area
        meio = self.x + sum(c.centro for c in self.duas) / 2 * self.zoom  # entre as duas
        x = min(max(int(meio - w / 2), esq + 4), dir_ - w - 4)
        y = max(base - (32 + (TOPO if self.fantasia else 0)) * self.zoom - h - 6, topo + 4)
        b.geometry(f"{w}x{h}+{x}+{y}")

    def conferir_foco(self):
        if not self.balao:
            return
        try:
            foco = self.root.focus_get()
        except KeyError:  # foco num widget interno do Tk (ex.: menu)
            foco = None
        if foco is None or foco.winfo_toplevel() != self.balao:
            self.fechar_balao()
            self.fechado_por_foco = time.monotonic()

    def fechar_balao(self):
        if self.balao:
            self.balao.destroy()
            self.balao = None
            self.ultima_interacao = time.monotonic()
            self.trocar_cena("descanso")

    def avisar(self, texto, com_instalar=False):
        """Mostra uma mensagem de erro dentro do próprio balão."""
        if not self.balao:
            return
        z = self.zoom_letra
        if self.aviso:
            self.aviso.destroy()
        self.aviso = self.texto(quebrar_linhas(texto, 170), "#9b1c1c")
        self.aviso.pack(pady=(3 * z, 0))
        if com_instalar and not self.instalar:
            self.instalar = BotaoPixel(self.quadro, "Como instalar",
                                       lambda: self.abrir_url(URL_INSTALAR), 86, z)
            self.instalar.pack(pady=(3 * z, 0))
        self.posicionar_balao()

    # ----- ações
    def abrir_app(self):
        try:
            os.startfile("claude://")
        except (OSError, AttributeError):  # AttributeError: fora do Windows
            self.avisar("Não encontrei o app do Claude neste PC.")
        else:
            self.fechar_balao()

    def abrir_url(self, url):
        if webbrowser.open(url):
            self.fechar_balao()
        else:
            self.avisar("Não consegui abrir o navegador.")

    def abrir_navegador(self):
        self.abrir_url(URL_WEB)

    def abrir_terminal(self):
        comando = comando_terminal()
        if not comando:
            if TERMINAL == "wsl":
                self.avisar("O WSL não está instalado neste PC.")
            else:
                self.avisar("O Claude Code não está instalado no Windows.", com_instalar=True)
            return
        pasta = pasta_de_trabalho()
        wt = shutil.which("wt")
        try:
            if wt:
                subprocess.Popen([wt, "-d", pasta, "cmd", "/k", *comando])
            else:
                subprocess.Popen(["cmd", "/k", *comando], cwd=pasta,
                                 creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
        except OSError:
            self.avisar("Não consegui abrir o terminal.")
        else:
            self.fechar_balao()


def main():
    if not instancia_unica():
        return
    ativar_dpi()  # antes de criar a janela do Tk
    root = tk.Tk()
    Mascote(root)
    root.mainloop()


if __name__ == "__main__":
    main()
