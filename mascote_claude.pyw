"""Mascote de mesa em pixel art, sobre a barra de tarefas: Mila e Leia, Capivara, Onça,
Carcará, Jabuticaba, Crimpinho,
Clickzinho, Cafezinho ou Servidorzinho.

Clique esquerdo no mascote: balão com "App", "Navegador" e "Terminal". Arraste para mover.
Clique direito: menu (ficar no lugar, brincar agora, fantasia, mascote, iniciar com o Windows, sair).
Só usa a biblioteca padrão. Requer Python 3.10+ (Windows 10/11).
"""
import ctypes
import datetime
import itertools
import math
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
ARQUIVO_MASCOTE = Path(__file__).resolve().with_name("mascote.txt")  # último mascote escolhido
TERMINAL = "windows"  # onde o Claude Code está instalado: "windows" ou "wsl"
URL_WEB = "https://claude.ai/new"
URL_INSTALAR = "https://code.claude.com/docs/en/setup"
CHAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
NOME_RUN = "MascoteClaude"
QUADRO_MS = 90
TAMANHOS = ("pequeno", "médio", "grande")  # do mascote na tela
NOITE = (0, 8)  # das 00h às 8h o mascote só dorme
SONO_S = 180  # à noite, segundos até voltar a dormir depois de um clique
OCIOSO_S = 600  # segundos sem mouse e teclado no PC até dormir
COCHILO_S = (60, 180)  # duração de um cochilo de dia
ENTRE_COCHILOS_S = (1200, 2400)  # tempo acordado entre os cochilos
PALCO_L, PALCO_A = 104, 58  # tamanho do palco, em células do desenho
TOPO = 7  # linhas livres acima da cabeça, para os chapéus
FOLGA = 36  # quanto a dupla, junta, pode se deslocar dentro do palco
# (com um personagem só, a folga depende da largura dele)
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
        x = 0
        for ch, grupo in itertools.groupby(linha):  # pinta trechos da mesma cor de uma vez
            fim = x + sum(1 for _ in grupo)
            if ch != ".":
                img.put(CORES[ch], to=(x, y, fim, y + 1))
            x = fim
    return img.zoom(zoom)


# ---------------------------------------------------------------- capivara
CORES.update({
    "5": "#4a3020", "m": "#96683e", "h": "#b28252", "s": "#744e30", "e": "#5c3e2a", "x": "#1c1412",
    "6": "#faf5eb", "c": "#624638", "f": "#7c5638", "v": "#d97a7a",  # pelo e focinho
    "J": "#b4713d", "j": "#83502b", "i": "#8d93a0", "U": "#8fd0e6", "D": "#d6f2fa", "X": "#c9dbe6",
    "M": "#74bd43", "I": "#46872c",  # tina, água e capim
    "Z": "#f2c12e", "@": "#ffe680", "7": "#6b4a14",  # passarinho
})


def _chapeu(fantasia, cx, topo):
    """A fantasia centralizada na coluna 'cx', encostada no alto da cabeça (linha 'topo')."""
    meio, desenho = FANTASIAS[fantasia]
    return _parte(desenho, (cx - meio, topo + 2 - len(desenho)))


# Partes da capivara (desenho em pixel art): (x, y, linhas) em relação ao ponto de encaixe
CAPI = {
    "cabeca": (-1, 0, _g(""".....5555555........... ....5hhhhhhh555........ ..55mmhhhhhhhhh555..... .5mmmmmmmmmmhhmhhh55...
        .5mmmmmmmx6mmmhhhmhh55. .5mmmmmmmxxmmmmmmfhmmm5 .5mmmmmmmmmmmmmmmffxxf5 5mmmmmmmmmmmmmmmmfffff5
        5mmmmmmmmmmmmmmmmfffff5 5mmmmmmmmmmmmmmmmfffff5 .5mmmmmmmmmmmmmmffffff5 ..5mmmmmmmmmmmmmffffff5
        ..5mmmmmmmmmmmm555555f5 ...5mmmmmmmmmmmmfffff5. ....55555ssssssssssf5.. .........55555555555...""")),
    "cabeca_fechada": (-1, 0, _g(""".....5555555........... ....5hhhhhhh555........ ..55mmhhhhhhhhh555..... .5mmmmmmmmmmhhmhhh55...
        .5mmmmmmmmmmmmhhhmhh55. .5mmmmmmmxxxmmmmmfhmmm5 .5mmmmmmmmmmmmmmmffxxf5 5mmmmmmmmmmmmmmmmfffff5
        5mmmmmmmmmmmmmmmmfffff5 5mmmmmmmmmmmmmmmmfffff5 .5mmmmmmmmmmmmmmffffff5 ..5mmmmmmmmmmmmmffffff5
        ..5mmmmmmmmmmmm555555f5 ...5mmmmmmmmmmmmfffff5. ....55555ssssssssssf5.. .........55555555555...""")),
    "boceja1": (-1, 0, _g(""".....5555555........... ....5hhhhhhh555........ ..55mmhhhhhhhhh555..... .5mmmmmmmmmmhhmhhh55...
        .5mmmmmmmmmmmmhhhmhh55. .5mmmmmmmxxxmmmmmfhmmm5 .5mmmmmmmmmmmmmmmffxxf5 5mmmmmmmmmmmmmmmmfffff5
        5mmmmmmmmmmmmmmmmfffff5 5mmmmmmmmmmmmmmmmfffff5 .5mmmmmmmmmmmmmmfffffx5 ..5mmmmmmmmmmmmmfxxxxx5
        ..5mmmmmmmmmmxxxxxxxxf5 ...5mmmmmmmmmmmxxxxxx5. ....55555ssmmmmmvvvvx5. .........55mmmmmmmmm5..
        ...........5mssssssm5.. ............55555555...""")),
    "boceja2": (-1, 0, _g(""".....5555555........... ....5hhhhhhh555........ ..55mmhhhhhhhhh555..... .5mmmmmmmmmmhhmhhh55...
        .5mmmmmmmmmmmmhhhmhh55. .5mmmmmmmxxxmmmmmfhmmm5 .5mmmmmmmmmmmmmmmffxxf5 5mmmmmmmmmmmmmmmmfffff5
        5mmmmmmmmmmmmmmmmfffff5 5mmmmmmmmmmmmmmmmfffff5 .5mmmmmmmmmmmmmmfffffx5 ..5mmmmmmmmmmmmmfxxxxx5
        ..5mmmmmmmmmmxxxxxxxxx5 ...5mmmmmmmmmmxxxxxxx5. ....55555smmmmmxxxxxx5. .........55mmmmxxxxxx5.
        ..........5mmmmmvvvvx5. ...........5mmmmmmmm5.. ...........5mssssssm5.. ............55555555...""")),
    "orelha": (1, -2, _g("""..55. .5ss5 5scs5 5sss5 .555.""")),
    "perna_longe": (-1, 26, _g(""".555.. 5eee5. 5eee5. 5eee5. 5eee5. 5eee5. 5eee5. 5eeee5 .5555.""")),
    "corpo": (1, 8, _g(""".........5555555.................... .......55mmmmmmm5555555555..........
        .....55mhhhhhhhhhhhhhhhhhm555....... ....5mhhhhhhhhhhhhhhhhhhhhhhm5......
        ...5mmmmmmmmmmmmmmmmmmmmmmmmmm55.... ..5mmmmmmmmmmmmmmmmmmmmmmmmmmmmm5...
        .5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5.. .5mmmmmmmmmmmmmmmmssmmmmmmmmmmmmm5..
        .5mmmmmmssmmmmmmmmmmmmmmmmmmmmmmmm5. 5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5
        5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5 5mmmmmmmmmmmmssmmmmmmmmmmmmmmmmmmmm5
        5mmmmssmmmmmmmmmmmmmmmmssmmmmmmmmmm5 5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5
        .5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5 .5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5.
        .5mmmmmmmmmmssmmmmmmssmmmmmmmmmmm5.. ..5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5..
        ...5mmmmmmmmmmmmmmmmmmmmmmmmmmmm5... ....5mmsssssssssssssssssssssss55....
        .....55mmsssssssssssssssssssm5...... .......55mmmmmmm55mmmmmmmm555.......
        .........5555555..55555555..........""")),
    "perna": (-1, 25, _g("""mmmmmm. 5mmmm5. 5mmmm5. 5mmmm5. 5mmmm5. 5mmmm5. 5eeee5. 5eeee5. 5eeeee5 .55555.""")),
    "deitado": (1, 15, _g("""...........5555555................... ........555mmmmmmm55555555...........
        ......55mhhhhhhhhhhhhhhhhh555........ .....5mhhhhhhhhhhhhhhhhhhhhhh55......
        ....5mmmmmmmmmmmmmmmmmmmmmmmmmm5..... ...5mmmmmmmmmmmmmmmmmmmmmmmmmmmm5....
        ..5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5... .5mmmmmmmmmmmmmmmmmmmssmmmmmmmmmmm5..
        .5mmmmmmsssssmmmmmmmmmmmmmmmmmmmmm5.. .5mmmmmsmmmmmsmmmmmmmmmmmmmmmmmmmmm5.
        5mmmmmsmmmmmmmsmmmmmmmmmmmmmmmmmmmm5. 5mmmmsmmmmmmmmmssmmmmmmmmmmmmmmmmmmm5
        5mmmmsmmmmmmmmmsmmmmmmmmmmssmmmmmmmm5 5mmmsmssmmmmmmmmsmmmmmmmmmmmmmmmmmmm5
        5mmmsmmmmmmmmmmmsmmmmmmmmmmmmmmmmmmm5 .5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5
        .5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5 .5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5.
        ..5sssssssssssssssssssssssssssssssm5. ...55555555555555555555555555555555..""")),
    "deitado_inspira": (1, 14, _g("""...........5555555................... ........555mmmmmmm55555555...........
        ......55mhhhhhhhhhhhhhhhhh555........ .....5mhhhhhhhhhhhhhhhhhhhhhh5.......
        ....5mmmmmmmmmmmmmmmmmmmmmmmmm55..... ...5mmmmmmmmmmmmmmmmmmmmmmmmmmmm5....
        ..5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5... ..5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5..
        .5mmmmmmmmmmmmmmmmmmmssmmmmmmmmmmm5.. .5mmmmmmsssssmmmmmmmmmmmmmmmmmmmmmm5.
        5mmmmmmsmmmmmsmmmmmmmmmmmmmmmmmmmmm5. 5mmmmmsmmmmmmmsmmmmmmmmmmmmmmmmmmmmm5
        5mmmmsmmmmmmmmmssmmmmmmmmmmmmmmmmmmm5 5mmmmsmmmmmmmmmsmmmmmmmmmmssmmmmmmmm5
        5mmmsmssmmmmmmmmsmmmmmmmmmmmmmmmmmmm5 5mmmsmmmmmmmmmmmsmmmmmmmmmmmmmmmmmmm5
        .5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5 .5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5
        ..5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5. ..5sssssssssssssssssssssssssssssssm5.
        ...55555555555555555555555555555555..""")),
    "pata_deitada": (32, 31, _g(""".55555555. 5eeeeeeee5 5eeeeeeee5 .55555555.""")),
    "sentado": (2, 8, _g(""".......................555555555...... .....................55hhmmmmmmm5.....
        ...................55hhmhmmmmmmmm5.... .................55hhmhhmmmmmmmmm5....
        ................5hhmhhmmmmmmmmmmmm5... ..............55hmhhmmmmmmmmmmmmmmm5..
        .............5hhmhmmmmmmmmmmmmmmmmm5.. ............5hmhhmmmmmmmmmmmmmmmmmmm5.
        ..........55hmhmmmmmmmmmmmmmmmmmmmmm5. .........5hhmhmmmmmmmmmmmmmmmmmmmmmm5.
        ........5hmhhmmmmmssmmmmmmmmmmmmmmmm5. .......5hmhmmmmmmmmmmmmmmmmmmmmmmmmmm5
        ......5mmhmmmmmmmmmmmmmmmmmmmmmmmmmmm5 .....5mmmmmmssmmmmmmmmmmmmmmmmmmmmmmm5
        .....5mmmmmmmmmmmmmmmmmmmmmmssmmmmmmm5 ....5mmmmmmmmmmmmmmmmmmssmmmmmmmmmmm5.
        ...5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5. ..5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5.
        ..5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5.. .5mmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmm5..
        .5mmmmmmmmmmmmmmmmmmssmmmmmmmmmmm55... 5mmmmmmmmmmmmmmmmmmmmmsssssssmmm5.....
        .5mmmmmmmmmmmmmmssssssmmmmmmmm55...... ..5mmmmmmmmmmmmmmmmmmmmmm55555........
        ..5mmmmmmmmmmmmmmmmm55555............. ...5mmmmmmmmmmm55555..................
        ....55555555555.......................""")),
    "coxa": (2, 20, _g("""......5555555...... ....55mmmmmmm55.... ...5mhhhhhhhhmm5... ..5mmmmmmmmmmmmm5.. .5mmmmmmmmmmmmmmm5.
        .5mmmmmmmmmmmmmmm5. 5mmmmmmmmmssmmmmmm5 5mmmmmmmmmmmmmmmmm5 5mmmmssmmmmmmmmmmm5 5mmmmmmmmmmmmmmmmm5
        .5mmmmmmmmmmmmmmm5. .5mmmmmmmmmmmmmmm5. ..5mmmmmmmmmmmmm5.. ...5mmmmmmmmmmm5... ....55555555555....""")),
    "pe_tras": (12, 31, _g(""".55555555555. 5eeeeeeeeeee5 5eeeeeeeeeee5 .55555555555.""")),
    "perna_sentada": (-1, 23, _g("""5mmmm5. 5mmmm5. 5mmmm5. 5mmmm5. 5mmmm5. 5mmmm5. 5mmmm5. 5mmmm5. 5eeee5. 5eeee5. 5eeeee5 .55555.""")),
    "perna_sentada_longe": (-1, 23, _g("""5eeee5. 5eeee5. 5eeee5. 5eeee5. 5eeee5. 5eeee5. 5eeee5. 5eeee5. 5eeee5. 5eeee5. 5eeeee5 .55555.""")),
    "tina0": (0, 22, _g("""............5555555555555555555555555555............ ....55555555UUUUUUUUUUUUUUUUUUUUUUUUUUUU55555555....
        .555UUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUU555. 5UUUUDDDUUUUUUDDDUUUUUUDDDUUUUUUDDDUUUUUUDDDUUUUUUU5
        5JUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUJ5 5JJJUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUJJJ5
        .5JJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJ5. .5JJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJ5.
        ..5JJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJ5.. ..5iiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiii5..
        ..5JJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJ5.. ...5JJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJ5...
        ...5JJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJ5... ....55555555555555555555555555555555555555555555....""")),
    "tina1": (0, 22, _g("""............5555555555555555555555555555............ ....55555555UUUUUUUUUUUUUUUUUUUUUUUUUUUU55555555....
        .555UUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUU555. 5UUUUUUDDDUUUUUUDDDUUUUUUDDDUUUUUUDDDUUUUUUDDDUUUUU5
        5JUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUJ5 5JJJUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUJJJ5
        .5JJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJ5. .5JJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJ5.
        ..5JJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJ5.. ..5iiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiii5..
        ..5JJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJ5.. ...5JJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJ5...
        ...5JJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJ5... ....55555555555555555555555555555555555555555555....""")),
    "tina2": (0, 22, _g("""............5555555555555555555555555555............ ....55555555UUUUUUUUUUUUUUUUUUUUUUUUUUUU55555555....
        .555UUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUU555. 5UUUUUUUUDDDUUUUUUDDDUUUUUUDDDUUUUUUDDDUUUUUUDDDUUU5
        5JUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUJ5 5JJJUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUUJJJ5
        .5JJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJJ5. .5JJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJ5.
        ..5JJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJ5.. ..5iiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiii5..
        ..5JJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJ5.. ...5JJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJ5...
        ...5JJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJJJJjJJJ5... ....55555555555555555555555555555555555555555555....""")),
    "capim0": (0, 1, _g("""......MM.. ..MM...M.. ...M...M.. ...MMM.M.. ...M.M.MMM MM.M.M.M.M .M.M.M.M.M .M.M.M.M.M .IIIIIIIII""")),
    "capim1": (1, 3, _g("""....MM... ..MM.M... ...M.M... ...M.MMM. MM.M.M.M. .M.M.M.M. IIIIIIIII""")),
    "capim2": (1, 5, _g("""....MM... .....M... .MM..MMM. ..M..M.M. IIIIIIIII""")),
}

CAPIVARA = {"tam": (52, 36), "contorno": "5"}


def _capi(nome, x=0, y=0):
    """Pixels de uma parte, deslocada de (x, y)."""
    dx, dy, linhas = CAPI[nome]
    return _parte(linhas, (dx + x, dy + y))


def _passo_da_perna(pixels, avanco, erguida):
    """Passo curto: o quadril fica no corpo, só a parte de baixo da perna avança."""
    novo = {}
    for (x, y), cor in pixels.items():
        if erguida and y == 29:
            continue  # a perna dobra: fica uma linha mais curta
        desvio = avanco if y >= 30 else int(avanco / 2) if y >= 28 else 0
        novo[x + desvio, y - (1 if erguida and y > 29 else 0)] = cor
    return novo


def _quadro_capivara(pose, fase=0, cabeca="cabeca", orelha=False, fantasia=None):
    """Monta um quadro da capivara de lado, virada para a direita."""
    def com_cabeca(x, y, nome=cabeca):
        return [_capi(nome, x, y), _capi("orelha", x - (1 if orelha else 0), y + (1 if orelha else 0))]

    frente, pos_cabeca = [], None  # o que vai por cima do chapéu; onde ficou a cabeça
    if pose in ("pe", "andar", "sacode"):
        avancos = [(0, 0)] * 4
        if pose == "andar":
            avancos = [PASSO[(fase + atraso) % 4] for atraso in (2, 3, 0, 1)]
        treme = (1 if fase % 2 else -1) if pose == "sacode" else 0
        pernas = [_passo_da_perna(_capi(nome, x), *avancos[i]) for i, (nome, x) in enumerate(
            (("perna_longe", 9), ("perna_longe", 28), ("perna", 5), ("perna", 24)))]
        pos_cabeca = (28 + treme, 4 + (fase % 2 if pose == "andar" else 0))
        camadas = [pernas[0], pernas[1], _capi("corpo", treme), pernas[2], pernas[3],
                   *com_cabeca(*pos_cabeca)]
    elif pose == "senta":
        pos_cabeca = (27, 2)
        camadas = [_capi("perna_sentada_longe", 33), _capi("sentado"), _capi("coxa"),
                   _capi("pe_tras"), _capi("perna_sentada", 29), *com_cabeca(*pos_cabeca)]
    elif pose in ("deita", "dorme"):
        pos_cabeca = (28, 19 if pose == "dorme" else 17)
        corpo = "deitado_inspira" if pose == "dorme" and fase else "deitado"
        camadas = [_capi("pata_deitada"), _capi(corpo), *com_cabeca(*pos_cabeca)]
    elif pose == "come":  # fase: (quanto capim sobrou, posição da boca)
        sobra, boca = fase // 2, fase % 2
        pos_cabeca = (29, 17 + boca)
        camadas = [_capi("perna_longe", 9), _capi("perna_longe", 28), _capi("corpo"),
                   _capi("perna", 5), _capi("perna", 24), *com_cabeca(*pos_cabeca)]
        frente = [_capi(f"capim{sobra}", 41, 25),
                  _parte(["M.", ".M"] if boca else [".M", "M."], (47, 29 + boca))]
    else:  # banho de tina: só a cabeça e o dorso ficam fora da água
        boia = (0, 0, 1, 1)[fase % 4]
        pos_cabeca = (27, 8 + boia)
        camadas = [_capi("corpo", 0, boia), *com_cabeca(*pos_cabeca)]
        frente = [_capi(f"tina{fase % 3}")]

    alt = CAPIVARA["tam"][1] + TOPO
    grade = [["."] * CAPIVARA["tam"][0] for _ in range(alt)]

    def pintar(x, y, cor):  # (0, 0) é o canto do desenho, abaixo das linhas dos chapéus
        if 0 <= x < len(grade[0]) and 0 <= y + TOPO < alt:
            grade[y + TOPO][x] = cor

    def empilhar(partes):
        for pixels in partes:
            for (x, y), cor in pixels.items():
                pintar(x, y + 1, cor)  # +1: as patas encostam no chão

    empilhar(camadas)
    if fantasia:
        chapeu = _chapeu(fantasia, pos_cabeca[0] + 8, pos_cabeca[1] + 2)
        for x, y in chapeu:
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                pintar(x + i, y + j, CAPIVARA["contorno"])
        for (x, y), cor in chapeu.items():
            pintar(x, y, cor)
    empilhar(frente)

    def salpicar(pontos, cor):  # vapor e gotas: só onde não há desenho
        for x, y in pontos:
            if 0 <= x < len(grade[0]) and 0 <= y + TOPO < alt and grade[y + TOPO][x] == ".":
                grade[y + TOPO][x] = cor

    if pose == "banho":
        for x, base, atraso in ((5, 21, 0), (11, 12, 2), (19, 9, 1), (50, 17, 3)):
            passo = (fase + atraso) % 4
            salpicar([(x + dx, base - passo * 2 + dy) for dx, dy in ((0, 0), (1, -1), (1, -2), (0, -3))], "X")
    elif pose == "sacode":
        gotas = [(2, 8), (7, 3), (16, 4), (24, 2), (0, 18), (49, 2), (51, 22), (1, 27), (40, 24), (20, 6)]
        for i, (x, y) in enumerate(gotas[fase % 2::2] + gotas[:3]):
            salpicar([(x, y), (x, y + 1)], "U" if i % 2 else "D")
    return ["".join(linha) for linha in grade]


POSES_CAPIVARA = {
    "pe": {}, "pisca": {"pose": "pe", "cabeca": "cabeca_fechada"}, "orelha": {"pose": "pe", "orelha": True},
    **{f"andar{i}": {"pose": "andar", "fase": i} for i in range(4)},
    "senta": {}, "senta_pisca": {"pose": "senta", "cabeca": "cabeca_fechada"},
    "senta_orelha": {"pose": "senta", "orelha": True},
    "deita": {}, "deita_pisca": {"pose": "deita", "cabeca": "cabeca_fechada"},
    "deita_orelha": {"pose": "deita", "orelha": True},
    **{f"dorme{i}": {"pose": "dorme", "fase": i, "cabeca": "cabeca_fechada"} for i in range(2)},
    **{f"come{i}": {"pose": "come", "fase": i} for i in range(6)},
    **{f"banho{i}": {"pose": "banho", "fase": i, "cabeca": "cabeca_fechada"} for i in range(4)},
    "banho_olha": {"pose": "banho"},
    **{f"sacode{i}": {"pose": "sacode", "fase": i, "cabeca": "cabeca_fechada", "orelha": i == 1}
       for i in range(2)},
    "boceja1": {"pose": "pe", "cabeca": "boceja1"}, "boceja2": {"pose": "pe", "cabeca": "boceja2"},
}

# passarinho visitante, virado para a direita
PASSARO = {
    "pousado": _g("""....777... ...7ZZZ7.. ...7ZxZ7LL ..77ZZZ7L. 77ZZ77Z7.. .7ZZZZZ7..
        ..7@@@7... ...L.L...."""),
    "asa_cima": _g(""".77....... .7Z7.777.. ..7Z77ZZ7. ..7ZZZxZLL 77ZZZZZZ7. .7ZZZZZ7..
        ..7@@@7... .........."""),
    "asa_baixo": _g(""".....777.. ....7ZZZ7. ....7ZxZLL 77777ZZZ7. .7ZZZZZZ7. ..7Z77@7..
        ..7Z7..... ..77......"""),
}


def _grades_de(quem, quadro, poses, fantasia):
    """{(quem, quadro, espelhado): linhas} de um mascote de um personagem só."""
    grades = {}
    for nome, opcoes in poses.items():
        linhas = quadro(fantasia=fantasia, **{"pose": nome, **opcoes})
        grades[quem, nome, False] = linhas
        grades[quem, nome, True] = [l[::-1] for l in linhas]
    return grades


# ---------------------------------------------------------------- desenhos dos novos mascotes
CORES.update({
    "!": "#c4e854", "#": "#c45c54", "$": "#5c1e1e", "%": "#e87878", "&": "#747698", "(": "#242432",
    ")": "#3c3c52", "*": "#785470", "+": "#96e26e", ",": "#101018", "-": "#966886", "/": "#b88aee",
    "0": "#5c3414", "3": "#3a2214", "4": "#e8a442", "8": "#c8822c", "9": "#f6c468", ":": "#9660d6",
    ";": "#ffce54", "<": "#1c1c28", "=": "#e8788c", ">": "#284660", "?": "#3e78d6", "F": "#2c180e",
    "[": "#2a58a8", "]": "#a0c8dc", "^": "#f6c440", "_": "#ecf8fc", "a": "#d08830", "l": "#fceed4",
    "{": "#cee8f4", "|": "#fafafa", "}": "#f08c28", "~": "#4682e2", "à": "#deccac", "á": "#221a1c",
    "â": "#543a2f", "ã": "#382620", "ä": "#6c4e3c", "å": "#f07630", "æ": "#b2c8d8", "ç": "#ce5424",
    "è": "#7e98ae", "é": "#c44646", "ê": "#463c48", "ë": "#5c6074", "ì": "#4ab0aa", "í": "#8cded4",
    "î": "#ced4de", "ï": "#eee2cc", "ð": "#faf0dc", "ñ": "#fcf6e8", "ò": "#cebea4", "ó": "#261e28",
    "ô": "#f49696", "õ": "#f05c5c", "ö": "#ff968c", "ø": "#ffb4aa", "ù": "#ffe2dc", "ú": "#968280",
    "û": "#b2a29e", "ü": "#f07082", "ý": "#ffaab4", "Γ": "#e6e8ee", "Δ": "#464654", "Θ": "#181e2a",
    "Λ": "#7e90ac", "Ξ": "#5c6c86", "Π": "#424e64", "Σ": "#60e882", "Φ": "#ffc846", "Ψ": "#60beff",
    "Ω": "#3a4658", "α": "#46b054", "β": "#8c5c3a", "γ": "#1a2636", "δ": "#f696a0", "ε": "#e8606e",
    "ζ": "#a0aab4", "η": "#606c78", "θ": "#543c34", "ι": "#faf4e8", "κ": "#ded0be", "λ": "#d6564e",
    "μ": "#683e26", "ν": "#96623e", "ξ": "#f4aaa0", "ο": "#f0a096", "π": "#ec6868", "ρ": "#ffa096",
    "σ": "#beccdc", "τ": "#784e28", "υ": "#d6a05e", "φ": "#5c361e", "χ": "#f0c480", "ψ": "#262e3e",
    "ω": "#b4b8c4", "А": "#42b65a", "Б": "#4686ec", "В": "#6e2c2c", "Г": "#f48c80", "Д": "#e2e8f2",
    "Е": "#825642", "Ж": "#f6c8a0", "З": "#821e3c", "И": "#f0566e", "Й": "#ffc8d2", "К": "#823c46",
    "Л": "#3c1e1e", "М": "#e8828c", "Н": "#282c50", "О": "#6096f0", "П": "#2a7a78", "Р": "#3c225a",
    "С": "#e2cefa", "Т": "#ba8cf0", "У": "#6e4c18", "Ф": "#ce9222", "Х": "#f6be38", "Ц": "#ffe082",
    "Ч": "#5a2846", "Ш": "#f078a0", "Щ": "#ffd446", "Ъ": "#3c9650", "Ы": "#fffaf0", "Ь": "#e83e68",
    "Э": "#ffbecd", "Ю": "#8a746a", "Я": "#f6ecd6", "а": "#78beeb", "б": "#f05a50", "в": "#5a3c28",
    "г": "#dcf4ff", "д": "#ff8296", "е": "#be8c5a", "ж": "#781e24", "з": "#ffd2c8", "и": "#962428",
    "й": "#782842", "к": "#e86082", "л": "#10141c", "м": "#ba3c60", "н": "#faa0b9", "о": "#464e60",
    "п": "#283242", "р": "#e8eaf0", "с": "#fcfdff", "т": "#2c3240", "у": "#5a6274", "ф": "#96d6f6",
    "х": "#bec4d0", "ц": "#60aae6", "ч": "#3c2c38", "ш": "#60aaf0", "щ": "#f0faff", "ъ": "#ff9628",
    "ы": "#1e3a5c", "ь": "#f48c24", "э": "#96c8fa", "ю": "#5a82a0", "я": "#ceecf6", "ё": "#966842",
})

ONCA = {
    "rabo": (0, 8, _g(""".....0000. ....033330 ...0433330 ..04444440 ..0440000. .0440..... 04440..... 03330.....
        0440...... 0440...... 03330..... 0440....0. 04440.0040 .044004440 .04444400. ..04400...
        ...00.....""")),
    "rabo2": (0, 6, _g("""...0000... ..033330.. ..033330.. .0444440.. .044000... 0440...... 0440...... 440.......
        3330...... 440....... 4400...... 03330..... 0440...... 04440...0. .044000040 .044444440
        ..0440000. ...00.....""")),
    "rabo_baixo": (4, 33, _g(""".....0............. ....040............ ..004440........... .044440............
        044400..0....00000. 0440300030000333330 0444344434444333330 044444444444444440.
        .0000000000000000..""")),
    "rabo_alto": (0, 1, _g(""".....0...... ....0300000. ....03043330 ..0003443330 .04444003330 .04400..000. .0440.......
        03330....... 0440........ 04440....... .04400000... .044444440.. ..04444440.. ...000000...""")),
    "rabo_reto": (0, 16, _g("""000........ 3330....... 3330....... 3330....... 4444000000. 00044344440 ...00344440
        ....030000. .....0.....""")),
    "lt0": (10, 27, _g(""".0000.. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880.
        0888880 0888880 .00000.""")),
    "ld0": (27, 27, _g(""".0000.. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880.
        0888880 0888880 .00000.""")),
    "pt0": (5, 26, _g("""444444. 444444. 443444. 444444. 044440. 043440. 044440. 044340. 044440. 043440. 044440.
        044440. 0999990 0999990 .00000.""")),
    "pd0": (23, 27, _g(""".0000.. 444444. 443444. 044440. 043440. 044440. 044340. 044440. 043440. 044440. 044440.
        0999990 0999990 .00000.""")),
    "ltf": (11, 27, _g(""".0000.... 088880... 088880... 088880... 088880... 088880... 088880... 0888800.. .0088880.
        ..088880. ..088880. ..0888880 ..0888880 ...00000.""")),
    "ldf": (28, 27, _g(""".0000.... 088880... 088880... 088880... 088880... 088880... 088880... 0888800.. .0088880.
        ..088880. ..088880. ..0888880 ..0888880 ...00000.""")),
    "ptf": (5, 26, _g("""444444.... 444444.... 4434440... 4444440... .044440... .043440... .044440... .0444430..
        ..0044440. ...043440. ...044440. ...044440. ...0999990 ...0999990 ....00000.""")),
    "pdf": (23, 27, _g("""..0000.... 4444440... 4434440... .044440... .043440... .044440... .0444430.. ..0044440.
        ...043440. ...044440. ...044440. ...0999990 ...0999990 ....00000.""")),
    "ltt": (7, 27, _g("""..0000. .088880 .088880 .088880 .088880 .088880 .088880 .088880 088880. 088880. 088880.
        0888880 0888880 .00000.""")),
    "ldt": (24, 27, _g("""..0000. .088880 .088880 .088880 .088880 .088880 .088880 .088880 088880. 088880. 088880.
        0888880 0888880 .00000.""")),
    "ptt": (2, 26, _g("""...444444 ..0444444 .04443444 .04444444 .044440.. .043440.. .044440.. .043440.. 044440...
        043440... 044440... 044440... 0999990.. 0999990.. .00000...""")),
    "pdt": (20, 27, _g("""..0000... .04444444 .04443444 .044440.. .043440.. .044440.. .043440.. 044440... 043440...
        044440... 044440... 0999990.. 0999990.. .00000...""")),
    "lts": (10, 27, _g(""".0000.. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 0888880
        0888880 .00000.""")),
    "lds": (27, 27, _g(""".0000.. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 0888880
        0888880 .00000.""")),
    "pts": (5, 26, _g("""444444. 444444. 443444. 444444. 044440. 043440. 044340. 044440. 043440. 044440. 044440.
        0999990 0999990 .00000.""")),
    "pds": (23, 27, _g(""".0000.. 444444. 443444. 044440. 043440. 044340. 044440. 043440. 044440. 044440. 0999990
        0999990 .00000.""")),
    "corpo": (3, 15, _g("""............................0..... .....0000000000000000000000040....
        ....0999999999999999999999999400.. ...044444444444444444444444444440.
        ...0443344443344443344443344444440 ..0443aa4443aa4443aa4443aa44444440
        .04443aa3443aa3443aa3443aa34444440 .044443344443344443344443344443440
        .044444444444444444444444444444440 .043444443344443344443344443344440
        044444443aa4443aa4443aa4443aa44440 044444443aa3443aa3443aa3443aa34440
        044434444334444334444334444334440. .044444444444llll444444444444440..
        ..044444444000000llll4444444440... ...04444000......0000444444440....
        ....0400.............00000000..... .....0............................""")),
    "senta": (4, 14, _g("""........................0000000.. ......................0094444440.
        .....................09944444440. ...................0094444444440.
        ..................09944334444440. ................0094443aa4444440.
        ...............09944443aa34444440 .............00944444443344344440
        ...........0099443344444444444440 ..........0494443aa44444444444440
        ........009944443aa34444334444440 .......04944444443344443aa4444440
        .....0099433444444444443aa344440. ....049443aa44444444444433444440.
        ...0444443aa34444444444444444440. ...0444444334444334444444433440..
        ..04444444444443aa44344443aa440.. .044444444444443aa34444443aa30...
        .0444444444434443344444444330.... .044444444444444444444440000.....
        044444444444444444444400......... 0444444444444444444440...........
        044444444444444444400............ .044444444444444440..............
        ..0044444444444400............... ....044444444440.................
        .....0000000000..................""")),
    "coxa": (4, 27, _g(""".....000000....... ....09999990...... ...0944444440..... ..094334444440....
        .0943aa44444440... 09443aa344444440.. 0944433444444440.. 0444444443344440..
        044444443aa44440.. .04444443aa3440... ..044444000000000. ...044449999999990
        ....04449999999990 .....0009999999990 ........000000000.""")),
    "senta_longe": (28, 24, _g(""".0000.. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880.
        088880. 088880. 088880. 0888880 0888880 .00000.""")),
    "senta_perna": (23, 23, _g(""".4444.. .4444.. 044440. 044440. 044440. 044440. 044440. 044440. 043440. 044440. 044440.
        044340. 044440. 043440. 044440. 0999990 0999990 .00000.""")),
    "deita": (3, 27, _g("""............0000000.............. ........00009999999000000........
        ......009999444444499999900000... .....09944444334444444444444440..
        ...0044334443aa4444334444444440.. ..04443aa4443aa3443aa44444344440.
        .044443aa3444334443aa34444444440. .04444433444444444433444334444440
        .04444444433444443344443aa4444440 0443444443aa44443aa44443aa344440.
        0444444443aa34443aa3444433444440. .004444444334444433444444444440..
        ...0044444444444444444444444440.. .....0000000000000000000000000...""")),
    "deita_inspira": (3, 26, _g("""............0000000.............. ........00009999999000000........
        ......009999444444499999900...... .....0994444444444444444444000...
        ....044444444334444444444444440.. ...0444334443aa4444334444444440..
        ..04443aa4443aa3443aa44444344440. .044443aa3444334443aa34444444440.
        .04444433444444444433444334444440 .04444444433444443344443aa4444440
        0443444443aa44443aa44443aa344440. 0444444443aa34443aa3444433444440.
        .004444444334444433444444444440.. ...0044444444444444444444444440..
        .....0000000000000000000000000...""")),
    "patas": (30, 36, _g(""".000000000000. 04444444499990 04444444499890 04444444499890 .000000000000.""")),
    "patas_longe": (32, 34, _g(""".000000000000. 04444444488880 04444444488880 04444444488880 .000000000000.""")),
    "estica": (3, 13, _g("""......000........................ .....09990000....................
        ....0444499990................... ...044444444490..................
        ...0444444444490................. ..0443344443344900...............
        .0443aa4443aa444990.............. .0443aa3443aa3444490.............
        .04443344443344444490............ 0444444444444444444490...........
        04444444444444443344490.......... .044444434444443aa444490.........
        .044444444444443aa34444900....... ..0444444444444433444444990......
        ..04444444444444444444444490..... ...00000000004444444443344490....
        .............044444443aa444490... ..............04444443aa3444440..
        ...............0444444334444440.. ................0444444444334440.
        .................044444443aa44440 ..................04444443aa34440
        ...................0444444334440. ....................044444444440.
        .....................0444444440.. ......................000000040..
        .............................0...""")),
    "alta_longe": (11, 22, _g(""".0000.. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 088880. 083880. 088880.
        088880. 088880. 088380. 088880. 088880. 0888880 0888880 .00000.""")),
    "alta_perto": (5, 22, _g(""".0000.. 044440. 044440. 044440. 044440. 044440. 044440. 044440. 044440. 043440. 044440.
        044440. 044440. 044340. 044440. 044440. 0999990 0999990 .00000.""")),
    "toca": (2, 23, _g("""......000......................... .....099900000....................
        ....044449999900.................. ...0444444444499000...............
        ...044334444444499900000.......... ..0443aa444433444449999900000.....
        .04443aa3443aa44444444449999900... .04444334443aa3444334444444444400.
        .04444444444334443aa44443344444440 044344444444444443aa3443aa44444440
        044444444334444444334443aa34444440 044444443aa44444334444443343344440
        .04444443aa34443aa444344443aa44440 ..00444443344443aa344444443aa34440
        ....04444444444433444444444334400. .....04000000000000000000000400...
        ......0.....................0.....""")),
    "toca2": (3, 23, _g("""......000........................ .....099900000...................
        ....044449999900................. ...044444444449900...............
        ...04433444444449900000.......... ..0443aa44443344449999900000.....
        .04443aa3443aa4444444449999900... .04444334443aa344334444444444400.
        .0444444444433443aa44443344444440 04344444444444443aa3443aa44444440
        04444444433444444334443aa34444440 044444443aa4444334444443343344440
        .04444443aa3443aa444344443aa44440 ..0044444334443aa344444443aa34440
        ....0444444444433444444444334400. .....0400000000000000000000400...
        ......0....................0.....""")),
    "toca_patas": (6, 33, _g(""".00000....................... 0444440...................... 0444440...........00000000...
        0444440..........04444444400. 04444400.........044449999990 099999990........044449999990
        099999990........044449999990 .0000000..........0000000000.""")),
    "bote": (4, 17, _g(""".....................0000000000.... ......0000.......000099999999990...
        .....0999900000009999444444444440.. ....04444499999994433444443344440..
        ...0443344443344443aa44443aa444440. ..0443aa4443aa44443aa34443aa3444440
        .04443aa3443aa34334334443333444440. .044443344443343aa444443aa44434440.
        .044444444444443aa344443aa3444440.. 044344444444444433llll44334444440..
        0444444444444llll444444444444440... 0444444444444000000000000000000....
        .000444444000...................... ....004000.........................
        ......0............................""")),
    "bote_tras": (0, 25, _g(""".........0... ........040.. .......04440. ......0444440 .....0444440. ....0444440..
        ...0444440... ..0444440.... .0444440..... 0999940...... 099990....... 099990.......
        .0000........""")),
    "bote_tras2": (6, 24, _g(""".......0... ......080.. .....08880. .....088880 ....088880. ....088880. ...088880..
        ..0888880.. ..088880... .088880.... 088880..... 088880..... 088880..... .0000......""")),
    "bote_frente": (32, 23, _g(""".0............... 04000.......0000. 04444000000099990 04444444444499990 .0004444444499990
        ....000400000000. .......0.........""")),
    "bote_frente2": (29, 24, _g("""...0............. ..080............ .08880........... 08888800......... .08888880........
        ..00888880000000. ....0888888888880 .....088888888880 ......00000088880 ............0000.""")),
    "gira": (8, 17, _g(""".............0000000............ .......000000999999900..........
        ......0999999444444499000....... .....0444444433444444499900.....
        ....044444443aa4444443344990.... ...0443344443aa344443aa444440...
        ..0443aa4444433444443aa344440... .04443aa3444444444444334444440..
        .044443344444444344444444444440. .044444434444444444444444334440.
        .044444444444444444444443aa44440 .044433444444444444444443aa34440
        04443aa444444444444444444334440. 04443aa344444444444444444444440.
        0444433444433444444444443344440. 04444444443aa44444334443aa44440.
        .0444444443aa34443aa4443aa3440.. ..0444444443344443aa3444334440..
        ...04444444444444433444444400... ....04444444444444444444400.....
        .....04444444444444444400....... ......00000000000000000.........""")),
    "gira_rabo": (2, 29, _g(""".........0..................... ...00000040....................
        ..044444440...............0000. ..04400000...............033330
        ..0440...................033330 .0340....................033330
        .04330...................033330 04400....................04400.
        04400.............0.....0440... 044440.....0.....030.0004440...
        .00444000003000000030444440.... ...04444444344444443440000.....
        ....004444444444440000.........""")),
    "cabeca": (27, 6, _g("""..00..........00.. .0330000000000330. 034434449944434430 034444394493444430
        .0434444444444340. .0443443443443440. 044FFF444444FFF440 04Fb!3F4444F3b!F40
        04F!!3F4994F3!!F40 04lFFF449944FFFl40 .03lllll##lllll30. ..04l3llFFll3l40..
        ..04lll3FF3lll40.. ...0llllllllll0... ....0000000000....""")),
    "cabeca_fechada": (27, 6, _g("""..00..........00.. .0330000000000330. 034434449944434430 034444394493444430
        .0434444444444340. .0443443443443440. 044444444444444440 04F4444F444F4444F0
        044FFFF49944FFFF40 044444449944444440 .03lllll##lllll30. ..04l3llFFll3l40..
        ..04lll3FF3lll40.. ...0llllllllll0... ....0000000000....""")),
    "boceja1": (27, 6, _g("""..00..........00.. .0330000000000330. 034434449944434430 034444394493444430
        .0434444444444340. .0443443443443440. 044444444444444440 04F4444F444F4444F0
        044FFFF49944FFFF40 044444449944444440 .03lllll##lllll30. ..04lb$$$$$$bl40..
        ..04lb$%%%%$bl40.. ...0l$b%%%%b$l0... ....0llllllll0.... .....00000000.....""")),
    "boceja2": (27, 6, _g("""..00..........00.. .0330000000000330. 034434449944434430 034444394493444430
        .0434444444444340. .0443443443443440. 044444444444444440 04F4444F444F4444F0
        044FFFF49944FFFF40 044444449944444440 .03lllll##lllll30. ..04lb$$$$$$bl40..
        ..04lb$$$$$$bl40.. ...0l$$$$$$$$l0... ....0$$%%%%$$0.... ....0$b%%%%b$0....
        ....0llllllll0.... .....00000000.....""")),
}

GATO = {
    "rabo": (29, 20, _g("""........&&&..... .......&(((&.... .......&(((&.... .......&((&..... ......&(((&.....
        ......&((((&&... ......&((((((&.. .......&((((((&. ........&&((((&. ..........&(((&.
        ..........&(((&. ...........&((&. ...........&(((& ...........&(((& ..........&((((&
        .&.......&(((((& &(&&&&&&&(((((&. &((((((((((((&.. &(((((((((((&... .&&&&&&&&((&....
        .........&&.....""")),
    "rabo2": (29, 18, _g("""............&&&.. ...........&(((&. ...........&((&.. ..........&(((&.. ..........&((&...
        .........&(((&... ..........&((&... ..........&(((&.. ...........&((&.. ...........&(((&.
        ...........&(((&. ...........&(((&. ............&((&. ............&(((& ............&(((&
        ...........&((((& ..........&(((((& .&........&((((&. &(&&&&&&&&((((&.. &(((((((((((((&..
        &((((((((((((&... .&&&&&&&&&((&.... ..........&&.....""")),
    "rabo3": (29, 20, _g("""....&&&....... ...&(((&...... ...&(((&...... ...&(((&...... ...&(((&...... ...&((((&.....
        ...&(((((&.... ....&(((((&... .....&(((((&.. ......&((((&.. .......&(((&.. ........&(((&.
        ........&(((&. .........&(((& ........&((((& .&......&((((& &(&&&&&&((((&. &((((((((((&..
        &((((((((((&.. .&&&&&&&((&... ........&&....""")),
    "corpo": (13, 19, _g("""....&&&&&&&&&&&........ ...&(((((((((((&....... ...&(((((((((((&&......
        ...&(((((((((((((&..... ...&((((((((((((((&.... ..&(((((((((((()(((&...
        ..&((((((((((((()(((&.. ..&((((((((((((()(((&.. .&((((((((((((((()(((&.
        .&((((((((((((((()(((&. &((((((((((((()))))(((& &(((((((((((()(((()(((&
        &((((((((((()(((((((((& &(((((((((()((((((((((& &(((((((((()((((((((((&
        &((((((((()(((((((((((& &((((((((()(((((((((((& .&(((((((()((((((((((&.
        .&(((((((()((((((((((&. ..&((((((()(((((((((&.. ..&((((((()(((((((((&..
        ...&&&&&&&&&&&&&&&&&...""")),
    "patas": (14, 26, _g(""".(((((((((( .(((((((((( .(((((((((( .(((((((((( .&)((&&)((& .&)((&&)((& .&)((&&)((&
        .&)((&&)((& .&)((&&)((& .&)((&&)((& .&)((&&)((& .&(((&&(((& &((((&((((& &((((&((((&
        .&&&&.&&&&.""")),
    "pata_dir": (15, 26, _g("""(((((((((( (((((((((( (((((((((( (((((((((( .....&)((& .....&)((& .....&)((& .....&)((&
        .....&)((& .....&)((& .....&)((& .....&(((& ....&((((& ....&((((& .....&&&&.""")),
    "cabeca": (10, 5, _g("""..&..............&.. .&(&............&(&. .&((&..........&((&. .&(*(&........&(*(&.
        .&(**(&&&&&&&&(**(&. .&(*(((())))((((*(&. &(((((((())((((((((& &((((((((((((((((((&
        &(((++((((((((++(((& &((+b+,((((((,+b+((& &((+++,((((((,+++((& &(((++(((--(((++(((&
        .&((((((((((((((((&. .&(((((,(,,(,(((((&. ..&(((((,((,(((((&.. ...&&((((((((((&&...
        .....&&&&&&&&&&.....""")),
    "olhos_-1_-1": (13, 13, _g(""",++(.....,++( ,b++.....,b++ ++++.....++++ (++(.....(++(""")),
    "olhos_-1_0": (13, 13, _g("""(++(.....(++( ,b++.....,b++ ,+++.....,+++ (++(.....(++(""")),
    "olhos_-1_1": (13, 13, _g("""(++(.....(++( +b++.....+b++ ,+++.....,+++ ,++(.....,++(""")),
    "olhos_0_-1": (13, 13, _g("""(++,.....,++( +b+,.....,b++ ++++.....++++ (++(.....(++(""")),
    "olhos_0_0": (13, 13, _g("""(++(.....(++( +b+,.....,b++ +++,.....,+++ (++(.....(++(""")),
    "olhos_0_1": (13, 13, _g("""(++(.....(++( +b++.....+b++ +++,.....,+++ (++,.....,++(""")),
    "olhos_1_-1": (13, 13, _g("""(++,.....(++, +b+,.....+b+, ++++.....++++ (++(.....(++(""")),
    "olhos_1_0": (13, 13, _g("""(++(.....(++( +b+,.....+b+, +++,.....+++, (++(.....(++(""")),
    "olhos_1_1": (13, 13, _g("""(++(.....(++( +b++.....+b++ +++,.....+++, (++,.....(++,""")),
    "olhos_fechados": (13, 13, _g("""((((.....(((( ((((.....(((( ++++.....++++ ((((.....((((""")),
    "coleira": (15, 22, _g("""////////// :::::::::: ....;;;... ....;;.... ....;;;...""")),
    "lado": (6, 22, _g("""......................&&&&..... .....&&&&&&&&&&&&&&&&&((((&&...
        ...&&(((((((((((((((((((((((&.. ..&((())))))))))))))))(((((((&.
        .&(())(((()((((((((((((((((((&. .&()((((((((((((((((((((((((((&
        &(()((((((((((((((((((((((((((& &()(((((((((((((((((((((((((((&
        &()(((((((((((((((((((((((((((& &(((((((((((((((((((((((((((((&
        .&(((((((((((((((((((((((((((&. .&(((((((((((((((((((((((((((&.
        ..&(((((((((&&&&&&&&((((((((&.. ...&&(((((&&........&&((((&&...
        .....&&&&&............&&&&.....""")),
    "lt0": (11, 30, _g(""".&&&.. &<<<&. &<<<&. &<<<&. &<<<&. &<<<&. &<<<&. &<<<&. &<<<<& &<<<<& .&&&&.""")),
    "ld0": (29, 30, _g(""".&&&.. &<<<&. &<<<&. &<<<&. &<<<&. &<<<&. &<<<&. &<<<&. &<<<<& &<<<<& .&&&&.""")),
    "pt0": (7, 30, _g(""".&&&.. &(((&. &(((&. &(((&. &(((&. &(((&. &(((&. &(((&. &((((& &((((& .&&&&.""")),
    "pd0": (25, 30, _g(""".&&&.. &(((&. &(((&. &(((&. &(((&. &(((&. &(((&. &(((&. &((((& &((((& .&&&&.""")),
    "ltf": (12, 30, _g(""".&&&... &<<<&.. &<<<&.. &<<<&.. &<<<&.. &<<<&.. .&<<<&. .&<<<&. .&<<<<& .&<<<<& ..&&&&.""")),
    "ldf": (30, 30, _g(""".&&&... &<<<&.. &<<<&.. &<<<&.. &<<<&.. &<<<&.. .&<<<&. .&<<<&. .&<<<<& .&<<<<& ..&&&&.""")),
    "ptf": (8, 30, _g(""".&&&... &(((&.. &(((&.. &(((&.. &(((&.. &(((&.. .&(((&. .&(((&. .&((((& .&((((& ..&&&&.""")),
    "pdf": (26, 30, _g(""".&&&... &(((&.. &(((&.. &(((&.. &(((&.. &(((&.. .&(((&. .&(((&. .&((((& .&((((& ..&&&&.""")),
    "ltt": (9, 30, _g("""..&&&. .&<<<& .&<<<& .&<<<& .&<<<& .&<<<& &<<<&. &<<<&. &<<<<& &<<<<& .&&&&.""")),
    "ldt": (27, 30, _g("""..&&&. .&<<<& .&<<<& .&<<<& .&<<<& .&<<<& &<<<&. &<<<&. &<<<<& &<<<<& .&&&&.""")),
    "ptt": (5, 30, _g("""..&&&. .&(((& .&(((& .&(((& .&(((& .&(((& &(((&. &(((&. &((((& &((((& .&&&&.""")),
    "pdt": (23, 30, _g("""..&&&. .&(((& .&(((& .&(((& .&(((& .&(((& &(((&. &(((&. &((((& &((((& .&&&&.""")),
    "lts": (11, 30, _g(""".&&&.. &<<<&. &<<<&. &<<<&. &<<<&. &<<<&. &<<<&. &<<<<& &<<<<& .&&&&.""")),
    "lds": (29, 30, _g(""".&&&.. &<<<&. &<<<&. &<<<&. &<<<&. &<<<&. &<<<&. &<<<<& &<<<<& .&&&&.""")),
    "pts": (7, 30, _g(""".&&&.. &(((&. &(((&. &(((&. &(((&. &(((&. &(((&. &((((& &((((& .&&&&.""")),
    "pds": (25, 30, _g(""".&&&.. &(((&. &(((&. &(((&. &(((&. &(((&. &(((&. &((((& &((((& .&&&&.""")),
    "rabo_pe": (2, 10, _g("""........&. ....&&&&(& ...&(((((& ..&((((((& ..&(((&&&. .&(((&.... .&(((&.... &(((&.....
        &(((&..... &(((&..... &(((&..... .&((&..... .&(((&.... .&(((&.... .&((((&&.. .&((((((&.
        ..&((((((& ...&&(((&. .....&(&.. ......&...""")),
    "rabo_pe2": (0, 10, _g("""......&.... .....&(&... ...&&(((&.. ..&((((((&. .&((((((&.. .&((((&&... .&(((&.....
        .&(((&..... &(((&...... &(((&...... &(((&...... &(((&...... .&(((&..... .&(((&.....
        ..&(((&.... ..&((((&&&. ...&((((((& ....&&&(((& .......&&(& .........&.""")),
    "empurra1": (30, 26, _g(""".&&&&&&&&&&&. &(((((((((((& &(((((((((((& &(((((((((((& .&&&&&&&&&&&.""")),
    "empurra2": (30, 26, _g(""".&................ &(&&&&&&&&&&&&&&&. &((((((((((((((((& &((((((((((((((((&
        .&&&&&&&&&&&&((((& .............&&&&.""")),
    "lambe1": (12, 20, _g(""".....&&&=.. ....&((==&. ...&(())((& ..&(()*))(& ..&((()*((& .&(((((((&. &((((&&&&..
        .&(((&..... &((((&..... .&((((&.... .&(((&..... ..&(&...... ...&.......""")),
    "lambe2": (12, 18, _g(""".....&&&=.. ....&((==&. ...&(())((& ...&()*))(& ...&(()*((& ..&((((((&. ..&((&&&&..
        .&(((&..... .&((&...... &((((&..... &((((&..... .&((((&.... .&(((&..... ..&(&......
        ...&.......""")),
    "bola": (7, 22, _g(""".............&&&&&&&&&&&............. ..........&&&(((((((((((&&&..........
        ........&&(((((((((((((((((&&........ ......&&(((((((((((((((((((((&&......
        .....&((((((((())))))))((((((((&..... ....&((((((()))(((((((()))((((((&....
        ...&(((((())(((((((((((((())(((((&... ..&((((((((((((((((((((((((()(((((&..
        .&((((((((((((((((((()))))((()(((((&. .&(((((((((((((((((((((((())(()((((&.
        &((((((((((((((((((((((((((()(()((((& &(((((((((((((((((((((((((((()()((((&
        &((((((((((((((((((((((((((((()()(((& &((((((((((((((((((((((((((((()(((((&
        &((((((((((((((((((((((((((((()(((((& .&(((((((((((((((((((((((((((()((((&.
        .&(((((((((((((((((((((((((((()((((&. ..&(((((((((((((((((((((((((()((((&..
        ...&&&&&&&&&&&&&&&&&&&&&&&&&)&&&&&... .........................&))&........""")),
    "bola_inspira": (7, 21, _g("""..............&&&&&&&&&.............. ..........&&&&(((((((((&&&&..........
        ........&&(((((((((((((((((&&........ ......&&(((((((((((((((((((((&&......
        .....&((((((((())))))))((((((((&..... ....&((((((()))(((((((()))((((((&....
        ...&(((((())(((((((((((((())(((((&... ..&((((((((((((((((((((((((()(((((&..
        .&((((((((((((((((((()))))((()(((((&. .&(((((((((((((((((((((((())(()((((&.
        &((((((((((((((((((((((((((()(()((((& &(((((((((((((((((((((((((((()()((((&
        &(((((((((((((((((((((((((((()(()(((& &((((((((((((((((((((((((((((()(((((&
        &((((((((((((((((((((((((((((()(((((& &((((((((((((((((((((((((((((()(((((&
        .&(((((((((((((((((((((((((((()((((&. .&((((((((((((((((((((((((((()(((((&.
        ..&(((((((((((((((((((((((((()((((&.. ...&&&&&&&&&&&&&&&&&&&&&&&&&)&&&&&...
        .........................&))&........""")),
    "cab_dorme": (6, 21, _g("""...&..............&... ..&&&............&&&.. .&&(&&..........&&(&&. .&&((&&........&&((&&.
        .&&(*(&&&&&&&&&&(*(&&. .&&(**(&&&&&&&&(**(&&. .&&(*(((())))((((*(&&. &&(((((((())((((((((&&
        &&((((((((((((((((((&& &&((((((((((((((((((&& &&(((((((((((((((+((&& &&((++++(((((+++++((&&
        &&((((((((--((((((((&& .&&((((((((((((((((&&. .&&(((((,(,,(,(((((&&. ..&&(((((,((,(((((&&..
        ...&&&((((((((((&&&... ...&&&&&&&&&&&&&&&.... ..&(((((((((((((((&... ...&&&&&&&&&&&&&&&....""")),
    "rabo_dorme": (19, 32, _g(""".....................&&&. ....................&(((& ....................&(((&
        ....................&(((& .&..................&(((& &(&&&&&&&&&&&&&&&&&&((((&
        &((((((((((((((((((((((&. &(((((((((((((((((((&&&.. .&&&&&&(((((((((((&&.....
        .......&&&&&&&&&&&.......""")),
}

CRIMPINHO = {
    "cabo": (23, 29, _g("""................>>>>>.. ...............>?????>. ...............>?????>.
        ...............>??>??>. .>>...........>??>.>?>. >??>..........>??>.>??>
        >??>...........>>..>??> >??>..............>???> >??>>>>>>>>>>>>>>>???>.
        >???????????????????>.. >??????????????????>... .>>>>>>>>>>>>>>>>>>....""")),
    "cabo2": (23, 27, _g("""..................>..... .................>?>>>>. ................>??????>
        ................>??>>??> ...............>???>>??> ................>?>.>??>
        .>>..............>..>??> >??>................>??> >??>...............>???>
        >??>..............>???>. >??>>>>>>>>>>>>>>>???>.. >???????????????????>...
        >??????????????????>.... .>>>>>>>>>>>>>>>>>>.....""")),
    "cabo_mola": (18, 32, _g("""......>................... ....>>?>.................. .>>>???>..................
        >???>>>....>.............. >?>>>>>>>>>?>...>.......>. >???????????>.>>?>>...>>?>
        >??????>>>>?>>?????>>>???> >?????????????>>>>?????>>. >???????????>>....>>?>>...
        .>>>>>>>>>>>........>.....""")),
    "cabo_estica": (19, 32, _g(""".....>..... ...>>?>.... .>>???>.... >???>>..... >?>>>>...>. >?????>>>?> .>>>>?????>
        .>????>>>?> .>?>>>>..>. .>?????>...""")),
    "cabo_dorme": (7, 33, _g("""....>>>>>>>>>>>>>>>>>>>>>>>>>>>>.......... ...>????????????????????????????>......>>.
        .>>>?>[[[[[[[[[[[[[[[[[[[[[[[[>?>>>...>??> >??????????????????????????????????>..>??>
        >?>[[[[[[[[[[[[[[[[[[[[[[[[[[[[[[>?>>>??>. >???????????????????????????????????????>.
        >???????????????????????????????????????>. .>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>..""")),
    "capa": (16, 27, _g(""".>>>>>>>>>>>>>>>. >???????????????> >???????????????> .>?[[[[[[[[[[[?>. .>?????????????>.
        ..>[[[[[[[[[[[>.. ..>???????????>.. ..>[[[[[[[[[[[>.. ...>?????????>... ....>>>>>>>>>....""")),
    "trava": (33, 9, _g(""".>.... >]>... >]]>.. >]]]>. >]]]]> >]]]]> >]]]]> >]]]]> >]]]]> >]]]]> >]]]]> >]]]]> >]]]]>
        >]]]>. >]]>.. >]>... .>....""")),
    "corpo_normal": (13, 2, _g(""".>>>^>^>^>^>^>^>^>^>>>. >__{^{^{^{^{^{^{^{^{]]> >__{^{^{^{^{^{^{^{^{]]>
        >__{^{^{^{^{^{^{^{^{]]> >__{^{^{^{^{^{^{^{^{]]> >__{|{}{|{~{|{α{|{β{]]>
        >__{}{}{α{~{~{α{β{β{]]> >__{}{}{α{~{~{α{β{β{]]> >__{|{}{|{~{|{α{|{β{]]>
        >__{|{}{|{~{|{α{|{β{]]> >__{}{}{α{~{~{α{β{β{]]> >__{}{}{α{~{~{α{β{β{]]>
        >__{|{}{|{~{|{α{|{β{]]> >__]]]]]]]]]]]]]]]]]]]> >__{{{{{{{{{{{{{{{{{]]>
        >__{{{{{{{{{{{{{{{{{]]> >__{{bbγ{{{{{{{bbγ{{]]> >__{{γγγ{{{{{{{γγγ{{]]>
        >__{{γγγ{{{{{{{γγγ{{]]> >__{{γγγ{{{{{{{γγγ{{]]> >__{{{{{{{{{{{{{{{{{]]>
        >__δδ{{{γ{{{{{γ{{{δδ]]> >__{{{{{{γγγγγ{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        .>>>>>>>>>>>>>>>>>>>>>.""")),
    "corpo_pisca": (13, 2, _g(""".>>>^>^>^>^>^>^>^>^>>>. >__{^{^{^{^{^{^{^{^{]]> >__{^{^{^{^{^{^{^{^{]]>
        >__{^{^{^{^{^{^{^{^{]]> >__{^{^{^{^{^{^{^{^{]]> >__{|{}{|{~{|{α{|{β{]]>
        >__{}{}{α{~{~{α{β{β{]]> >__{}{}{α{~{~{α{β{β{]]> >__{|{}{|{~{|{α{|{β{]]>
        >__{|{}{|{~{|{α{|{β{]]> >__{}{}{α{~{~{α{β{β{]]> >__{}{}{α{~{~{α{β{β{]]>
        >__{|{}{|{~{|{α{|{β{]]> >__]]]]]]]]]]]]]]]]]]]> >__{{{{{{{{{{{{{{{{{]]>
        >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        >__{{γγγ{{{{{{{γγγ{{]]> >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        >__δδ{{{γ{{{{{γ{{{δδ]]> >__{{{{{{γγγγγ{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        .>>>>>>>>>>>>>>>>>>>>>.""")),
    "corpo_contente": (13, 2, _g(""".>>>^>^>^>^>^>^>^>^>>>. >__{^{^{^{^{^{^{^{^{]]> >__{^{^{^{^{^{^{^{^{]]>
        >__{^{^{^{^{^{^{^{^{]]> >__{^{^{^{^{^{^{^{^{]]> >__{|{}{|{~{|{α{|{β{]]>
        >__{}{}{α{~{~{α{β{β{]]> >__{}{}{α{~{~{α{β{β{]]> >__{|{}{|{~{|{α{|{β{]]>
        >__{|{}{|{~{|{α{|{β{]]> >__{}{}{α{~{~{α{β{β{]]> >__{}{}{α{~{~{α{β{β{]]>
        >__{|{}{|{~{|{α{|{β{]]> >__]]]]]]]]]]]]]]]]]]]> >__{{{{{{{{{{{{{{{{{]]>
        >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]> >__{{{γ{{{{{{{{{γ{{{]]>
        >__{{γ{γ{{{{{{{γ{γ{{]]> >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        >__δδ{{{γ{{{{{γ{{{δδ]]> >__{{{{{{γγγγγ{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        .>>>>>>>>>>>>>>>>>>>>>.""")),
    "corpo_fala": (13, 2, _g(""".>>>^>^>^>^>^>^>^>^>>>. >__{^{^{^{^{^{^{^{^{]]> >__{^{^{^{^{^{^{^{^{]]>
        >__{^{^{^{^{^{^{^{^{]]> >__{^{^{^{^{^{^{^{^{]]> >__{|{}{|{~{|{α{|{β{]]>
        >__{}{}{α{~{~{α{β{β{]]> >__{}{}{α{~{~{α{β{β{]]> >__{|{}{|{~{|{α{|{β{]]>
        >__{|{}{|{~{|{α{|{β{]]> >__{}{}{α{~{~{α{β{β{]]> >__{}{}{α{~{~{α{β{β{]]>
        >__{|{}{|{~{|{α{|{β{]]> >__]]]]]]]]]]]]]]]]]]]> >__{{{{{{{{{{{{{{{{{]]>
        >__{{{{{{{{{{{{{{{{{]]> >__{{bbγ{{{{{{{bbγ{{]]> >__{{γγγ{{{{{{{γγγ{{]]>
        >__{{γγγ{{{{{{{γγγ{{]]> >__{{γγγ{{{{{{{γγγ{{]]> >__{{{{{{{{{{{{{{{{{]]>
        >__δδ{{{{γγγγγ{{{{δδ]]> >__{{{{{{γγγγγ{{{{{{]]> >__{{{{{{γεεεγ{{{{{{]]>
        >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        .>>>>>>>>>>>>>>>>>>>>>.""")),
    "corpo_cima": (13, 2, _g(""".>>>^>^>^>^>^>^>^>^>>>. >__{^{^{^{^{^{^{^{^{]]> >__{^{^{^{^{^{^{^{^{]]>
        >__{^{^{^{^{^{^{^{^{]]> >__{^{^{^{^{^{^{^{^{]]> >__{|{}{|{~{|{α{|{β{]]>
        >__{}{}{α{~{~{α{β{β{]]> >__{}{}{α{~{~{α{β{β{]]> >__{|{}{|{~{|{α{|{β{]]>
        >__{|{}{|{~{|{α{|{β{]]> >__{}{}{α{~{~{α{β{β{]]> >__{}{}{α{~{~{α{β{β{]]>
        >__{|{}{|{~{|{α{|{β{]]> >__]]]]]]]]]]]]]]]]]]]> >__{{{{{{{{{{{{{{{{{]]>
        >__{{bbγ{{{{{{{bbγ{{]]> >__{{γγγ{{{{{{{γγγ{{]]> >__{{γγγ{{{{{{{γγγ{{]]>
        >__{{γγγ{{{{{{{γγγ{{]]> >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        >__δδ{{{γ{{{{{γ{{{δδ]]> >__{{{{{{γγγγγ{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]> >__{{{{{{{{{{{{{{{{{]]>
        .>>>>>>>>>>>>>>>>>>>>>.""")),
    "esq": (6, 23, _g(""".......>. ......>}> ....>>}>. ...>}}>.. ..>}>>... ..>}>.... .>}>..... .>}>..... >___>....
        >___>.... >___>.... .>>>.....""")),
    "esq_alto": (6, 14, _g(""".>>>..... >___>.... >___>.... >___>.... .>}>..... .>}>..... ..>}>.... ..>}}>>.. ...>>}}>.
        .....>>}> .......>.""")),
    "esq_meio": (2, 21, _g(""".>>>......... >___>>>>>>... >___}}}}}}>>. >___>>>>>>}}> .>>>......>>.""")),
    "dir": (34, 23, _g(""".>...... >α>..... .>α>>... ..>αα>.. ...>>α>. .....>α> .....>α> ......>.""")),
    "acena": (36, 11, _g(""".....>>>. ....>___> ....>___> ....>___> .....>α>. .....>α>. .....>α>. ....>α>.. ....>α>..
        ....>α>.. ...>α>... ..>α>.... .>α>..... >α>...... .>.......""")),
    "acena2": (36, 14, _g(""".........>>>. ........>___> ........>___> ........>___> ........>α>>. .......>α>...
        .......>α>... .....>>α>.... ...>>αα>..... .>>αα>>...... >αα>>........ .>>..........""")),
    "dir_meio": (34, 21, _g(""".........>>>. ....>>>>>___> .>>>ααααα___> >ααα>>>>>___> .>>>.....>>>.""")),
    "led_apagado": (28, 25, _g(""".>>>. >ζηη> >ηηη> .>>>.""")),
}

CAFE = {
    "pires": (4, 32, _g("""...........θθθθθθθθθθθθθθθθθθθ........... .....θθθθθθιιιιιιιιιιιιιιιιιιιθθθθθθ.....
        ..θθθιιιιιιικκκκκκκκκκκκκκκκκιιιιιιιθθθ.. .θιιιιικκκκκκκκκκκκκκκκκκκκκκκκκκκιιιιιθ.
        θιιιιικκκκκκκκκκκκκκκκκκκκκκκκκκκκκιιιιιθ θιιιιιικκκκκκκκκκκκκκκκκκκκκκκκκκκιιιιιιθ
        .θιιιιιιιιιικκκκκκκκκκκκκκκκκιιιιιιιιιιθ. ..θθθιιιιιιιιιιιιιιιιιιιιιιιιιιιιιιιθθθ..
        .....θθθθθθιιιιιιιιιιιιιιιιιιιθθθθθθ..... ...........θθθθθθθθθθθθθθθθθθθ...........""")),
    "alca": (30, 18, _g(""".....θθθθθ..... ....θιιιιιθ.... ...θιιιιιιιθ... ..θιιιιιιιιιθ.. .θιιιιθθθιιιιθ.
        θιιιιθ...θιιιιθ θιιιθ.....θιιιθ θιιιθ.....θιιιθ θιιιθ.....θιιιθ θιιιιθ...θιιιιθ
        .θιιιιθθθιιιιθ. ..θιιιιιιιιιθ.. ...θιιιιιιιθ... ....θιιιιιθ.... .....θθθθθ.....""")),
    "xicara": (9, 15, _g(""".θθθθθθθθθθθθθθθθθθθθθθθθθθθ. θιιιιιιιιιιιιιιιιιιιιιιιιιιιθ θιιιιιιιιιιιιιιιιιιιιιιιιιιιθ
        θιιιιιιιιιιιιιιιιιιιιικκκκιιθ θλλλλλλλλλλλλλλλλλλλλλλλλλλλθ θλλλλλλλλλλλλλλλλλλλλλλλλλλλθ
        θιιιιιιιιιιιιιιιιιιιιικκκκιιθ θιιιιιιιιιιιιιιιιιιιιικκκκιιθ θιιιιιιιιιιιιιιιιιιιιικκκκιιθ
        θιιιιιιιιιιιιιιιιιιιιικκκκιιθ θιιιιιιιιιιιιιιιιιιιιικκκκιιθ θιιιιιιιιιιιιιιιιιιιιικκκκιιθ
        θιιιιιιιιιιιιιιιιιιιιικκκκιιθ θιιιιιιιιιιιιιιιιιιιιικκκκιιθ θιιιιιιιιιιιιιιιιιιιιικκκιιιθ
        .θιιιιιιιιιιιιιιιιιιικκκιιιθ. .θιιιιιιιιιιιιιιιιιικκκιιιιθ. ..θιιιιιιιιιιιιιιιιιικιιιιθ..
        ...θιιιιιιιιιιιιιιιιιιιιιθ... ....θιιιιιιιιιιιιιιιιιιιθ.... .....θιιιιιιιιιιιιιιιιιθ.....
        ......θθιιιιιιιιιιιιιθθ...... ........θθθιιιιιιιθθθ........ ...........θθθθθθθ...........""")),
    "boca0": (9, 11, _g("""........θθθθθθθθθθθθθ........ ....θθθθιιιιιιιιιιιιιθθθθ.... ..θθιιιικκκκκκκκκκκκκιιιιθθ..
        .θιιικκκκκκκκκκκκκκκκκκκιιιθ. θιικκκκκκκκκκκκκκκκκκκκκκκιιθ θιικκκκκκκκκκκκκκκκκκκκκκκιιθ
        .θιιικκκκκκκκκκκκκκκκκκκιιιθ. ..θθιιιικκκκκκκκκκκκκιιιιθθ.. ....θθθθιιιιιιιιιιιιιθθθθ....
        ........θθθθθθθθθθθθθ........""")),
    "boca1": (9, 11, _g("""........θθθθθθθθθθθθθ........ ....θθθθιιιιιιιιιιιιιθθθθ.... ..θθιιιικκκκκκκκκκκκκιιιιθθ..
        .θιιικκκκκκκκκκκκκκκκκκκιιιθ. θιικκκκκκκκκκκκκκκκκκκκκκκιιθ θιικκκκκκκμμμμμμμμμκκκκκκκιιθ
        .θιιικκκμμμνννννμμμμμκκκιιιθ. ..θθιιιιμμμμμμμμμμμμμιιιιθθ.. ....θθθθιιιιιιιιιιιιιθθθθ....
        ........θθθθθθθθθθθθθ........""")),
    "boca2": (9, 11, _g("""........θθθθθθθθθθθθθ........ ....θθθθιιιιιιιιιιιιιθθθθ.... ..θθιιιικκκκκκκκκκκκκιιιιθθ..
        .θιιικκκκκκκκκκκκκκκκκκκιιιθ. θιικκκκκκμμμμμμμμμμμκκκκκκιιθ θιικκκμμμνννννμμμμμμμμμκκκιιθ
        .θιιιμμμμμμμμμμμμμμμμμμμιιιθ. ..θθιιιιμμμμμμμμμμμμμιιιιθθ.. ....θθθθιιιιιιιιιιιιιθθθθ....
        ........θθθθθθθθθθθθθ........""")),
    "boca3": (9, 11, _g("""........θθθθθθθθθθθθθ........ ....θθθθιιιιιιιιιιιιιθθθθ.... ..θθιιιικκκκκκκκκκκκκιιιιθθ..
        .θιιικκκμμμμμμμμμμμμμκκκιιιθ. θιικκμμμνννννμμμμμμμμμμμκκιιθ θιικμμμμμμμμμμμμμμμμμμμμμκιιθ
        .θιιιμμμμμμμμμμμμμμμμμμμιιιθ. ..θθιιιιμμμμμμμμμμμμμιιιιθθ.. ....θθθθιιιιιιιιιιιιιθθθθ....
        ........θθθθθθθθθθθθθ........""")),
    "boca4": (9, 11, _g("""........θθθθθθθθθθθθθ........ ....θθθθιιιιιιιιιιιιιθθθθ.... ..θθιιιιννννννννννννμιιιιθθ..
        .θιιινννμμμμμμμμμμμμμμμμιιιθ. θιιννμμννννννμμμμμμμμμμμμμιιθ θιιμμμμμμμμμμμμμμμμμμμμμμμιιθ
        .θιιιμμμμμμμμμμμμμμμμμμμιιιθ. ..θθιιιιμμμμμμμμμμμμμιιιιθθ.. ....θθθθιιιιιιιιιιιιιθθθθ....
        ........θθθθθθθθθθθθθ........""")),
    "rosto_normal": (13, 23, _g("""....bθ........bθ.... ....θθ........θθ.... ....θθ........θθ.... ξξξ.....θ...θ....οοο
        ξξξ.....θ...θ....οοο .........θθθ........""")),
    "rosto_pisca": (13, 24, _g("""....θθ........θθ.... .................... ξξξ.....θ...θ....οοο ξξξ.....θ...θ....οοο
        .........θθθ........""")),
    "rosto_contente": (13, 24, _g("""....θθ........θθ.... ...θ..θ......θ..θ... ξξξ.....θ...θ....οοο ξξξ.....θ...θ....οοο
        .........θθθ........""")),
    "rosto_ooo": (13, 23, _g("""....bθ........bθ.... ....θθ........θθ.... ....θθ........θθ.... ξξξ..............οοο
        ξξξ......θθθ.....οοο .........θθθ........ .........θθθ........""")),
    "corado": (12, 26, _g("""ππππππ...........ππππππ ρπρπρπ...........ρπρπρπ ππππππ...........ππππππ""")),
    "vapor0": (16, 3, _g(""".σ......σ......σ σ......σ......σ. σ......σ......σ. .σ......σ......σ .σ......σ......σ
        .σ......σ......σ σ......σ......σ. σ......σ......σ.""")),
    "vapor1": (16, 2, _g("""σ......σ......σ. .σ......σ......σ .σ......σ......σ σ......σ......σ. σ......σ......σ.
        σ......σ......σ. .σ......σ......σ .σ......σ......σ""")),
    "vapor2": (16, 3, _g("""σ......σ......σ. .σ......σ......σ .σ......σ......σ σ......σ......σ. σ......σ......σ.
        σ......σ......σ. .σ......σ......σ .σ......σ......σ""")),
    "transborda0": (13, 17, _g("""μμμμμμμμμ...........μμ .μμ....μμμμμμμμμμμ..μμ .μμ....μμ...........μμ .μμ....νν...........μμ
        .μμ....νν...........μμ .νν.................μμ .νν.................μμ ....................μμ
        ....................νν ....................νν""")),
    "transborda1": (13, 17, _g("""μμμμμμμμμ...........μμ .μμ....μμμμμμμμμμμ..μμ .μμ....μμ...........μμ .μμ....μμ...........μμ
        .μμ....μμ...........μμ .μμ....νν...........μμ .μμ....νν...........μμ .νν.................μμ
        .νν.................μμ ....................μμ ....................νν ....................νν""")),
    "transborda2": (8, 17, _g(""".....μμμμμμμμμ...........μμ.... ......μμ....μμμμμμμμμμμ..μμ....
        ......μμ....μμ...........μμ.... ......μμ....μμ...........μμ....
        ......μμ....μμ...........μμ.... ......μμ....μμ...........μμ....
        ......μμ....μμ...........μμ.... ......μμ....νν...........μμ....
        ......μμ....νν...........μμ.... ......νν.................μμ....
        ......νν.................μμ.... .........................μμ....
        .........................νν.... .........................νν....
        ............................... ...............................
        ............................... ...............................
        μ.............................μ μμμμμμμμ....................μμμ
        .......μ.................μμμ... .........................μ.....""")),
    "biscoito0": (17, 0, _g("""τυυυυυυυυυυυτ τυυυυυυυυυυυτ τυυυυυφυυφυυτ τυυφυυυυυυυυτ .τυυχυυυυυυτ. ..τυυυυυυυτ..
        ...τυυυυυτ... ....τττττ....""")),
    "biscoito1": (17, 0, _g("""....τττττ.... ...τυυυυυτ... ..τυυυυυυυτ.. .τυυυχυυφυυτ. τυυυφυυυυυυυτ τυυυυυυυυυυυτ
        τυυυυυυυυυυυτ τυυυυυφυυφυυτ τυυφυυυυυυυυτ .τυυχυυυυυυτ. ..τυυυυυυυτ.. ...τυυυυυτ...
        ....τττττ....""")),
    "biscoito2": (17, 5, _g("""....τττττ.... ...τυυυυυτ... ..τυυυυυυυτ.. .τυυυχυυφυυτ. τυυυφυυυυυυυτ τυυυυυυυυυυυτ
        τυυυυυυυυυυυτ τυυυυυφυυφυυτ τυυφυυυυυυυυτ .τυυχυυυυυυτ. ννννννννννννν ..μμμμμμμμμ..""")),
    "biscoito3": (17, 8, _g("""....τττττ.... ...τυυυυυτ... ..τυυυυυυυτ.. .τυυυχυυφυυτ. τυυυφυυυυυυυτ τυυυυυυυυυυυτ
        τυυυυυυυυυυυτ ννννννννννννν ..μμμμμμμμμ..""")),
    "biscoito4": (17, 11, _g("""....τττττ.... ...τυυυυυτ... ..τυυυυυυυτ.. .τυυυχυυφυυτ. ννννννννννννν ..μμμμμμμμμ..""")),
    "respingo": (14, 7, _g("""..ν................. ..ν................. ...................ν ν..................ν
        ν...............ν... ................ν...""")),
}

SERVIDOR = {
    "cabo": (35, 18, _g("""........ψ.ψ.. .......ψωψωψ. .......ψωψωψ. ......ψΓΓΓΓΓψ ......ψΓΓΓΓΓψ ......ψΓΓΓΓΓψ
        ......ψΓΓΓΓΓψ ......ψΓΓΓΓΓψ .......ψψΔψψ. ........ψΔψ.. ........ψΔψ.. ........ψΔψ..
        ........ψΔψ.. ........ψΔψ.. .......ψΔψ... .ψψψψψψΔψ.... ψΔΔΔΔΔΔψ..... .ψψψψψψ......""")),
    "pes0": (12, 37, _g(""".ψψψψψ...........ψψψψψ. ψΘΘΘΘΘψ.........ψΘΘΘΘΘψ ψΘΘΘΘΘψ.........ψΘΘΘΘΘψ
        ψΘΘΘΘΘψ.........ψΘΘΘΘΘψ .ψψψψψ...........ψψψψψ.""")),
    "pese": (12, 35, _g(""".ψψψψψ................. ψΘΘΘΘΘψ................ ψΘΘΘΘΘψ..........ψψψψψ.
        ψΘΘΘΘΘψ.........ψΘΘΘΘΘψ .ψψψψψ..........ψΘΘΘΘΘψ ................ψΘΘΘΘΘψ
        .................ψψψψψ.""")),
    "pesd": (12, 35, _g(""".................ψψψψψ. ................ψΘΘΘΘΘψ .ψψψψψ..........ψΘΘΘΘΘψ
        ψΘΘΘΘΘψ.........ψΘΘΘΘΘψ ψΘΘΘΘΘψ..........ψψψψψ. ψΘΘΘΘΘψ................
        .ψψψψψ.................""")),
    "gabinete": (9, 3, _g(""".ψψψψψψψψψψψψψψψψψψψψψψψψψψψ. ψΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛψ ψΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛΛψ
        ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ
        ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ
        ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ
        ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ
        ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ
        ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΞΠΠψ ψΛΛΞΠΠΠΠΠΠΠΠΠΠΠΘΠΘΠΘΠΘΠΘΠΞΠΠψ
        ψΛΛΞΠΠΠΠΠΠΠΠΠΠΠΘΠΘΠΘΠΘΠΘΠΞΠΠψ ψΛΛΞψψψψψψψψψψψψψψψψψψψψψΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ
        ψΛΛΞΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΞΠΠψ ψΛΛΞΠΠΠΠΠΠΠΠΠΠΠΘΠΘΠΘΠΘΠΘΠΞΠΠψ ψΛΛΞΠΠΠΠΠΠΠΠΠΠΠΘΠΘΠΘΠΘΠΘΠΞΠΠψ
        ψΛΛΞψψψψψψψψψψψψψψψψψψψψψΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΠΞΠΠψ
        ψΛΛΞΠΠΠΠΠΠΠΠΠΠΠΘΠΘΠΘΠΘΠΘΠΞΠΠψ ψΛΛΞΠΠΠΠΠΠΠΠΠΠΠΘΠΘΠΘΠΘΠΘΠΞΠΠψ ψΛΛΞψψψψψψψψψψψψψψψψψψψψψΞΠΠψ
        ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ ψΛΛΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΞΠΠψ .ψψψψψψψψψψψψψψψψψψψψψψψψψψψ.""")),
    "leds0": (14, 23, _g("""ΣΣ.ΣΣ.ΦΦ ........ ........ ........ ........ ΣΣ.ΨΨ.ΣΣ ........ ........ ........ ........
        ΦΦ.ΣΣ.ΣΣ""")),
    "leds1": (14, 23, _g("""ΣΣ.ΦΦ.ΣΣ ........ ........ ........ ........ ΨΨ.ΣΣ.ΣΣ ........ ........ ........ ........
        ΣΣ.ΣΣ.ΦΦ""")),
    "leds2": (14, 23, _g("""ΦΦ.ΣΣ.ΣΣ ........ ........ ........ ........ ΣΣ.ΣΣ.ΨΨ ........ ........ ........ ........
        ΣΣ.ΦΦ.ΣΣ""")),
    "leds3": (14, 23, _g("""ΣΣ.ΩΩ.ΣΣ ........ ........ ........ ........ ΩΩ.ΨΨ.ΩΩ ........ ........ ........ ........
        ΦΦ.ΩΩ.ΣΣ""")),
    "leds4": (14, 23, _g("""ΣΣ.ΩΩ.ΩΩ ........ ........ ........ ........ ΩΩ.ΩΩ.ΩΩ ........ ........ ........ ........
        ΩΩ.ΩΩ.ΩΩ""")),
    "leds5": (14, 23, _g("""ΩΩ.ΩΩ.ΩΩ ........ ........ ........ ........ ΣΣ.ΩΩ.ΩΩ ........ ........ ........ ........
        ΩΩ.ΩΩ.ΩΩ""")),
    "leds6": (14, 23, _g("""ΩΩ.ΩΩ.ΩΩ ........ ........ ........ ........ ΩΩ.ΩΩ.ΩΩ ........ ........ ........ ........
        ΣΣ.ΩΩ.ΩΩ""")),
    "leds7": (14, 23, _g("""бб.ΦΦ.бб ........ ........ ........ ........ ΦΦ.бб.бб ........ ........ ........ ........
        бб.бб.ΦΦ""")),
    "leds8": (14, 23, _g("""ΩΩ.ΩΩ.ΩΩ ........ ........ ........ ........ ΩΩ.ΩΩ.ΩΩ ........ ........ ........ ........
        ΩΩ.ΩΩ.ΩΩ""")),
    "leds9": (14, 23, _g("""ΦΦ.ΩΩ.ΩΩ ........ ........ ........ ........ ΩΩ.ΩΩ.ΩΩ ........ ........ ........ ........
        ΩΩ.ΩΩ.ΩΩ""")),
    "tela_feliz": (13, 7, _g("""ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘгΨΨΘΘΘΘΘΘΘгΨΨΘΘΘΘ
        ΘΘΘΘΨΨΨΘΘΘΘΘΘΘΨΨΨΘΘΘΘ ΘΘΘΘΨΨΨΘΘΘΘΘΘΘΨΨΨΘΘΘΘ ΘΘΘΘΨΨΨΘΘΘΘΘΘΘΨΨΨΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘддΘΘΘΨΘΘΘΘΘΨΘΘΘддΘΘ ΘΘΘΘΘΘΘΘΨΨΨΨΨΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ""")),
    "tela_pisca": (13, 7, _g("""ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΨΨΨΘΘΘΘΘΘΘΨΨΨΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘддΘΘΘΨΘΘΘΘΘΨΘΘΘддΘΘ ΘΘΘΘΘΘΘΘΨΨΨΨΨΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ""")),
    "tela_contente": (13, 7, _g("""ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘΘΘΘΨΘΘΘΘΘΘΘΘΘΨΘΘΘΘΘ ΘΘΘΘΨΘΨΘΘΘΘΘΘΘΨΘΨΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘддΘΘΘΨΘΘΘΘΘΨΘΘΘддΘΘ ΘΘΘΘΘΘΘΘΨΨΨΨΨΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ""")),
    "tela_surpreso": (13, 7, _g("""ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘгΨΨΘΘΘΘΘΘΘгΨΨΘΘΘΘ
        ΘΘΘΘΨΨΨΘΘΘΘΘΘΘΨΨΨΘΘΘΘ ΘΘΘΘΨΨΨΘΘΘΘΘΘΘΨΨΨΘΘΘΘ ΘΘΘΘΨΨΨΘΘΘΘΘΘΘΨΨΨΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘддΘΘΘΘΘΨΨΨΘΘΘΘΘддΘΘ ΘΘΘΘΘΘΘΘΘΨΘΨΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΨΨΨΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ""")),
    "tela_alivio": (13, 7, _g("""ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘΘΘΨΨΨΘΘΘΘΘΘΘΨΨΨΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘддΘΘΘΨΘΘΘΘΘΨΘΘΘддΘΘ ΘΘΘΘΘΘΘΘΨΨΨΨΨΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ""")),
    "tela_quente": (13, 7, _g("""ΞжжжжжжжжжжжжжжжжжжжΞ жжжжжжжжжжжжжжжжжжжжж жжжжжжжжжжжжжжжжжжжжж жжжжзжжжжжжжжжжжзжжжж
        жжжжжзжжжжжжжжжзжжжжж жжжжжжзжжжжжжжзжжжжжж жжжжжзжжжжжжжжжзжжжжж жжжжзжжжжжжжжжжжзжжжж
        жждджжжжжзззжжжжждджж жжжжжжжжжзжзжжжжжжжжж жжжжжжжжжзззжжжжжжжжж жжжжжжжжжжжжжжжжжжжжж
        ΞжжжжжжжжжжжжжжжжжжжΞ""")),
    "tela_quente2": (13, 7, _g("""ΞиииииииииииииииииииΞ иииииииииииииииииииии иииииииииииииииииииии иииизииииииииииизииии
        ииииизииииииииизиииии иииииизииииииизииииии ииииизииииииииизиииии иииизииииииииииизииии
        ииддииииизззиииииддии ииииииииизизиииииииии ииииииииизззиииииииии иииииииииииииииииииии
        ΞиииииииииииииииииииΞ""")),
    "tela_apagada": (13, 7, _g("""ΞлллллллллллллллллллΞ ллллллллллллллллллллл лллпппплллллллллллллл лллпллллллллллллллллл
        ллллллллллллллллллллл ллллллллллллллллллллл ллллллллллллллллллллл ллллллллллллллллллллл
        ллллллллллллллллллллл ллллллллллллллллллллл ллллллллллллллллллллл ллллллллллллллллллллл
        ΞлллллллллллллллллллΞ""")),
    "tela_barra0": (13, 7, _g("""ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΘΘ ΘΘΨΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΨΘΘ ΘΘΨΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΨΘΘ
        ΘΘΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ""")),
    "tela_barra1": (13, 7, _g("""ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΘΘ ΘΘΨΣΣΣΘΘΘΘΘΘΘΘΘΘΘΘΨΘΘ ΘΘΨΣΣΣΘΘΘΘΘΘΘΘΘΘΘΘΨΘΘ
        ΘΘΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ""")),
    "tela_barra2": (13, 7, _g("""ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΘΘ ΘΘΨΣΣΣΣΣΣΘΘΘΘΘΘΘΘΘΨΘΘ ΘΘΨΣΣΣΣΣΣΘΘΘΘΘΘΘΘΘΨΘΘ
        ΘΘΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ""")),
    "tela_barra3": (13, 7, _g("""ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΘΘ ΘΘΨΣΣΣΣΣΣΣΣΣΘΘΘΘΘΘΨΘΘ ΘΘΨΣΣΣΣΣΣΣΣΣΘΘΘΘΘΘΨΘΘ
        ΘΘΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ""")),
    "tela_barra4": (13, 7, _g("""ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΘΘ ΘΘΨΣΣΣΣΣΣΣΣΣΣΣΣΘΘΘΨΘΘ ΘΘΨΣΣΣΣΣΣΣΣΣΣΣΣΘΘΘΨΘΘ
        ΘΘΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ""")),
    "tela_barra5": (13, 7, _g("""ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΘΘ ΘΘΨΣΣΣΣΣΣΣΣΣΣΣΣΣΣΣΨΘΘ ΘΘΨΣΣΣΣΣΣΣΣΣΣΣΣΣΣΣΨΘΘ
        ΘΘΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΨΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ ΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘ
        ΞΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΘΞ""")),
    "suor0": (6, 9, _g("""..ф................................ ..ф..............................ф.
        .ффф.............................ф. ..ц.............................ффф
        .................................ц. ...................................
        ................................... ...................................
        ................................... ...................................
        ................................... .ф.................................
        .ф................................. ффф................................
        .ц.................................""")),
    "suor1": (6, 7, _g(""".................................ф. .................................ф.
        ................................ффф .................................ц.
        ................................... ..ф................................
        ..ф................................ .ффф...............................
        ..ц................................ ...................................
        ................................... ...................................
        ................................... ...................................
        ................................... ...................................
        .ф................................. .ф.................................
        ффф................................ .ц.................................""")),
}

CARCARA = {
    "cauda": (0, 24, _g(""".............Ю.... ...........ЮЮЯЮ... ..........ЮЯЯЯЯЮ.. ........ЮЮЯЯЯЯЯЮ..
        ......ЮЮЯЯЯЯЯЯЯЯЮ. .....ЮЯЯЯЯЯЯЯЯЯЯЮ. ...ЮЮЯЯЯЯЯàЯЯЯЯЯЯЮ ..ЮЯЯЯáЯЯàЯЯЯЯЯЮЮ.
        .ЮáááááЯЯЯЯàЯЯЮ... .ЮááááááЯЯЯЯЮЮ.... ЮáááááááЯЯЮЮ...... ЮááááááááЮ........
        .ЮЮááááЮЮ......... ...ЮЮáЮ........... .....Ю............""")),
    "pl": (22, 30, _g("""...ЮЮ..... ..ЮФФЮ.... ..ЮФФЮ.... ..ЮФФЮ.... ..ЮФФЮ.... ..ЮХФЮ.... ..ЮФФЮ.... ..ЮФХЮ....
        ..ЮФФЮ..Ю. .ЮЮФФЮЮЮФЮ ЮФФФФФФФФЮ .ЮЮЮЮЮЮЮЮ.""")),
    "pp": (17, 30, _g("""...ЮЮ..... ..ЮХХЮ.... ..ЮХХЮ.... ..ЮХХЮ.... ..ЮХХЮ.... ..ЮФХЮ.... ..ЮХХЮ.... ..ЮХФЮ....
        ..ЮХХЮ..Ю. .ЮЮХХЮЮЮХЮ ЮХХХХХХХХЮ .ЮЮЮЮЮЮЮЮ.""")),
    "pl_f": (24, 30, _g(""".ЮЮ....... ЮФФЮ...... ЮФФЮ...... .ЮФФЮ..... .ЮФФЮ..... .ЮХФЮ..... .ЮФФЮ..... ..ЮФХЮ....
        ..ЮФФЮ..Ю. .ЮЮФФЮЮЮФЮ ЮФФФФФФФФЮ .ЮЮЮЮЮЮЮЮ.""")),
    "pp_f": (19, 30, _g(""".ЮЮ....... ЮХХЮ...... ЮХХЮ...... .ЮХХЮ..... .ЮХХЮ..... .ЮФХЮ..... .ЮХХЮ..... ..ЮХФЮ....
        ..ЮХХЮ..Ю. .ЮЮХХЮЮЮХЮ ЮХХХХХХХХЮ .ЮЮЮЮЮЮЮЮ.""")),
    "pl_t": (20, 30, _g(""".....ЮЮ... ....ЮФФЮ.. ....ЮФФЮ.. ...ЮФФЮ... ...ЮФФЮ... ...ЮХФЮ... ...ЮФФЮ... ..ЮФХЮ....
        ..ЮФФЮ..Ю. .ЮЮФФЮЮЮФЮ ЮФФФФФФФФЮ .ЮЮЮЮЮЮЮЮ.""")),
    "pp_t": (15, 30, _g(""".....ЮЮ... ....ЮХХЮ.. ....ЮХХЮ.. ...ЮХХЮ... ...ЮХХЮ... ...ЮФХЮ... ...ЮХХЮ... ..ЮХФЮ....
        ..ЮХХЮ..Ю. .ЮЮХХЮЮЮХЮ ЮХХХХХХХХЮ .ЮЮЮЮЮЮЮЮ.""")),
    "pl_a": (24, 30, _g("""..Ю..... .ЮФЮЮ... ЮФФФФЮ.. .ЮФФФФЮ. .ЮФЮФЮЮ. ЮФФФФФФЮ .ЮЮЮЮЮФЮ ......Ю.""")),
    "pp_a": (19, 30, _g("""..Ю..... .ЮХЮЮ... ЮХХХХЮ.. .ЮХХХХЮ. .ЮХЮХЮЮ. ЮХХХХХХЮ .ЮЮЮЮЮХЮ ......Ю.""")),
    "corpo": (11, 11, _g("""...............ЮЮЮЮЮЮЮЮ.. ..............ЮЯЯЯЯЯЯЯЯЮ. .............ЮЮЯЯЯЯЯЯЯЯЮ.
        ...........ЮЮââЯЯЯЯЯЯЯЯЮ. ..........ЮâââââЯЯЯЯЯЯЯЮ. ........ЮЮââââââЯЯЯЯЯЯЯЯЮ
        ......ЮЮââââââââЯЯЯЯЯЯЯЯЮ .....ЮââââââââââЯЯЯâЯâЯâЮ ....ЮâââââââââââЯЯЯЯЯЯЯЯЮ
        ...ЮâââââââââââââЯâЯâЯâЮ. ...ЮâââââââââââââЯЯЯЯЯЯЮ. ..ЮââââââââââââââЯЯâЯâЯЮ.
        .ЮâââââââââââââââââЯЯЯЮ.. ЮââââââââââââââââââââЯЮ.. ЮâââââââââââââââââââââЮ..
        .ЮââââââââââââââââââââЮ.. .ЮâââââââââââââââââââЮ... ..ЮâââââââââââââââââЮ....
        ..ЮââââããããããããããâââЮ.... ...ЮЮââããããããããããââЮ..... .....ЮЮâããããããããââЮ......
        .......ЮããããããããЮЮ....... .......ЮããããããããЮ........ ........ЮЮЮЮЮЮЮЮ.........""")),
    "asa_fechada": (7, 15, _g("""..................Ю.... ................ЮЮâЮ... .............ЮЮЮâäââЮ..
        ...........ЮЮââääââââЮ. ..........ЮâââäâââââââЮ .........ЮââääâââââäââЮ
        ........ЮââäâââââääâââЮ ........ЮâââââââäââââЮ. .......ЮââââââääâââââЮ.
        ......ЮâââââääâââääââЮ. .....ЮâââââäâââääââââЮ. ....ЮââââââââääââââЮЮ..
        ...ЮâââââââääâââââЮ.... ...ЮâââââääâââââЮЮ..... ..ЮââáâââââââââЮ.......
        .ЮâááââáâââЮЮЮЮ........ ЮâáââááâЮЮЮ............ .ЮЮááЮЮЮ...............
        ...ЮЮ..................""")),
    "asa_solta": (6, 13, _g("""...................Ю.... ................ЮЮЮâЮ... ..............ЮЮâââââЮ..
        ...........ЮЮЮâââââââЮ.. ..........ЮâââââââäâââЮ. ..........ЮâââââääââââЮ.
        .........ЮâââââäâââââââЮ .........ЮâââääâââââäââЮ ........ЮâââäâââââääâââЮ
        ...ЮЮЮЮЮЮââââââââäââââЮ. ..ЮââââââââââââääâââââЮ. ...ЮâââââââââääâââääââЮ.
        ....ЮâââââââäâââääââââЮ. ....ЮЮââââââââääââââЮЮ.. ...ЮââââââââääâââââЮ....
        .ЮЮâââââââääâââââЮЮ..... ЮâââââáâââââââââЮ....... .ЮЮЮááââáâââââЮЮ........
        ..ЮáЮâááââââЮЮ.......... ...ЮááâââЮЮЮ............ ...ЮâââЮЮ...............
        ...ЮâЮЮ................. ....Ю...................""")),
    "asa_cima": (2, 1, _g("""....Ю...................... .ЮЮЮЯЮ..................... ЮЯáЯЯЯЮ....................
        ЮЯЯááЯЮ.................... ЮЯЯЯЯáЯЮ................... ЮáЯЯЯЯЯâЮ..................
        ЮЯááЯЯЯЯâЮ................. ЮЯЯЯáЯЯЯâЮ................. .ЮЯЯЯЯЯЯââЮ................
        .ЮЯáЯЯЯЯâââЮ............... ..ЮЯááЯЯЯâäâЮЮ............. ..ЮЯЯЯáЯЯââäââЮ............
        ...ЮЯЯЯЯЯâââääâЮ........... ...ЮââââââââââäâЮЮ......... ....ЮââââââäâââäââЮ........
        .....ЮââââââääââääâЮЮЮ..... ......ЮâââââââäâââäâââЮЮЮЮ. ......ЮââââââââääâââââââââЮ
        .......ЮâââââââââääâââââââЮ ........ЮââââââââââäââââââЮ .........ЮâââââââââââââââЮ.
        ..........ЮЮâââââââââââââЮ. ............ЮЮâââââââââââЮ. ..............ЮЮâââââââââЮ.
        ................ЮЮâЮЮЮЮЮЮ.. ..................Ю........""")),
    "asa_meio": (0, 13, _g("""........Ю.................... ....ЮЮЮЮЯЮЮЮЮЮЮЮЮЮЮ.......... ЮЮЮЮЯЯЯЯЯââââââââââЮЮЮ.......
        ЯЯЯЯЯЯááЯЯââââââââââââЮЮЮ.... ЯááЯЯЯЯЯááâââââââââââââââЮЮЮ. ЯЯЯááЯЯЯЯЯЯäääââââââââââââââЮ
        ЯЯЯЯЯЯЯЯЯЯЯâââääääääââââââââЮ ЯЯЯááЯЯЯЯЯââââââââââäääâââââЮ ЯЯЯЯЯááЯЯЯââäääääââââââââââЮ.
        ЮЮЮЮЯЯЯЯЯââââââââääääääââââЮ. ....ЮЮЮЮЯââââââââââââââââââЮ. ........ЮЮЮЮЮââââââââââââââЮ.
        .............ЮЮЮЮЮâЮЮЮЮЮЮЮЮ.. ..................Ю..........""")),
    "asa_baixo": (3, 18, _g("""........................Ю. ...................ЮЮЮЮЮâЮ ..................ЮââââââЮ
        ................ЮЮâââââââЮ ...............ЮââââââââЮ. ..............ЮâââââäâââЮ.
        ............ЮЮââââääââäâЮ. ...........ЮââââääâââäâЮ.. ..........ЮâââääââââäââЮ..
        .........ЮâââäââââääââЮ... ........ЮââââââââäââââЮ... ........ЮâââââââäââââЮ....
        .......ЮâââââââäââââЮ..... ......ЮЯâââââââââââЮ...... .....ЮЯЯáââââââââЮЮ.......
        ....ЮЯЯЯЯááâââââЮ......... ....ЮáЯЯЯЯâáâââЮ.......... ...ЮЯЯááЯЯЯâââЮ...........
        ..ЮЯЯЯЯЯáЯЯЯâЮ............ ..ЮáЯЯЯЯЯЯЯЮЮ............. .ЮЯЯááЯЯЯâЮ...............
        .ЮЯЯЯЯáЯЮЮ................ ЮЯЯЯЯЯЯЮ.................. .ЮЮЮЮЮЮ...................""")),
    "cab_pe": (19, 2, _g("""........ЮЮЮЮЮЮЮЮ.......... ....ЮЮЮЮááááááááЮ......... ...ЮáááááááááááááЮ........
        .ЮЮáááááááááááááááЮ....... ЮáЮáááááááááááááááЮЮЮЮЮ... .ЮáááááááááááábááååææææЮ..
        ЮáЮááááááЯЯЯЯЯáХáååæææææЮ. .ЮЮááЮЮЮЯЯЯЯЯЯáááååææææææЮ ...ЮЮ..ЮЯЯЯЯЯЯåååååææææææЮ
        .......ЮЯЯЯЯЯЯçççççèèèèæèЮ .......ЮЯЯЯЯЯЯЯЯЯЯЮЮЮЮЮæèЮ .......ЮЯЯЯЯЯЯЯЯЯЯЮ....ЮЮ.
        .......ЮЯЯЯЯЯЯЯЯЮЮ........ ........ЮЮЮЮЮЯЮЮ.......... .............Ю............""")),
    "cab_pisca": (19, 2, _g("""........ЮЮЮЮЮЮЮЮ.......... ....ЮЮЮЮááááááááЮ......... ...ЮáááááááááááááЮ........
        .ЮЮáááááááááááááááЮ....... ЮáЮáááááááááááááááЮЮЮЮЮ... .ЮáááááááááááááååååææææЮ..
        ЮáЮááááááЯЯЯЯЯáááååæææææЮ. .ЮЮááЮЮЮЯЯЯЯЯЯåååååææææææЮ ...ЮЮ..ЮЯЯЯЯЯЯåååååææææææЮ
        .......ЮЯЯЯЯЯЯçççççèèèèæèЮ .......ЮЯЯЯЯЯЯЯЯЯЯЮЮЮЮЮæèЮ .......ЮЯЯЯЯЯЯЯЯЯЯЮ....ЮЮ.
        .......ЮЯЯЯЯЯЯЯЯЮЮ........ ........ЮЮЮЮЮЯЮЮ.......... .............Ю............""")),
    "cab_canta": (19, 2, _g("""........ЮЮЮЮЮЮЮЮ.......... ....ЮЮЮЮááááááááЮ......... ...ЮáááááááááááááЮ........
        .ЮЮáááááááááááááááЮ....... ЮáЮáááááááááááááááЮЮЮЮЮ... .ЮáááááááááááábááååææææЮ..
        ЮáЮááááááЯЯЯЯЯáХáååæææææЮ. .ЮЮááЮЮЮЯЯЯЯЯЯáááååææææææЮ ...ЮЮ..ЮЯЯЯЯЯЯåååååææææææЮ
        .......ЮЯЯЯЯЯЯçççççééèèæèЮ .......ЮЯЯЯЯЯЯЯЯЯЯЮèЮééæèЮ .......ЮЯЯЯЯЯЯЯЯЯЯèèèèèЮЮ.
        .......ЮЯЯЯЯЯЯЯЯЮЮЮЮЮèЮ... ........ЮЮЮЮЮЯЮЮ.....Ю.... .............Ю............""")),
    "cab_cima": (19, 2, _g("""........ЮЮЮЮЮЮЮЮ.......... ....ЮЮЮЮááááááááЮ......... ...ЮáááááááááááááЮ........
        .ЮЮáááááááááááááááЮ....... ЮáЮáááááááááááááááЮЮЮЮЮ... .ЮáááááááááááááХbååææææЮ..
        ЮáЮááááááЯЯЯЯЯáááååæææææЮ. .ЮЮááЮЮЮЯЯЯЯЯЯáááååææææææЮ ...ЮЮ..ЮЯЯЯЯЯЯåååååææææææЮ
        .......ЮЯЯЯЯЯЯçççççèèèèæèЮ .......ЮЯЯЯЯЯЯЯЯЯЯЮЮЮЮЮæèЮ .......ЮЯЯЯЯЯЯЯЯЯЯЮ....ЮЮ.
        .......ЮЯЯЯЯЯЯЯЯЮЮ........ ........ЮЮЮЮЮЯЮЮ.......... .............Ю............""")),
    "cab_volta": (5, 2, _g("""..........ЮЮЮЮЮЮЮЮ........ .........ЮááááááááЮЮЮЮ.... ........ЮáááááááááááááЮ...
        .......ЮáááááááááááááááЮЮ. ...ЮЮЮЮЮáááááááááááááááЮáЮ ..ЮææææååååáááááááááááááЮ.
        .ЮæææææååáááЯЯЯЯЯááááááЮáЮ ЮææææææåååååЯЯЯЯЯЯЮЮЮááЮЮ. ЮææææææåååååЯЯЯЯЯЯЮ..ЮЮ...
        ЮèæèèèèçççççЯЯЯЯЯЯЮ....... ЮèæЮЮЮЮЮЯЯЯЯЯЯЯЯЯЯЮ....... .ЮЮ....ЮЯЯЯЯЯЯЯЯЯЯЮ.......
        ........ЮЮЯЯЯЯЯЯЯЯЮ....... ..........ЮЮЯЮЮЮЮЮ........ ............Ю.............""")),
    "cab_tras": (18, 0, _g(""".......ЮèèææЮ..Ю.. ......ЮèæææЮ..ЮèЮ. ......ЮææææЮ.ЮéèЮ. ......ЮææææЮЮéèèèЮ
        ......ЮæææææéèèèèЮ ....ЮЮЮåååååèèèèЮ. ...ЮáááååååååèèЮ.. ..ЮááááååååååèЮ...
        ..ЮááááåáååççЯЯЮ.. .ЮááááááХáçЯЯЯЯЯЮ. .ЮááááááЯЯЯЯЯЯЯЯЮ. ЮáááááááЯЯЯЯЯЯЯЯЮ.
        .ЮááááááЯЯЯЯЯЯЯЯЯЮ ЮáááááááЯЯЯЯЯЯЯЯЯЮ .ЮЮááááááЯЯЯЯЯЯЯЯЮ ...ЮáááááЯЯЯЯЯЯЯЮ.
        ....ЮáááááЯЯЯЯЯЮ.. ...ЮáЮЮЯЯЯЯЯЯЯЮ... ....Ю..ЮЮЮЮЮЮЮ....""")),
    "cab_tras2": (18, 0, _g(""".......ЮèèææЮ..... ......ЮèæææЮ...... ......ЮææææЮ...... ......ЮææææЮ......
        ......ЮæææææЮ..... ....ЮЮЮåååååЮ..... ...ЮáááååååååЮ.... ..ЮááááååååååçЮ...
        ..ЮááááåáååççЯЯЮ.. .ЮááááááХáçЯЯЯЯЯЮ. .ЮááááááЯЯЯЯЯЯЯЯЮ. ЮáááááááЯЯЯЯЯЯЯЯЮ.
        .ЮááááááЯЯЯЯЯЯЯЯЯЮ ЮáááááááЯЯЯЯЯЯЯЯЯЮ .ЮЮááááááЯЯЯЯЯЯЯЯЮ ...ЮáááááЯЯЯЯЯЯЯЮ.
        ....ЮáááááЯЯЯЯЯЮ.. ...ЮáЮЮЯЯЯЯЯЯЯЮ... ....Ю..ЮЮЮЮЮЮЮ....""")),
    "corpo_baixo": (11, 13, _g(""".............Ю........... ...........ЮЮâЮЮЮЮЮЮЮ.... ..........ЮââââââââââЮ...
        ........ЮЮâââââââââââЮ... ......ЮЮââââââââââââââЮ.. .....ЮâââââââââââЯЯЯЯЯЯЮ.
        ....ЮââââââââââââЯЯЯЯЯЯЮ. ...ЮâââââââââââââЯâЯâЯâЯЮ ...ЮâââââââââââââЯЯЯЯЯЯЮ.
        ..ЮââââââââââââââЯЯâЯâЯЮ. .ЮâââââââââââââââââЯЯЯЮ.. ЮââââââââââââââââââââЯЮ..
        ЮâââââââââââââââââââââЮ.. .ЮââââââââââââââââââââЮ.. .ЮâââââââââââââââââââЮ...
        ..ЮâââââââââââââââââЮ.... ..ЮââââããããããããããâââЮ.... ...ЮЮââããããããããããââЮ.....
        .....ЮЮâããããããããââЮ...... .......ЮããããããããЮЮ....... .......ЮããããããããЮ........
        ........ЮЮЮЮЮЮЮЮ.........""")),
    "pesc_baixo": (26, 15, _g(""".......Ю........ .ЮЮЮЮЮЮЯЮ....... ЮЯЯЯЯЯЯЯЯЮ...... ЮЯЯЯЯЯЯЯЯЮ...... ЮЯЯЯЯЯЯЯЯЯЮ.....
        .ЮЯЯЯЯЯЯЯЯЯЮ.... .ЮЯЯЯЯЯЯЯЯЯЮ.... .ЮЯЯЯЯЯЯЯЯЯЯЮ... .ЮЯЯЯЯЯЯЯЯЯЯЯЮ.. ..ЮЯЯЯЯЯЯЯЯЯЯЯЮ.
        ...ЮЯЯЯЯЯЯЯЯЯЯЮ. ....ЮЯЯЯЯЯЯЯЯЯЯЮ ....ЮЯЯЯЯЯЯЯЯЯЮ. .....ЮЯЯЯЯЯЯЯЯЮ. ......ЮЯЯЯЯЯЯЮ..
        .......ЮЮЮЮЮЯЮ.. ............Ю...""")),
    "pesc_tras": (24, 14, _g(""".ЮЮЮЮЮЮЮЮ.. ЮЯЯЯЯЯЯЯЯЮ. .ЮЯЯЯЯЯЯЯЮ. .ЮЯЯЯЯЯЯЯЮ. ..ЮЯЯЯЯЯЯЯЮ ..ЮЯЯЯЯЯЯЯЮ ...ЮЮЮЮЮЮЯЮ
        .........Ю.""")),
    "pesc_ajeita": (25, 13, _g(""".Ю........ ЮЯЮЮЮЮЮ... ЮЯЯЯЯЯЯЮ.. ЮЯЯЯЯЯЯЮ.. .ЮЯЯЯЯЯЯЮ. .ЮЯЯЯЯЯЯЮ. .ЮЯЯЯЯЯЯЯЮ .ЮЯЮЮЮЮЮЮ.
        ..Ю.......""")),
}

CLICK = {
    "cabo": (22, 0, _g(""".êêêêêêêêê............ êëëëëëëëëëêêêê........ êëêêêêêêêêëëëëêê...... êëê.......êêêêëëê.....
        êëê...........êêëê.... .ê.............êëê.... ................êëê... ................êëê...
        .................êëê.. .................êëê.. .................êëê.. .................êëê..
        ..................êëê. ..................êëê. ..................êëê. ..................êëê.
        ..................êëê. ..................êëê. ..................êëê. ..................êëê.
        ..................êëê. ..................êëê. ..................êëê. ..................êëê.
        ..................êëê. ..................êëê. ..................êëê. ..................êëê.
        ..................êëê. ..................êëê. ..................êëê. ...................êëê
        ...................êëê ...................êëê ....................ê.""")),
    "cabo2": (22, 0, _g(""".êêêëëëëëêêêê.......... êëëëêêêêêëëëëêêê....... êëêê.....êêêêëëëê......
        êëê..........êêêëê..... êëê.............êëê.... .ê...............êëê...
        .................êëê... ..................êëê.. ...................êëê.
        ...................êëê. ...................êëê. ...................êëê.
        ...................êëê. ....................êëê ....................êëê
        ....................êëê ....................êëê ....................êëê
        ....................êëê ....................êëê ....................êëê
        ....................êëê ...................êëê. ...................êëê.
        ...................êëê. ...................êëê. ...................êëê.
        ...................êëê. ...................êëê. ...................êëê.
        ...................êëê. ...................êëê. ...................êëê.
        ...................êëê. ....................ê..""")),
    "cabo_caido": (22, 2, _g("""....êêêê................ ..êêëëëëêêêê............ .êëëêêêêëëëëê...........
        êëêê....êêêêëê.......... .ê..........êëê......... .............êëê........
        ..............êëê....... ...............êëê...... ...............êëê......
        ...............êëê...... ................êëê..... ................êëê.....
        ................êëê..... ................êëê..... .................êëê....
        .................êëê.... .................êëê.... .................êëê....
        .................êëê.... .................êëê.... .................êëê....
        .................êëê.... .................êëê.... .................êëê....
        .................êëê.... .................êëê.... .................êëê....
        .................êëê.... .................êëê.... .................êëê....
        .................êëê.... ..................êëê... ..................êëê...
        ...................êëê.. ...................êëê.. ....................êëê.
        ....................êëê. .....................êëê ......................ê.""")),
    "usb": (39, 32, _g(""".êêêêê. êìììììê êììíììê êììíììê êììíììê êìììììê .êîîîê. .êîêîê. .êîîîê. ..êêê..""")),
    "usb_caido": (42, 36, _g(""".êêêê... êììììêê. êìííìîîê êììììîîê êììììîîê .êêêêêê.""")),
    "pes": (13, 37, _g(""".êêêêêê........êêêêêê. êППППППê......êППППППê êППППППê......êППППППê êППППППê......êППППППê
        .êêêêêê........êêêêêê.""")),
    "corpo": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "pisca": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "feliz": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïóïïïïïïïïïïïïóïïïïïòòê êïñïïïïóïóïïïïïïïïïïóïóïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "ooo": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïïïóóóïïïïïïôôïïòòê
        êïñïïïïïïïïïïïóóóïïïïïïïïïïòòê êïñïïïïïïïïïïïóóóïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "clica_e": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êííííííííêðððððððê......
        ....êêíííííííííêððððððððêê.... ...êííññííííêêêêêêððððððððê... ...êíñííííííêììììêððððððððê...
        ..êíííííííííêííííêðððððððððê.. .êííííííííííêììììêððððððððððê. .êííííííííííêííííêððððððòðððê.
        êïííííííííííêììììêððððððòðððïê êïííííííííííêííííêðððððððòððïê êïííííííííííêêêêêêðððððððòððïê
        êïíííííííííííííêððððððððððððòê êïíííííííííííííêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "clica_d": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêíííííííê......
        ....êêðððððððððêííííííííêê.... ...êððññððððêêêêêêííííííííê... ...êðñððððððêììììêííííííííê...
        ..êðððððððððêííííêíííííííííê.. .êððððððððððêììììêííííííííííê. .êððððððððððêííííêííííííòíííê.
        êïððððððððððêììììêííííííòíííïê êïððððððððððêííííêíííííííòííïê êïððððððððððêêêêêêíííííííòííïê
        êïðððððððððððððêííííííííííííòê êïðððððððððððððêííííííííííííòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "roda0": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "roda1": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "roda2": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïóïïïïïïïïïïïïóïïïïïòòê êïñïïïïóïóïïïïïïïïïïóïóïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "incl_a": (9, 4, _g("""..........êêêêêêêêêêêê......... ........êêïïïïïïêïïïïïêê.......
        .......êððððððððêðððððððê...... .....êêðððððððððêððððððððêê....
        ....êððññððððêêêêêêððððððððê... ....êðñððððððêííííêððððððððê...
        ...êðððððððððêììììêðððððððððê.. ..êððððððððððêííííêððððððððððê.
        ..êððððððððððêììììêððððððòðððê. .êïððððððððððêííííêððððððòðððïê
        .êïððððððððððêììììêðððððððòððïê .êïððððððððððêêêêêêðððððððòððïê
        .êïðððððððððððððêððððððððððððòê .êïðððððððððððððêððððððððððððòê
        .êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê .êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê
        .êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê .êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê. êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê.
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê. êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê.
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê. êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê.
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê. êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê.
        êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê. êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê.
        .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê..
        ..êïïñïïïïïïøøøøøøïïïïïïòïïê... ...êïñïïïïïïïùùùùïïïïïïïòïê....
        ...êïïïïïïïïïïïïïïïïïïïòïïê.... ....êêïïïïïïïïïïïïïïïïïïêê.....
        ......êïïïïïïïïïïïïïïïïê....... ......êòòòòòòòòòòòòòòòòê.......
        .......êêêêêêêêêêêêêêêê........""")),
    "incl_b": (9, 4, _g("""..........êêêêêêêêêêêê......... ........êêïïïïïïêïïïïïêê.......
        .......êððððððððêðððððððê...... .....êêðððððððððêððððððððêê....
        ....êððññððððêêêêêêððððððððê... ....êðñððððððêííííêððððððððê...
        ...êðððððððððêììììêðððððððððê.. ..êððððððððððêííííêððððððððððê.
        ..êððððððððððêììììêððððððòðððê. .êïððððððððððêííííêððððððòðððïê
        .êïððððððððððêììììêðððððððòððïê .êïððððððððððêêêêêêðððððððòððïê
        .êïðððððððððððððêððððððððððððòê .êïðððððððððððððêððððððððððððòê
        .êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê .êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê
        .êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê .êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê. êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê.
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê. êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê.
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê. êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê.
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê. êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê.
        êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê. êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê.
        .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê..
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê... ...êïñïïïïïïïööööïïïïïïïòïê....
        ...êïïïïïïïïïïïïïïïïïïïòïïê.... ....êêïïïïïïïïïïïïïïïïïïêê.....
        ......êïïïïïïïïïïïïïïïïê....... ......êòòòòòòòòòòòòòòòòê.......
        .......êêêêêêêêêêêêêêêê........""")),
    "luz": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïøøøøøøïïïïïïòïïê.. ...êïñïïïïïïïùùùùïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "dorme": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïúúúúúúïïïïïïòïïê.. ...êïñïïïïïïïûûûûïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "esq": (3, 26, _g("""......ê. .....êëê ....êëê. ...êëê.. ..êëê... ..êëê... .êëê.... êíííê... êíííê... êíííê...
        .êêê....""")),
    "esq_alto": (2, 15, _g(""".êêê..... êíííê.... êíííê.... êíííê.... .êëê..... .êëê..... .êëê..... ..êëê.... ..êëêê...
        ...êëëê.. ....êêëê. ......êëê .......ê.""")),
    "dir": (37, 24, _g("""....êêê..... .êêêëëëê.... êëëëêêêëê... .êêê...êëêê. .......êíííê .......êíííê .......êíííê
        ........êêê.""")),
    "acena": (37, 12, _g("""........êêê. .......êíííê .......êíííê .......êíííê ........êêê. ........êëê. ........êëê.
        .......êëê.. .......êëê.. ......êëê... ....êêëëê... ..êêëëêê.... .êëëêê...... êëêê........
        .ê..........""")),
    "acena2": (37, 15, _g(""".........êêê. ........êíííê ........êíííê ........êíííê .........êëê. ........êëê..
        ........êëê.. ......êêëê... ...êêêëëê.... .êêëëëêê..... êëëêêê....... .êê..........""")),
    "estende": (37, 27, _g(""".ê.......... êëêê........ .êëëêê...... ..êêëëê..... ....êêëê.... ......êëê... .......êëêê.
        .......êíííê .......êíííê .......êíííê ........êêê.""")),
    "agarra": (35, 0, _g("""........êíííê ........êíííê ........êíííê ........êëêê. ........êëê.. .......êëê...
        .....êêëê.... ....êëëê..... ..êêëêê...... .êëëê........ êëêê......... .ê...........""")),
    "olha-1-1": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïbbóïïïïïïïïïïbbóïïïïïòòê
        êïñïïïóóóïïïïïïïïïïóóóïïïïïòòê êïñïïïóóóïïïïïïïïïïóóóïïïïïòòê êïñïïïóóóïïïïïïïïïïóóóïïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "olha-10": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïbbóïïïïïïïïïïbbóïïïïïòòê êïñïïïóóóïïïïïïïïïïóóóïïïïïòòê êïñïïïóóóïïïïïïïïïïóóóïïïïïòòê
        êïñïïïóóóïïïïïïïïïïóóóïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "olha-11": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïbbóïïïïïïïïïïbbóïïïïïòòê êïñïïïóóóïïïïïïïïïïóóóïïïïïòòê
        êïñïïïóóóïïïïïïïïïïóóóïïïïïòòê êïñïïïóóóïïïïïïïïïïóóóïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "perto-1": (8, 4, _g(""".........êêêêêêêêêêêê.......... .......êêïïïïïïêïïïïïêê........
        ......êððððððððêðððððððê....... ....êêðððððððððêððððððððêê.....
        ...êððññððððêêêêêêððððððððê.... ...êðñððððððêííííêððððððððê....
        ..êðððððððððêììììêðððððððððê... .êððððððððððêííííêððððððððððê..
        .êððððððððððêììììêððððððòðððê.. êïððððððððððêííííêððððððòðððïê.
        êïððððððððððêììììêðððððððòððïê. êïððððððððððêêêêêêðððððððòððïê.
        êïðððððððððððððêððððððððððððòê. êïðððððððððððððêððððððððððððòê.
        êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê. êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê.
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê. êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê.
        .êïñïïïbbóïïïïïïïïïïbbóïïïïïòòê .êïñïïïóóóïïïïïïïïïïóóóïïïïïòòê
        .êïñïïïóóóïïïïïïïïïïóóóïïïïïòòê .êïñïïïóóóïïïïïïïïïïóóóïïïïïòòê
        .êïñüýüüïïïïïïïïïïïïïïïüýüüïòòê .êïñüüüüïïïïïóïïïïïóïïïüüüüïòòê
        .êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê .êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê
        .êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê .êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê
        ..êïïñïïïïïïïïïïïïïïïïïïïïòïïê. ..êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ...êïïñïïïïïïõõõõõõïïïïïïòïïê.. ....êïñïïïïïïïööööïïïïïïïòïê...
        ....êïïïïïïïïïïïïïïïïïïïòïïê... .....êêïïïïïïïïïïïïïïïïïïêê....
        .......êïïïïïïïïïïïïïïïïê...... .......êòòòòòòòòòòòòòòòòê......
        ........êêêêêêêêêêêêêêêê.......""")),
    "olha0-1": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "olha00": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "olha01": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "perto0": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïbbóïïïïïïïïïïbbóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñüýüüïïïïïïïïïïïïïïïüýüüïòòê êïñüüüüïïïïïóïïïïïóïïïüüüüïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "olha1-1": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïbbóïïïïïïïïïïbbóïïïòòê
        êïñïïïïïóóóïïïïïïïïïïóóóïïïòòê êïñïïïïïóóóïïïïïïïïïïóóóïïïòòê êïñïïïïïóóóïïïïïïïïïïóóóïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "olha10": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïïbbóïïïïïïïïïïbbóïïïòòê êïñïïïïïóóóïïïïïïïïïïóóóïïïòòê êïñïïïïïóóóïïïïïïïïïïóóóïïïòòê
        êïñïïïïïóóóïïïïïïïïïïóóóïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "olha11": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïbbóïïïïïïïïïïbbóïïïòòê êïñïïïïïóóóïïïïïïïïïïóóóïïïòòê
        êïñïïïïïóóóïïïïïïïïïïóóóïïïòòê êïñïïïïïóóóïïïïïïïïïïóóóïïïòòê êïñïôôïïïïïïóïïïïïóïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "perto1": (9, 4, _g("""..........êêêêêêêêêêêê......... ........êêïïïïïïêïïïïïêê.......
        .......êððððððððêðððððððê...... .....êêðððððððððêððððððððêê....
        ....êððññððððêêêêêêððððððððê... ....êðñððððððêííííêððððððððê...
        ...êðððððððððêììììêðððððððððê.. ..êððððððððððêííííêððððððððððê.
        ..êððððððððððêììììêððððððòðððê. .êïððððððððððêííííêððððððòðððïê
        .êïððððððððððêììììêðððððððòððïê .êïððððððððððêêêêêêðððððððòððïê
        .êïðððððððððððððêððððððððððððòê .êïðððððððððððððêððððððððððððòê
        .êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê .êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê
        .êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê .êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïïbbóïïïïïïïïïïbbóïïïòòê. êïñïïïïïóóóïïïïïïïïïïóóóïïïòòê.
        êïñïïïïïóóóïïïïïïïïïïóóóïïïòòê. êïñïïïïïóóóïïïïïïïïïïóóóïïïòòê.
        êïñüýüüïïïïïïïïïïïïïïïüýüüïòòê. êïñüüüüïïïïïóïïïïïóïïïüüüüïòòê.
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê. êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê.
        êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê. êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê.
        .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê..
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê... ...êïñïïïïïïïööööïïïïïïïòïê....
        ...êïïïïïïïïïïïïïïïïïïïòïïê.... ....êêïïïïïïïïïïïïïïïïïïêê.....
        ......êïïïïïïïïïïïïïïïïê....... ......êòòòòòòòòòòòòòòòòê.......
        .......êêêêêêêêêêêêêêêê........""")),
    "amor": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïЬЭïЬЬïïïïïïïïЬЭïЬЬïïïòòê êïñïïïЬЬЬЬЬïïïïïïïïЬЬЬЬЬïïïòòê êïñïïïïЬЬЬïïïïïïïïïïЬЬЬïïïïòòê
        êïñïïïïïЬïïïïïïïïïïïïЬïïïïïòòê êïñüýüüïïïïïïïïïïïïïïïüýüüïòòê êïñüüüüïïïïïóóóóóóóïïïüüüüïòòê
        êïñïïïïïïïïïïεεεεεïïïïïïïïïòòê êïñïïïïïïïïïïïóóóïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "amor_luz": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïЬЭïЬЬïïïïïïïïЬЭïЬЬïïïòòê êïñïïïЬЬЬЬЬïïïïïïïïЬЬЬЬЬïïïòòê êïñïïïïЬЬЬïïïïïïïïïïЬЬЬïïïïòòê
        êïñïïïïïЬïïïïïïïïïïïïЬïïïïïòòê êïñüýüüïïïïïïïïïïïïïïïüýüüïòòê êïñüüüüïïïïïóóóóóóóïïïüüüüïòòê
        êïñïïïïïïïïïïεεεεεïïïïïïïïïòòê êïñïïïïïïïïïïïóóóïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïøøøøøøïïïïïïòïïê.. ...êïñïïïïïïïùùùùïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "susto": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïbbbbïïïïïïïïïbbbbïïïòòê
        êïñïïïïbóóbïïïïïïïïïbóóbïïïòòê êïñïïïïbóóbïïïïïïïïïbóóbïïïòòê êïñïïïïbóóbïïïïïïïïïbóóbïïïòòê
        êïñïïïïbbbbïïïïïïïïïbbbbïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïïïóóóïïïïïïôôïïòòê
        êïñïïïïïïïïïïïóóóïïïïïïïïïïòòê êïñïïïïïïïïïïïóóóïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "riso": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïóïïïïïïïïïïïïóïïïïïòòê êïñïïïïóïóïïïïïïïïïïóïóïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñüýüüïïïïïïïïïïïïïïïüýüüïòòê êïñüüüüïïïïïóïïïïïóïïïüüüüïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "triste": (9, 4, _g(""".........êêêêêêêêêêêê......... .......êêïïïïïïêïïïïïêê....... ......êððððððððêðððððððê......
        ....êêðððððððððêððððððððêê.... ...êððññððððêêêêêêððððððððê... ...êðñððððððêííííêððððððððê...
        ..êðððððððððêììììêðððððððððê.. .êððððððððððêííííêððððððððððê. .êððððððððððêììììêððððððòðððê.
        êïððððððððððêííííêððððððòðððïê êïððððððððððêììììêðððððððòððïê êïððððððððððêêêêêêðððððððòððïê
        êïðððððððððððððêððððððððððððòê êïðððððððððððððêððððððððððððòê êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê
        êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïïóóïïïïïïïïïïóïïïïïïòòê êïñïïïïóïïïïïïïïïïïïïóóïïïïòòê
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïïïïbóóïïïïïïïïïïbóóïïïïòòê êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê
        êïñïïïïóóóïïïïïïïïïïóóóïïïïòòê êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê êïñïôôïïïïïïïïïïïïïïïïïôôïïòòê
        êïñïïïïïïïïïïóóóóóïïïïïïïïïòòê êïñïïïïïïïïïóïïïïïóïïïïïïïïòïê êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê
        êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê .êïïñïïïïïïïïïïïïïïïïïïïïòïïê. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê.. ...êïñïïïïïïïööööïïïïïïïòïê... ...êïïïïïïïïïïïïïïïïïïïòïïê...
        ....êêïïïïïïïïïïïïïïïïïïêê.... ......êïïïïïïïïïïïïïïïïê...... ......êòòòòòòòòòòòòòòòòê......
        .......êêêêêêêêêêêêêêêê.......""")),
    "treme_e": (8, 4, _g(""".........êêêêêêêêêêêê.......... .......êêïïïïïïêïïïïïêê........
        ......êððððððððêðððððððê....... ....êêðððððððððêððððððððêê.....
        ...êððññððððêêêêêêððððððððê.... ...êðñððððððêííííêððððððððê....
        ..êðððððððððêììììêðððððððððê... .êððððððððððêííííêððððððððððê..
        .êððððððððððêììììêððððððòðððê.. êïððððððððððêííííêððððððòðððïê.
        êïððððððððððêììììêðððððððòððïê. êïððððððððððêêêêêêðððððððòððïê.
        êïðððððððððððððêððððððððððððòê. êïðððððððððððððêððððððððððððòê.
        êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê. êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê.
        êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê. êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê.
        .êïñïïïЬЭïЬЬïïïïïïïïЬЭïЬЬïïïòòê .êïñïïïЬЬЬЬЬïïïïïïïïЬЬЬЬЬïïïòòê
        .êïñïïïïЬЬЬïïïïïïïïïïЬЬЬïïïïòòê .êïñïïïïïЬïïïïïïïïïïïïЬïïïïïòòê
        .êïñüýüüïïïïïïïïïïïïïïïüýüüïòòê .êïñüüüüïïïïïóóóóóóóïïïüüüüïòòê
        .êïñïïïïïïïïïïεεεεεïïïïïïïïïòòê .êïñïïïïïïïïïïïóóóïïïïïïïïïïòïê
        .êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê .êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê
        ..êïïñïïïïïïïïïïïïïïïïïïïïòïïê. ..êïïñïïïïïïïïïïïïïïïïïïïïòïïê.
        ...êïïñïïïïïïõõõõõõïïïïïïòïïê.. ....êïñïïïïïïïööööïïïïïïïòïê...
        ....êïïïïïïïïïïïïïïïïïïïòïïê... .....êêïïïïïïïïïïïïïïïïïïêê....
        .......êïïïïïïïïïïïïïïïïê...... .......êòòòòòòòòòòòòòòòòê......
        ........êêêêêêêêêêêêêêêê.......""")),
    "treme_d": (9, 4, _g("""..........êêêêêêêêêêêê......... ........êêïïïïïïêïïïïïêê.......
        .......êððððððððêðððððððê...... .....êêðððððððððêððððððððêê....
        ....êððññððððêêêêêêððððððððê... ....êðñððððððêííííêððððððððê...
        ...êðððððððððêììììêðððððððððê.. ..êððððððððððêííííêððððððððððê.
        ..êððððððððððêììììêððððððòðððê. .êïððððððððððêííííêððððððòðððïê
        .êïððððððððððêììììêðððððððòððïê .êïððððððððððêêêêêêðððððððòððïê
        .êïðððððððððððððêððððððððððððòê .êïðððððððððððððêððððððððððððòê
        .êïêêêêêêêêêêêêêêêêêêêêêêêêêêòê .êïïïïïïïïïïïïïïïïïïïïïïïïïïòòê
        .êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê .êïñïïïïïïïïïïïïïïïïïïïïïïïïòòê
        êïñïïïЬЭïЬЬïïïïïïïïЬЭïЬЬïïïòòê. êïñïïïЬЬЬЬЬïïïïïïïïЬЬЬЬЬïïïòòê.
        êïñïïïïЬЬЬïïïïïïïïïïЬЬЬïïïïòòê. êïñïïïïïЬïïïïïïïïïïïïЬïïïïïòòê.
        êïñüýüüïïïïïïïïïïïïïïïüýüüïòòê. êïñüüüüïïïïïóóóóóóóïïïüüüüïòòê.
        êïñïïïïïïïïïïεεεεεïïïïïïïïïòòê. êïñïïïïïïïïïïïóóóïïïïïïïïïïòïê.
        êïïïïïïïïïïïïïïïïïïïïïïïïïïïïê. êïïñïïïïïïïïïïïïïïïïïïïïïïòïïê.
        .êïïñïïïïïïïïïïïïïïïïïïïïòïïê.. .êïïñïïïïïïïïïïïïïïïïïïïïòïïê..
        ..êïïñïïïïïïõõõõõõïïïïïïòïïê... ...êïñïïïïïïïööööïïïïïïïòïê....
        ...êïïïïïïïïïïïïïïïïïïïòïïê.... ....êêïïïïïïïïïïïïïïïïïïêê.....
        ......êïïïïïïïïïïïïïïïïê....... ......êòòòòòòòòòòòòòòòòê.......
        .......êêêêêêêêêêêêêêêê........""")),
}

OBJETOS = {
    "borboleta0": (0, 0, _g("""..чч...чч.. .чшшчччшшч. чшщшшчшшщшч чшшшшчшшшшч .чшэчччэшч. .чэээчэээч. .чэээчэээч.
        ..чэчччэч.. ...ч.ч.ч...""")),
    "borboleta1": (2, 0, _g("""чшшчшшч чшшчшшч чшшчшшч чшшчшшч чшэчэшч .чэчэч. .чэчэч. ..ччч.. ...ч...""")),
    "copo": (0, 0, _g(""".ююююю. юbbbbbю юяяяяяю юяяяяяю юяаааяю юяаааяю юяаааяю юяяяяяю .ююююю.""")),
    "copo_torto": (0, 0, _g("""...ю...... ..юяюю.... ..юяяяююю. .юяяяяяяяю .юяяяяяяяю юяяаяяяяю. юяяааааяю. .юююяаяю..
        ....ююяю.. ......ю...""")),
    "copo_caido": (0, 0, _g(""".ююююююю..... юbяяяяяяюю... юbяяяяяяюаю.. юbяяяяяяююаю. юbяяяяяяюююю. юbяяяяяяааааю
        .ююююююююююю.""")),
    "mesinha": (0, 0, _g(""".ввввввввввв. вееееееееееев вееееееееееев .вёёвввввёёв. .вёёв...вёёв. .вёёв...вёёв.
        .вёёв...вёёв. .вёёв...вёёв. ..вв.....вв..""")),
    "novelo0": (0, 0, _g("""....ййй..... ..ййкккйй... .йкккккккй.. .ймкнннккй.. йккммккнккй. йкнккмккнкй. йкккккммккй.
        .йккккккмй.. .йкккккккййй ..ййкккйкккк ....ййй.йййй""")),
    "novelo1": (0, 0, _g("""....ййй..... ..ййкккйй... .йккнккмкй.. .йкнккмккй.. йккнккмкккй. йккнкмккккй. йккнмкккккй.
        .йккмккккййй .йкмкнкккйкк ..ййккнйккйй ....ййй.йй..""")),
    "tomada0": (0, 0, _g(""".ооооооооооооооооооооооооооооооо. оррррррррррррррррррррррррррррррро
        орсссссссссссссссссссссссссссссро оррррртттттттууууууутттттттррррро
        оррррртттттттууууууутттттттррррро оррррртттттттттттттттттттттррррро
        оррррртттттттттттттттттттттррррро оррррртттттттттттттттттттттррррро
        орηηηртттттттттттттттттттттрηηηро орηηηртттттттттттттттттттттрηηηро
        орηηηртттттттттттттттттттттрηηηро орххххтттттттттттттттттттттххххро
        оррррртттттттттттттттттттттррррро .ооооооооооооооооооооооооооооооо.""")),
    "tomada1": (0, 0, _g(""".ооооооооооооооооооооооооооооооо. оррррррррррррррррррррррррррррррро
        орсссссссссссссссссссссссссссссро оррррртттттттууууууутттттттррррро
        оррррртттттттууууууутттттттррррро оррррртттттттттттттттттттттррррро
        оррррртттттттттттттттттттттррррро оррррртттттттттттттттттттттррррро
        орΣΣΣртттттттттттттттттттттрηηηро орΣΣΣртттттттттттттттттттттрηηηро
        орΣΣΣртттттттттттттттттттттрηηηро орххххтттттттттттттттттттттххххро
        оррррртттттттттттттттттттттррррро .ооооооооооооооооооооооооооооооо.""")),
    "tomada2": (0, 0, _g(""".ооооооооооооооооооооооооооооооо. оррррррррррррррррррррррррррррррро
        орсссссссссссссссссссссссссссссро оррррртттттттууууууутттттттррррро
        оррррртттттттууууууутттттттррррро оррррртттттттттттттттттттттррррро
        оррррртттттттттттттттттттттррррро оррррртттттттттттттттттттттррррро
        орΣΣΣртттттттттттттттттттттръъъро орΣΣΣртттттттттттттттттттттръъъро
        орΣΣΣртттттттттттттттттттттръъъро орххххтттттттттттттттттттттххххро
        оррррртттттттттттттттттттттррррро .ооооооооооооооооооооооооооооооо.""")),
    "pacote0": (0, 0, _g(""".ыыыыыы. ыbььььbы ыьbььbьы ыььbbььы ыььььььы ыььььььы .ыыыыыы.""")),
    "pacote1": (0, 0, _g(""".ыыыыыы. ыbААААbы ыАbААbАы ыААbbААы ыААААААы ыААААААы .ыыыыыы.""")),
    "pacote2": (0, 0, _g(""".ыыыыыы. ыbББББbы ыБbББbБы ыББbbББы ыББББББы ыББББББы .ыыыыыы.""")),
    "bule0": (0, 0, _g(""".............ВВ......... ...........ВВλλВВ....... ..........ВГГλλГГВ.ВВ...
        ..........ВГГГГГГВВλλВ.. .........ВλззλλλλλВλλλВ. ........ВλзλλλλλλλλВВλλВ
        .......ВλλλλλλλλλλλλВВλλ .......ВλλλλλλλλλλλλВВλλ ....ВВВλλλλλλλλλλλλλВВλλ
        ...ВλλλλλλλλλλλλλλλλВВλλ .ВВλλλλλλλλλλλλλλλλλВВλλ ВλλλλλλВВλλλλλλλλλλВВλλВ
        .ВλλλВВ..ВλλλλλλλλВλλλВ. ..ВλВ.....ВВλλλλВВВλλВ.. ...В........ВВВВ...ВВ...""")),
    "bule1": (0, 0, _g(""".............ВВ......... ...........ВВλλВВ....... ..........ВГГλλГГВ.ВВ...
        ..........ВГГГГГГВВλλВ.. .........ВλззλλλλλВλλλВ. ........ВλзλλλλλλλλВВλλВ
        .......ВλλλλλλλλλλλλВВλλ .......ВλλλλλλλλλλλλВВλλ ....ВВВλλλλλλλλλλλλλВВλλ
        ...ВλλλλλλλλλλλλλλλλВВλλ .ВВλλλλλλλλλλλλλλλλλВВλλ ВλλλλλλВВλλλλλλλλλλВВλλВ
        .ВλλλВВ..ВλλλλλλλλВλλλВ. ..ВλВ.....ВВλλλλВВВλλВ.. .μμВ........ВВВВ...ВВ...
        .μμ..................... .νν..................... .μμ.....................
        .μμ..................... .μμ.....................""")),
    "bule2": (0, 0, _g(""".............ВВ......... ...........ВВλλВВ....... ..........ВГГλλГГВ.ВВ...
        ..........ВГГГГГГВВλλВ.. .........ВλззλλλλλВλλλВ. ........ВλзλλλλλλλλВВλλВ
        .......ВλλλλλλλλλλλλВВλλ .......ВλλλλλλλλλλλλВВλλ ....ВВВλλλλλλλλλλλλλВВλλ
        ...ВλλλλλλλλλλλλλλλλВВλλ .ВВλλλλλλλλλλλλλλλλλВВλλ ВλλλλλλВВλλλλλλλλλλВВλλВ
        .ВλλλВВ..ВλλλλλλλλВλλλВ. ..ВλВ.....ВВλλλλВВВλλВ.. .μμВ........ВВВВ...ВВ...
        .μμ..................... .μμ..................... .μμ.....................
        .νμ..................... .μν.....................""")),
    "ventilador0": (0, 0, _g(""".....ψψψψψ..... ....ψДДДДДψ.... ...ψДшшшшшДψ... ..ψДДшшшшшДДψ.. .ψДДДДшшшДДДДψ.
        ψДшДДДшшшДДДшДψ ψДшшшДΠΠΠДшшшДψ ψДшшшшΠΠΠшшшшДψ ψДшшшДΠΠΠДшшшДψ ψДшДДДшшшДДДшДψ
        .ψДДДДшшшДДДДψ. ..ψДДшшшшшДДψ.. ...ψДшшшшшДψ... ....ψДДДДДψ.... .....ψΞΞΞψ.....
        ...ψψψΞΞΞψψψ... ..ψΞΞΞΞΞΞΞΞΞψ.. ...ψψψψψψψψψ...""")),
    "ventilador1": (0, 0, _g(""".....ψψψψψ..... ....ψДДДДДψ.... ...ψшДДДДДДψ... ..ψДшшДДДДшДψ.. .ψДшшшДДДшшшшψ.
        ψДДДшшшДДшшДДДψ ψДДДДДΠΠΠшДДДДψ ψДДДДДΠΠΠДДДДДψ ψДДДДшΠΠΠДДДДДψ ψДДДшшшДшшшДДДψ
        .ψшшшшДДДшшшДψ. ..ψшшшДДДшшДψ.. ...ψшДДДДДшψ... ....ψДДДДДψ.... .....ψΞΞΞψ.....
        ...ψψψΞΞΞψψψ... ..ψΞΞΞΞΞΞΞΞΞψ.. ...ψψψψψψψψψ...""")),
    "mao": (1, 0, _g("""...ЕЕЕЕЕЕЕЕ. ..ЕЖЖЖЖББББЕ ..ЕЖЖЖЖББББЕ .ЕЕЖЖЖЖББББЕ ЕЖЖЖЖЖЖЖЖЖЕ. ЕЖЖЖЖЖЖЖЖЖЕ. ЕЖЖЖЖЖЖЖЖЕ..
        ЕЖЖЕЖЖЕЖЖЕ.. ЕЖЖЕЖЖЕЖЖЕ.. .ЕЕ.ЕЕ.ЕЕ...""")),
    "coracao": (0, 0, _g("""..ЗЗ.ЗЗ.. .ЗИИЗИИЗ. ЗИЙИИИИИЗ ЗИИИИИИИЗ .ЗИИИИИЗ. ..ЗИИИЗ.. ...ЗИЗ... ....З....""")),
    "minhoca0": (0, 1, _g(""".........К. ...К...ККЛК .ККМКККМММК КМММММММММК КМКККМКККК.""")),
    "minhoca1": (0, 1, _g("""..К.К....К. .КМКМК..КЛК КМММММКККМК МММКММММММК КМК.КМММКК.""")),
    "nota0": (0, 0, _g("""...НН... ..НООН.. ..НОНОН. ..НОННОН ..НОН.Н. .ННОН... НОООН... НОООН... НОООН... .ННН....""")),
    "nota1": (0, 0, _g(""".....Н. ..ННН:Н .Н::::Н .Н:НН:Н .Н:НН:Н .Н:НН:Н .Н:Н::Н Н::Н::Н Н::ННН. .НН....""")),
    "clic": (0, 1, _g(""".bbb.b...bbb.bbb. bПППbПb.bПППbПППb bПbbbПb..bПbbПbb. bПb.bПb..bПbbПb.. bПbbbПbb.bПbbПbb.
        bПППbПППbПППbПППb .bbb.bbb.bbb.bbb.""")),
    "seta0": (0, 0, _g(""".Р.......... Р:РР........ Р:::РР...... Р:С:::Р..... Р:С::::РР... Р:С::::::РР. Р:С::::::::Р
        Р:С::::РРРР. Р::::::Р.... Р::РР:::Р... Р:Р.Р:::Р... .Р...Р:::Р.. ......РРР...""")),
    "seta1": (0, 0, _g(""".Р.......... РТРР........ РТТТРР...... РТСТТТР..... РТСТТТТРР... РТСТТТТТТРР. РТСТТТТТТТТР
        РТСТТТТРРРР. РТТТТТТР.... РТТРРТТТР... РТР.РТТТР... .Р...РТТТР.. ......РРР...""")),
    "pasta": (0, 1, _g(""".УУУУУУ........ УФФФФФФУ....... УФФФФФФУУУУУУУ. УХХХХХХХХХХХХХУ УХЦЦЦЦЦЦЦЦЦЦЦХУ
        УХХХХХХХХХХХХХУ УХХХХХХХХХХХХХУ УХХХХХХХХХХХХХУ УХХХХХХХХХХХХХУ УХХХХХХХХХХХХХУ
        .УУУУУУУУУУУУУ.""")),
    "flor": (0, 0, _g(""".....Ч..... ....ЧШЧ.... ..ЧЧШШШЧЧ.. .ЧШЧЩЩЩЧШЧ. ЧШШШЩЩЩШШШЧ .ЧШЧЩЩЩЧШЧ. ..ЧШЧЧЧШЧ..
        .ЧШШШЪШШШЧ. ..ЧШЧЪЧШЧ.. ...ЧЧЪЧЧЪЧ. ....ЧЪЪЪЧ.. ....ЧЪЧЧ... ....ЧЪЧ.... ....ЧЪЧ....
        .....Ч.....""")),
    "placa": (0, 0, _g(""".222222222222222. 2ЫЫЫЫЫЫЫЫЫЫЫЫЫЫЫ2 2ЫЫЫЫЫЫЫЫЫЫЫЫЫЫЫ2 2ЫЫЫЬЬЬЫЫЫЬЬЬЫЫЫ2 2ЫЫЬЬЭЬЬЬЬЬЬЬЬЫЫ2
        2ЫЫЬЬЬЬЬЬЬЬЬЬЬЫЫ2 2ЫЫЫЬЬЬЬЬЬЬЬЬЫЫЫ2 2ЫЫЫЫЬЬЬЬЬЬЬЫЫЫЫ2 2ЫЫЫЫЫЬЬЬЬЬЫЫЫЫЫ2 2ЫЫЫЫЫЫЬЬЬЫЫЫЫЫЫ2
        2ЫЫЫЫЫЫЫЬЫЫЫЫЫЫЫ2 2ЫЫЫЫЫЫЫЫЫЫЫЫЫЫЫ2 2ЫЫЫЫЫЫЫЫЫЫЫЫЫЫЫ2 .222222ёёё222222. ......2ёёё2......
        ......2ёёё2...... ......2ёёё2...... ......2ёёё2...... .......222.......""")),
}

ONCA_CONTORNO = "0"
GATO_CONTORNO = "&"
CRIMPINHO_CONTORNO = ">"
CAFE_CONTORNO = "θ"
SERVIDOR_CONTORNO = "ψ"
CARCARA_CONTORNO = "Ю"
CLICK_CONTORNO = "ê"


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
    "'": "#/#/./././././", ":": "././#/./././#", ";": "../../.#/../../.#/.#/#.", ">": "#.../.#../..#./...#/..#./.#../#...", "&": ".##../#..#./#.#../.#.../#.#.#/#..#./.##.#",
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
        self.desenho = (pai, texto, larg, zoom)
        self.imagens = self.desenhar(marca)
        super().__init__(pai, image=self.imagens[0], bg=pai["bg"], bd=0, padx=0, pady=0,
                         highlightthickness=0, takefocus=1, cursor="hand2")
        self.acao = acao
        self.bind("<FocusIn>", lambda e: self.configure(image=self.imagens[1]))
        self.bind("<FocusOut>", lambda e: self.configure(image=self.imagens[0]))
        self.bind("<Enter>", lambda e: self.focus_set())
        self.bind("<ButtonRelease-1>", self.soltou)
        for tecla in ("<Return>", "<KP_Enter>", "<space>"):
            self.bind(tecla, lambda e: self.invoke())

    def desenhar(self, marca):
        pai, texto, larg, zoom = self.desenho
        return [imagem_botao(pai, texto, larg, zoom, c, marca) for c in (self.NORMAL, self.DESTAQUE)]

    def marcar(self, marca):
        """Liga ou desliga a caixinha sem recriar o botão."""
        destacado = str(self.cget("image")) == str(self.imagens[1])
        self.imagens = self.desenhar(marca)
        self.configure(image=self.imagens[1 if destacado else 0])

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


# ---------------------------------------------------------------- mascotes
class Personagem:
    """Posição e pose de um personagem dentro do palco (em células)."""

    def __init__(self, raca, nome, x, fase, tam):
        self.raca, self.nome, self.x, self.fase = raca, nome, float(x), fase
        self.larg, self.alt = tam[0], tam[1] + TOPO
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
        """Pose de caminhada; a 'fase' tira um integrante de sincronia com o outro."""
        self.pose = f"andar{(t // ritmo + self.fase) % 4}"

    def boca(self):
        x, y = RACAS[self.raca]["boca"]
        if self.espelhada:
            x = self.larg - 1 - x
        return self.x + x, self.alt - TOPO - y + self.y


class Mascote:
    """O que cada mascote define: integrantes, desenho e cenas. A janela é do 'app'."""

    nome = ""
    folga = 0  # quanto ele pode se deslocar dentro do palco
    base_inicial = 0
    altura_balao = 32  # linhas que o balão deixa livres acima do chão
    cenas = ()  # (nome, peso); a primeira é o descanso
    brincadeiras = ()  # cenas do "Brincar agora"
    extras = {}  # nome -> desenho dos objetos de apoio
    variantes = {}  # outras imagens que esses objetos usam
    atras = ()  # objetos desenhados atrás do mascote
    placa_acima = False  # a plaquinha sobe para não cobrir a cabeça
    da_dicas = False
    fala_cursor = False

    def observar(self):
        pass  # só quem liga para o cursor usa

    def depois_do_quadro(self):
        pass

    def __init__(self, app):
        self.app = app
        self.integrantes = ()

    def grades(self, fantasia):
        raise NotImplementedError

    def mover_janela(self, direcao, velocidade):
        """Empurra a janela; devolve False ao chegar na borda."""
        app = self.app
        novo = app.x + direcao * velocidade * app.zoom
        if not app.limite_esquerdo() <= novo <= app.area[2] - app.larg:
            return False
        app.x = novo
        app.posicionar()
        return True

    def sem_espaco(self):
        app = self.app
        return app.area[2] - app.larg - app.limite_esquerdo() < 120 * app.escala

    def lado_livre(self):
        """Direção para passear: para longe da borda mais próxima."""
        app = self.app
        folga_esq = app.x - app.limite_esquerdo()
        folga_dir = app.area[2] - app.larg - app.x
        direcao = random.choice((-1, 1))
        if min(folga_esq, folga_dir) < 150 * app.escala:
            direcao = 1 if folga_dir > folga_esq else -1
        return direcao


class Dupla(Mascote):
    """A labrador e a beagle."""

    nome = "Mila e Leia"
    folga, base_inicial = FOLGA, 14
    cenas = (("descanso", 60), ("passeio", 20), ("brincadeira", 12), ("bolinha", 8))
    brincadeiras = ("brincadeira", "bolinha")
    extras = {"bola": BOLA}

    def __init__(self, app):
        super().__init__(app)
        nome_lab, nome_bea = ler_nomes()
        self.lab = Personagem("labrador", nome_lab, 14, 0, RACAS["labrador"]["tam"])
        self.bea = Personagem("beagle", nome_bea, 46, 2, RACAS["beagle"]["tam"])
        self.integrantes = (self.lab, self.bea)  # a beagle vem depois: fica na frente

    def grades(self, fantasia):
        return montar_grades(fantasia)

    def pausa(self, quadros, pose):
        """Fica na pose, piscando e abanando o rabo de vez em quando."""
        pisca, abana = {c: 0 for c in self.integrantes}, {c: 0 for c in self.integrantes}
        for t in range(quadros):
            for c in self.integrantes:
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
        esquerda, direita = sorted(self.integrantes, key=lambda c: c.centro)
        esquerda.olhar(1)
        direita.olhar(-1)

    def cena_descanso(self):
        pose = random.choice(["pe", "senta", "senta", "deita", "deita"])
        # como na foto: labrador à esquerda, beagle à direita, cabeças próximas
        yield from self.ir_para(self.app.base, self.app.base + 32)
        self.lab.olhar(1)
        self.bea.olhar(-1)
        yield from self.pausa(random.randint(70, 140), pose)

    def cena_passeio(self):
        if self.sem_espaco():  # não dá para mover a janela
            yield from self.passeio_no_palco()
            return
        direcao = self.lado_livre()
        frente, atras = random.choice([(64, 20), (44, 14)])
        lider, outra = random.sample(self.integrantes, 2)
        x = {lider: frente, outra: atras} if direcao > 0 else {
            lider: PALCO_L - frente - lider.larg, outra: PALCO_L - atras - outra.larg}
        yield from self.ir_para(x[self.lab], x[self.bea])
        for c in self.integrantes:
            c.olhar(direcao)
        for t in range(random.randint(40, 90)):
            if not self.mover_janela(direcao, PASSEIO):
                break
            for c in self.integrantes:
                c.passo(t)
            yield
        yield from self.pausa(15, "pe")

    def passeio_no_palco(self):
        """Passeio curto, de um lado para o outro da bandeja."""
        for _ in range(random.randint(1, 2)):
            opcoes = [b for b in range(FOLGA + 1) if abs(b - self.app.base) >= 12]
            self.app.base = random.choice(opcoes)
            yield from self.ir_para(self.app.base, self.app.base + 32)
            yield from self.pausa(random.randint(10, 25), "pe")

    def cena_brincadeira(self):
        a, b = sorted(self.integrantes, key=lambda c: c.centro)  # a = a que está à esquerda
        x = {a: 16, b: 54}
        yield from self.ir_para(x[self.lab], x[self.bea], 1.2)
        self.frente_a_frente()
        for t in range(12):  # reverência: "vamos brincar?"
            for c in self.integrantes:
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
        self.app.tela.itemconfigure(self.app.itens["bola"], state="normal")
        quicando = True
        t = 0
        while quicando:  # quica até parar; as duas vão atrás
            vy -= 1.1
            altura += vy
            if altura <= 0:
                altura, vy = 0, -vy * 0.68
                quicando = vy > 2
            bx += (parar - bx) * 0.08
            self.app.por(self.app.itens["bola"], bx, altura, len(BOLA))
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
        quem, outra = random.sample(self.integrantes, 2)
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
            self.app.por(self.app.itens["bola"], x - 2, y - 3, len(BOLA))
            yield
        self.app.tela.itemconfigure(self.app.itens["bola"], state="hidden")

    def cena_dormir(self):
        if self.lab.pose != "dorme":  # se já cochilavam, só continuam
            yield from self.ir_para(self.app.base, self.app.base + 32)
            self.lab.olhar(1)
            self.bea.olhar(-1)
            self.lab.pose = self.bea.pose = "deita"
            for _ in range(15):
                yield
        self.lab.pose = self.bea.pose = "dorme"  # encostadas
        self.app.tela.itemconfigure(self.app.z, state="normal")
        t = 0
        while True:  # quem acorda é o clique, o "animar" ou o fim do cochilo
            sobe = t // 4 % 8
            self.app.por(self.app.z, self.app.base + 34 + sobe // 2, (23 if self.app.fantasia else 14) + sobe, len(LETRA_Z))
            t += 1
            yield

    def cena_despertar(self):
        self.lab.pose = self.bea.pose = "deita"
        yield from self.pausa(25, "deita")

    def cena_atencao(self):
        """Balão aberto: sentam viradas uma para a outra e abanam o rabo."""
        esquerda, direita = sorted(self.integrantes, key=lambda c: c.centro)
        if direita.centro - esquerda.centro < 22:  # muito juntas: abrem espaço
            x = {esquerda: 18, direita: 56}
            yield from self.ir_para(x[self.lab], x[self.bea], 2.0)
        self.frente_a_frente()
        t = 0
        while True:
            for c in self.integrantes:
                c.pose = "senta_abana" if (t // 2 + c.fase // 2) % 2 else "senta"
            t += 1
            yield

class Solo(Mascote):
    """Mascote de um personagem só: andar, descansar, dormir e prestar atenção."""

    raca, quadro, poses, tamanho = "", None, {}, (0, 0)
    velocidade, ritmo = PASSEIO, 2
    quadros_andar = ()
    parado = "pe"

    def __init__(self, app):
        super().__init__(app)
        self.folga = PALCO_L - self.tamanho[0]
        self.base_inicial = self.folga // 2
        self.eu = Personagem(self.raca, self.nome, self.base_inicial, 0, self.tamanho)
        self.eu.pose = self.parado
        self.integrantes = (self.eu,)

    def grades(self, fantasia):
        return _grades_de(self.raca, type(self).quadro, self.poses, fantasia)

    # o que cada um ajusta
    def pose_andando(self, t):
        return self.quadros_andar[t // self.ritmo % len(self.quadros_andar)]

    def flutuar(self, t):
        """Altura do personagem neste quadro (para mascotes que voam)."""

    def pose_parada(self, t, pisca):
        return "pisca" if pisca else self.parado

    def ir(self, destino, velocidade=None):
        """Vai até a posição 'destino' dentro do palco."""
        c, v, t = self.eu, velocidade or self.velocidade, 0
        destino = min(max(destino, 0), self.folga)
        while c.x != destino:
            c.olhar(1 if destino > c.x else -1)
            c.x = min(c.x + v, destino) if destino > c.x else max(c.x - v, destino)
            c.pose = self.pose_andando(t)
            self.flutuar(t)
            t += 1
            yield
        c.pose = self.parado

    def ficar(self, quadros, pose=None):
        """Fica parado, piscando de vez em quando. 'pose' fixa troca a padrão."""
        pisca = 0
        for t in range(quadros):
            if random.random() < 0.025:
                pisca = 2
            self.eu.pose = self.pose_parada(t, pisca > 0) if pose is None else (
                f"{pose}_pisca" if pisca > 0 else pose)
            pisca -= 1
            self.flutuar(t)
            yield

    def cena_descanso(self):
        yield from self.ir(self.app.base)
        yield from self.ficar(random.randint(70, 140))

    def cena_passeio(self):
        if self.sem_espaco():
            for _ in range(random.randint(1, 2)):
                opcoes = [b for b in range(self.folga + 1) if abs(b - self.app.base) >= 12]
                self.app.base = random.choice(opcoes)
                yield from self.ir(self.app.base)
                yield from self.ficar(random.randint(10, 25))
            return
        direcao = self.lado_livre()
        self.eu.olhar(direcao)
        for t in range(random.randint(50, 100)):
            if not self.mover_janela(direcao, self.velocidade):
                break
            self.eu.pose = self.pose_andando(t)
            self.flutuar(t)
            yield
        yield from self.ficar(15)

    def preparar_sono(self):
        yield from ()

    def dormindo(self, t):
        self.eu.pose = "dorme"

    def cena_dormir(self):
        if not self.esta_dormindo():
            yield from self.ir(self.app.base)
            self.eu.espelhada = False
            yield from self.preparar_sono()
        self.eu.y = 0
        t = 0
        while True:
            self.dormindo(t)
            t += 1
            yield

    def esta_dormindo(self):
        return self.eu.pose == "dorme"

    def por_z(self, dx, altura, t):
        sobe = t // 4 % 8
        self.app.tela.itemconfigure(self.app.z, state="normal")
        self.app.por(self.app.z, self.eu.x + dx + sobe // 2, altura + sobe, len(LETRA_Z))

    def cena_despertar(self):
        yield from self.ficar(25)

    def cena_atencao(self):
        self.eu.espelhada, self.eu.y = False, 0
        t = 0
        while True:
            self.atento(t)
            t += 1
            yield


class Capivara(Solo):
    nome = raca = "Capivara"
    quadro, poses, tamanho = _quadro_capivara, POSES_CAPIVARA, CAPIVARA["tam"]
    velocidade, ritmo = 0.5, 3
    quadros_andar = ("andar0", "andar1", "andar2", "andar3")
    altura_balao = 36
    cenas = (("descanso", 60), ("passeio", 18), ("capim", 9), ("banho", 7), ("passarinho", 6))
    brincadeiras = ("capim", "banho", "passarinho")
    extras = {"passaro": PASSARO["pousado"]}
    variantes = {f"{nome}{lado}": [l[::-1] if lado else l for l in desenho]
                 for nome, desenho in PASSARO.items() for lado in ("", "_e")}

    def quieta(self, quadros, pose):
        """Parada numa pose, piscando e mexendo a orelha de vez em quando."""
        pisca = orelha = 0
        for _ in range(quadros):
            if random.random() < 0.025:
                pisca = 2
            if random.random() < 0.015:
                orelha = 8
            sufixo = "_pisca" if pisca > 0 else "_orelha" if orelha // 2 % 2 else ""
            self.eu.pose = pose + sufixo if pose != "pe" else sufixo[1:] or "pe"
            pisca -= 1
            orelha -= 1
            yield

    def bocejar(self):
        for pose, quadros in (("boceja1", 3), ("boceja2", 12), ("boceja1", 3), ("pisca", 4)):
            self.eu.pose = pose
            for _ in range(quadros):
                yield

    def cena_descanso(self):
        yield from self.ir(self.app.base)
        if random.random() < 0.2:
            yield from self.bocejar()
        pose = random.choice(["pe", "senta", "senta", "deita", "deita"])
        yield from self.quieta(random.randint(90, 170), pose)

    def cena_capim(self):
        yield from self.ir(self.app.base)
        self.eu.olhar(random.choice((-1, 1)))
        for sobra in range(3):  # o tufo vai diminuindo
            for t in range(random.randint(28, 40)):
                self.eu.pose = f"come{sobra * 2 + t // 3 % 2}"
                yield
        yield from self.quieta(20, "pe")

    def cena_banho(self):
        yield from self.ir(self.app.base)
        self.eu.olhar(random.choice((-1, 1)))
        for t in range(random.randint(120, 170)):  # boiando na água quentinha
            self.eu.pose = "banho_olha" if t % 50 > 42 else f"banho{t // 6 % 4}"
            yield
        for t in range(20):  # sai e se sacode
            self.eu.pose = f"sacode{t % 2}"
            yield
        yield from self.quieta(20, "pe")

    def poleiro(self, pose, no_chapeu):
        """(x, altura) onde o passarinho pousa: nas costas ou no alto do chapéu."""
        c = self.eu
        coluna = 36 if no_chapeu else 14
        if c.espelhada:
            coluna = c.larg - 1 - coluna
        if no_chapeu:
            altura = (29 if pose == "pe" else 16) + len(FANTASIAS[self.app.fantasia][1])
        else:
            altura = 26 if pose == "pe" else 19
        return c.x + coluna - 4, min(altura, PALCO_A - len(PASSARO["pousado"]))

    def cena_passarinho(self):
        yield from self.ir(self.app.base)
        c = self.eu
        c.olhar(random.choice((-1, 1)))
        pose = random.choice(["pe", "deita"])
        no_chapeu = bool(self.app.fantasia) and random.random() < 0.5
        px, py = self.poleiro(pose, no_chapeu)
        passaro = self.app.itens["passaro"]
        alto, limite = PALCO_A - 9, PALCO_L - 11
        entrada = random.choice((0, limite))

        def por(x, y, asa, direita):
            imagem = self.app.imagens_extras[asa + ("" if direita else "_e")]
            self.app.tela.itemconfigure(passaro, state="normal", image=imagem)
            self.app.por(passaro, min(max(x, 0), limite), min(max(y, 0), alto), len(PASSARO["pousado"]))

        def voar(de, ate, quadros):
            for t in range(1, quadros + 1):
                f = t / quadros
                por(de[0] + (ate[0] - de[0]) * f, de[1] + (ate[1] - de[1]) * f + 4 * math.sin(math.pi * f),
                    "asa_cima" if t // 2 % 2 else "asa_baixo", ate[0] >= de[0])

        direita = entrada < px
        de = (entrada, alto)
        for t in range(1, 29):  # chega voando
            f = t / 28
            por(de[0] + (px - de[0]) * f, de[1] + (py - de[1]) * f + 4 * math.sin(math.pi * f),
                "asa_cima" if t // 2 % 2 else "asa_baixo", direita)
            c.pose = pose
            yield
        fica = random.randint(80, 130)
        for t, _ in enumerate(self.quieta(fica, pose)):  # ela nem liga
            pulinho = 1 if t % 37 in (0, 1) else 0
            por(px, py + pulinho, "pousado", direita if t // 29 % 2 == 0 else not direita)
            yield
        saida = limite - entrada
        for t in range(1, 25):  # vai embora
            f = t / 24
            por(px + (saida - px) * f, py + (alto - py) * f, "asa_cima" if t // 2 % 2 else "asa_baixo",
                saida > px)
            c.pose = pose
            yield
        self.app.tela.itemconfigure(passaro, state="hidden")
        yield from self.quieta(15, pose)

    def preparar_sono(self):
        yield from self.bocejar()
        for _ in range(15):
            self.eu.pose = "deita"
            yield

    def esta_dormindo(self):
        return self.eu.pose.startswith("dorme")

    def dormindo(self, t):
        self.eu.pose = f"dorme{t // 14 % 2}"  # a respiração
        self.por_z(43, 14 + len(FANTASIAS[self.app.fantasia][1]) if self.app.fantasia else 19, t)

    def cena_despertar(self):
        yield from self.quieta(25, "deita")

    def atento(self, t):
        self.eu.pose = "senta_pisca" if t % 32 > 29 else "senta_orelha" if t % 45 in range(8, 12) else "senta"


# ---------------------------------------------------------------- Onça, Carcará, Jabuticaba, Crimpinho, Clickzinho, Cafezinho e Servidorzinho
# Cada quadro é uma pilha de partes (já com contorno) numa folha de 50 x 42; a fantasia
# entra presa ao alto da cabeça.
FOLHA = (50, 42)


def _montar(folha, contorno, desce, camadas, chapeu=None, frente=(), vapor=None, fantasia=None):
    """camadas: (nome, dx, dy). chapeu: (coluna, linha) do alto da cabeça nesta pose."""
    larg, alt = FOLHA[0], FOLHA[1] + TOPO
    grade = [["."] * larg for _ in range(alt)]

    def pintar(x, y, cor):
        y += TOPO + desce
        if 0 <= x < larg and 0 <= y < alt:
            grade[y][x] = cor

    def empilhar(partes):
        for nome, dx, dy in partes:
            x0, y0, linhas = folha[nome]
            for (x, y), cor in _parte(linhas, (x0 + dx, y0 + dy)).items():
                pintar(x, y, cor)

    empilhar(camadas)
    if fantasia and chapeu:
        pixels = _chapeu(fantasia, *chapeu)
        for x, y in pixels:
            for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                pintar(x + i, y + j, contorno)
        for (x, y), cor in pixels.items():
            pintar(x, y, cor)
    empilhar(frente)
    if vapor:  # o vapor só aparece onde sobra espaço: contorna a fantasia
        x0, y0, linhas = folha[vapor]
        sem_vapor = [l[:] for l in grade]
        vizinhos = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)] if fantasia else [(0, 0)]
        for (x, y), cor in _parte(linhas, (x0, y0)).items():
            linha = y + TOPO + desce
            if all(0 <= linha + j < alt and sem_vapor[linha + j][x + i] == "."
                   for i, j in vizinhos):
                pintar(x, y, cor)
    return ["".join(linha) for linha in grade]


def _c(*nomes, dx=0, dy=0):
    """Várias partes com o mesmo deslocamento."""
    return [(nome, dx, dy) for nome in nomes]


def _q(camadas, chapeu=None, frente=(), vapor=None):
    return {"camadas": camadas, "chapeu": chapeu, "frente": frente, "vapor": vapor}


def _poses_onca():
    cab = (36, 7)

    def pe(cabeca="cabeca", rabo="rabo", pernas=("0", "0", "0", "0"), balanco=0):
        lt, ld, pt, pd = pernas
        return _q(_c(rabo, "lt" + lt, "ld" + ld, "corpo", "pt" + pt, "pd" + pd)
                  + _c(cabeca, dy=balanco), (cab[0], cab[1] + balanco))

    def senta(cabeca="cabeca", rabo="rabo"):
        return _q(_c(rabo, dy=13) + _c("senta", "senta_longe", "coxa", "senta_perna")
                  + _c(cabeca, dx=-1, dy=-3), (cab[0] - 1, cab[1] - 3))

    def deita(cabeca="cabeca", corpo="deita", desce=15):
        return _q(_c("patas_longe", corpo, "rabo_baixo", "patas") + _c(cabeca, dy=desce),
                  (cab[0], cab[1] + desce))

    def toca(corpo, rabo_dy):
        return _q(_c("rabo_reto", dy=rabo_dy) + _c(corpo, "toca_patas") + _c("cabeca", dx=3, dy=15),
                  (cab[0] + 3, cab[1] + 15))

    poses = {"pe": pe(), "pisca": pe("cabeca_fechada"), "pe_rabo": pe(rabo="rabo2")}
    ciclo = (("f", "t", "t", "f"), ("0", "s", "s", "0"), ("t", "f", "f", "t"), ("s", "0", "0", "s"))
    for i, pernas in enumerate(ciclo):
        poses[f"andar{i}"] = pe(rabo="rabo" if i < 2 else "rabo2", pernas=pernas, balanco=i % 2)
    poses.update({
        "senta": senta(), "senta_pisca": senta("cabeca_fechada"),
        "boceja1": senta("boceja1"), "boceja2": senta("boceja2"),
        "deita": deita(), "deita_pisca": deita("cabeca_fechada"),
        "dorme0": deita("cabeca_fechada", desce=18),
        "dorme1": deita("cabeca_fechada", "deita_inspira", 18),
        "estica": _q(_c("alta_longe", "rabo_alto", "estica", "alta_perto")
                     + _c("patas_longe", dx=4) + _c("patas", dx=6)
                     + _c("cabeca_fechada", dx=4, dy=16), (cab[0] + 4, cab[1] + 16)),
        "gira": _q(_c("gira_rabo", "gira") + _c("cabeca", dx=-10, dy=13), (cab[0] - 10, cab[1] + 13)),
        "toca0": toca("toca", 11), "toca1": toca("toca2", 9),
        "bote": _q(_c("rabo_reto", "bote_tras2", "bote_frente2", "bote", "bote_tras", "bote_frente")
                   + _c("cabeca", dx=4, dy=5), (cab[0] + 4, cab[1] + 5)),
    })
    return poses


def _poses_gato():
    cab = (20, 10)
    poses = {}

    def senta(olhos, rabo):
        camadas = _c(rabo, "corpo", "patas", "cabeca") + (_c(olhos) if olhos else []) + _c("coleira")
        return _q(camadas, cab)

    for r, rabo in enumerate(("rabo", "rabo2", "rabo3")):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                poses[f"olha{dx}{dy}_{r}"] = senta(f"olhos_{dx}_{dy}", rabo)
        poses[f"pisca_{r}"] = senta("olhos_fechados", rabo)
    poses["pe"] = senta(None, "rabo")  # o desenho aprovado

    def lado(pernas=("0", "0", "0", "0"), balanco=0, rabo="rabo_pe", olhos=None, pata=None):
        lt, ld, pt, pd = pernas
        x, y = 12, 3 + balanco
        camadas = _c(rabo, "lt" + lt, "ld" + ld, "lado", "pt" + pt)
        camadas += _c(pata) if pata else _c("pd" + pd)
        camadas += _c("cabeca", *([olhos] if olhos else []), "coleira", dx=x, dy=y)
        return _q(camadas, (cab[0] + x, cab[1] + y))

    ciclo = (("f", "t", "t", "f"), ("0", "s", "s", "0"), ("t", "f", "f", "t"), ("s", "0", "0", "s"))
    for i, pernas in enumerate(ciclo):
        poses[f"andar{i}"] = lado(pernas, i % 2, "rabo_pe" if i < 2 else "rabo_pe2")
    poses.update({
        "lado": lado(), "lado_olha": lado(olhos="olhos_0_1"), "lado_baixo": lado(olhos="olhos_1_1"),
        "empurra1": lado(pata="empurra1", olhos="olhos_1_0"),
        "empurra2": lado(pata="empurra2", olhos="olhos_1_0"),
        "dorme0": _q(_c("bola") + _c("cab_dorme") + _c("rabo_dorme"), (7, 27)),
        "dorme1": _q(_c("bola_inspira") + _c("cab_dorme", dy=-1) + _c("rabo_dorme"), (7, 26)),
    })
    for i in (1, 2):
        poses[f"lambe{i}"] = _q(_c("rabo", "corpo", "pata_dir") + _c("cabeca", "olhos_fechados", dy=1)
                                + _c("coleira") + _c(f"lambe{i}"), (cab[0], cab[1] + 1))
    return poses


def _poses_crimpinho():
    topo = (24, 3)

    def q(corpo="corpo_normal", esq="esq", dir_="dir", cabo="cabo", dy=0, extra=()):
        camadas = (_c(cabo) if cabo in ("cabo", "cabo2", "cabo_dorme") else _c(cabo))
        camadas += _c("trava", "capa", esq, dir_, corpo, dy=dy) + list(extra)
        return _q(camadas, (topo[0], topo[1] + dy))

    return {
        "pe": q(), "pisca": q("corpo_pisca"), "feliz": q("corpo_contente"),
        "pe_cabo": q(cabo="cabo2"),
        "fala0": q("corpo_fala", dir_="dir_meio"), "fala1": q(dir_="dir_meio"),
        "acena1": q(dir_="acena"), "acena2": q("corpo_contente", dir_="acena2"),
        "pulo0": q("corpo_contente", cabo="cabo_mola", dy=3),
        "pulo1": q(esq="esq_meio", dir_="dir_meio", cabo="cabo_estica", dy=-1),
        "cima": q("corpo_cima", cabo="cabo_estica"),
        "ligado": q("corpo_contente", cabo="cabo_estica"),
        "malab0": q("corpo_cima", esq="esq_alto", dir_="dir_meio"),
        "malab1": q("corpo_cima", esq="esq_meio", dir_="acena"),
        "dorme0": q("corpo_pisca", cabo="cabo_dorme", dy=3, extra=_c("led_apagado", dy=3)),
        "dorme1": q("corpo_pisca", cabo="cabo_dorme", dy=4, extra=_c("led_apagado", dy=4)),
    }


def _poses_cafe():
    topo = (23, 13)

    def q(nivel=4, rosto="normal", vapor=0, dx=0, dy=0, extra=()):
        camadas = _c("pires") + _c("alca", "xicara", f"boca{nivel}", f"rosto_{rosto}", dx=dx, dy=dy)
        return _q(camadas + list(extra), (topo[0] + dx, topo[1] + dy),
                  vapor=None if vapor is None or nivel == 0 else f"vapor{vapor}")

    poses = {"pe": q()}
    for n in range(5):
        for v in range(3):
            poses[f"n{n}_v{v}"] = q(n, vapor=v)
        poses.update({
            f"n{n}_pisca": q(n, "pisca"), f"n{n}_pulo": q(n, "contente", dy=-3),
            f"n{n}_amassa": q(n, "contente", dy=1, vapor=None),
            f"n{n}_esq": q(n, "contente", dx=-2), f"n{n}_dir": q(n, "contente", dx=2),
        })
    for i in range(3):
        poses[f"transborda{i}"] = q(4, "ooo", i, extra=_c(f"transborda{i}", "corado"))
    for i in range(5):
        poses[f"biscoito{i}"] = q(3 if i < 4 else 4, "contente" if i > 1 else "ooo", vapor=None,
                                  extra=_c(f"biscoito{i}"))
    poses["mordeu"] = q(4, "contente", extra=_c("corado", "respingo"))
    poses["dorme0"] = q(4, "pisca", vapor=None)
    poses["dorme1"] = q(4, "pisca", vapor=None, dy=1)
    return poses


def _poses_servidor():
    topo = (23, 4)

    def q(tela="feliz", leds=0, pes="0", dy=0, extra=()):
        camadas = _c("cabo", "pes" + pes) + _c("gabinete", f"tela_{tela}", f"leds{leds}", dy=dy)
        return _q(camadas, (topo[0], topo[1] + dy), frente=list(extra))

    poses = {"pe": q()}
    for led in range(3):
        for tela in ("feliz", "pisca", "contente", "surpreso"):
            poses[f"{tela}{led}"] = q(tela, led)
    for i, pes in enumerate("e0d0"):
        poses[f"andar{i}"] = q(leds=i % 3, pes=pes, dy=-1 if i % 2 == 0 else 0)
    for i in range(2):
        poses[f"quente{i}"] = q("quente" if i == 0 else "quente2", 7, extra=_c(f"suor{i}"))
    poses["alivio"] = q("alivio", 0)
    for i in range(6):
        poses[f"barra{i}"] = q(f"barra{i}", min(4 + i // 2, 6))
    poses["desligado"] = q("apagada", 8)
    poses["dorme0"] = q("apagada", 9)
    poses["dorme1"] = q("apagada", 8)
    return poses


def _poses_carcara():
    topo = (29, 3)

    def q(cab="cab_pe", asa="fechada", longe="pl", perto="pp", dx=0, dy=0, pescoco=None, corpo="corpo"):
        camadas = _c("cauda", longe, corpo, perto)
        camadas += _c("asa_" + asa) + (_c(pescoco) if pescoco else []) + _c(cab, dx=dx, dy=dy)
        return _q(camadas, (topo[0] + dx, topo[1] + dy))

    def voa(asa, cab="cab_pe"):
        return _q(_c("cauda", "corpo", "asa_" + asa, cab), topo)

    def tras(cab):
        return _q(_c("cauda", "pl", "corpo_baixo", "pp", "asa_fechada", "pesc_tras", cab), (19, 8))

    poses = {"pe": q(), "pisca": q("cab_pisca"), "canta": q("cab_canta"), "olha": q("cab_cima", dy=-1),
             "olha_pisca": q("cab_pisca", dy=-1),
             "voa": voa("cima"), "voa_meio": voa("meio"), "voa_baixo": voa("baixo"),
             "tras0": tras("cab_tras"), "tras1": tras("cab_tras2")}
    passos = (("pl_t", "pp_a", 1), ("pl", "pp_f", 0), ("pl_a", "pp_t", -1), ("pl_f", "pp", 0))
    for i, (longe, perto, cabeca) in enumerate(passos):
        poses[f"andar{i}"] = q(longe=longe, perto=perto, dx=cabeca * 2, dy=abs(cabeca) - 1)
    for i, (dx, dy) in enumerate(((3, 9), (2, 10))):
        poses[f"ajeita{i}"] = q("cab_volta", "solta", dx=dx, dy=dy, corpo="corpo_baixo",
                                pescoco="pesc_ajeita")
    poses["sacode"] = q("cab_pisca", "solta")
    for i, (dx, dy) in enumerate(((3, 19), (4, 22))):  # cabeça no chão
        poses[f"cisca{i}"] = q("cab_pe" if i == 0 else "cab_canta", dx=dx, dy=dy, pescoco="pesc_baixo", corpo="corpo_baixo")
    poses["cisca_pe"] = q(perto="pp_a", dx=2, dy=5)
    for i in range(2):  # um pé levantado e a cabeça recolhida
        poses[f"dorme{i}"] = q("cab_pisca", perto="pp_a", dx=-5, dy=6 + i)
    return poses


def _poses_click():
    topo = (23, 5)

    def q(corpo="corpo", esq="esq", dir_="dir", cabo="cabo", usb="usb", dx=0):
        return _q(_c(cabo, "pes", esq) + _c(dir_) + _c(corpo) + _c(usb), (topo[0] + dx, topo[1]))

    poses = {"pe": q(), "pisca": q("pisca"), "luz": q("luz"), "feliz": q("feliz"),
             "acena": q(dir_="acena"), "acena1": q(dir_="acena"), "acena2": q("feliz", dir_="acena2"),
             "clica_e": q("clica_e"), "clica_d": q("clica_d", dir_="acena"),
             "desliza0": q("incl_a", dx=1), "desliza1": q("incl_b", cabo="cabo2", dx=1),
             "persegue0": q("incl_a", esq="esq_alto", dir_="acena", dx=1),
             "persegue1": q("incl_b", dir_="acena2", cabo="cabo2", dx=1),
             "levado": q("ooo", esq="esq_alto", dir_="agarra", cabo="cabo2"),
             "arrasta0": q("incl_a", dir_="estende", dx=1), "arrasta1": q("incl_b", dir_="estende", dx=1),
             "solta": q("feliz", esq="esq_alto", dir_="acena2"),
             "dorme0": q("dorme", cabo="cabo_caido", usb="usb_caido"),
             "dorme1": q("dorme", cabo="cabo_caido", usb="usb_caido")}
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            poses[f"olha{dx}{dy}"] = q(f"olha{dx}{dy}")
        poses[f"perto{dx}"] = q(f"perto{dx}", dir_="acena" if dx else "dir", dx=dx)
        poses[f"perto{dx}b"] = q(f"perto{dx}", dir_="acena2" if dx else "dir", dx=dx)
    poses.update({
        "amor": q("amor"), "derrete": _q(_c("cabo", "pes", "esq", "dir") + _c("amor_luz", dy=1)
                                          + _c("usb"), (topo[0], topo[1] + 1)),
        "treme0": q("treme_e", esq="esq_alto", dir_="acena", dx=-1),
        "treme1": q("treme_d", esq="esq_alto", dir_="acena2", dx=1),
        "susto": q("susto", esq="esq_alto", dir_="acena2", cabo="cabo2"), "riso": q("riso"),
        "triste": q("triste", dir_="estende"), "tchau0": q("triste", dir_="acena"),
        "tchau1": q("triste", dir_="acena2"), "oferece": q("riso", dir_="estende"),
        "chama0": q("feliz", esq="esq_alto", dir_="acena"), "chama1": q("feliz", dir_="acena2"),
    })
    for i in range(3):
        poses[f"roda{i}"] = q(f"roda{i}", cabo="cabo2" if i == 1 else "cabo")
    return poses


# Clickzinho e o cursor de verdade
MAX_CORACOES, PERTO_PX, RAPIDO_PX = 6, 250, 160
LONGE_S, PRIMEIRA_FALA_S, INTERVALO_FALA_S, INTERVALO_REACAO_S, FALA_DURA_S = 30, 90, 300, 30, 4
FRASES = {
    "chamar": ("Vem cá, cursor!", "Cadê você, setinha?", "Ei, passa aqui!", "Estou aqui embaixo!",
               "Só uma visitinha?", "Senti sua falta!", "Psiu! Olha pra cá."),
    "declarar": ("Você me move.", "A gente se conecta.", "Sou todo seu, até o cabo.",
                 "Meu sensor só enxerga você.", "Com você, eu deslizo fácil.", "Clica em mim?",
                 "Você é o meu ponto certo.", "Aceita esta florzinha?",
                 "Meu cabo dá um nó por você.", "Adoro o seu jeito de apontar."),
    "sobre": ("Assim eu derreto.", "Oi, sumido!", "Chega mais, sem pressa.",
              "Minha rodinha até girou!"),
    "carinho": ("Ai, que carinho!", "Faz de novo!", "Isso, bem aí!", "Ganhei o dia!"),
    "susto": ("Ui! Que susto! Hihi.", "Devagar, sou de plástico!", "Quase perdi o clique!"),
    "tchau": ("Já vai? Tchau...", "Volta logo, tá?", "Fico aqui esperando."),
}


class Desenhado(Solo):
    """Base dos mascotes desenhados em partes na folha de 50 x 42."""

    tamanho = FOLHA
    folha, contorno, desce = {}, "", 0
    placa_acima = True  # a plaquinha sobe para não cobrir a cabeça
    atras = ()  # objetos que ficam atrás do mascote

    def grades(self, fantasia):
        grades = {}
        for nome, quadro in self.poses.items():
            linhas = _montar(self.folha, self.contorno, self.desce, fantasia=fantasia, **quadro)
            grades[self.raca, nome, False] = linhas
            grades[self.raca, nome, True] = [l[::-1] for l in linhas]
        return grades

    # ----- ajudas
    def tocar(self, *passos):
        for pose, quadros in passos:
            for _ in range(quadros):
                self.eu.pose = pose
                yield

    def altura_chapeu(self):
        return len(FANTASIAS[self.app.fantasia][1]) if self.app.fantasia else 0

    def coluna(self, col, largura=1):
        """Coluna do palco em que fica a coluna 'col' do desenho (respeita o espelho)."""
        if self.eu.espelhada:
            col = FOLHA[0] - col - largura
        return round(self.eu.x) + col

    def objeto(self, nome, imagem, x, altura):
        """Mostra um objeto sem deixar nenhum pedaço fora do palco."""
        linhas = OBJETOS[imagem][2]
        item = self.app.itens[nome]
        self.app.tela.itemconfigure(item, state="normal", image=self.app.imagens_extras[imagem])
        x = min(max(x, 0), PALCO_L - len(linhas[0]))
        altura = min(max(altura, 0), PALCO_A - len(linhas))
        self.app.por(item, x, altura, len(linhas))

    def sumir(self, *nomes):
        for nome in nomes:
            self.app.tela.itemconfigure(self.app.itens[nome], state="hidden")

    def ir(self, destino, velocidade=None):
        yield from super().ir(destino, velocidade)
        self.eu.y = 0

    def pose_parada(self, t, pisca):
        self.eu.y = 0
        return "pisca" if pisca else "pe"

    def esta_dormindo(self):
        return self.eu.pose.startswith("dorme")

    def dormindo(self, t):
        self.eu.pose = f"dorme{t // 14 % 2}"
        self.zzz(t)

    def zzz(self, t):
        self.por_z(40, 26 + self.altura_chapeu(), t)

    def cena_descanso(self):
        yield from self.ir(self.app.base)
        yield from self.ficar(random.randint(90, 170))


def _objetos(*nomes):
    """(extras, variantes) a partir de {item: [imagens]}."""
    return {n: OBJETOS[n][2] for n in nomes}


class Onca(Desenhado):
    nome = raca = "Onça"
    folha, contorno, desce, poses = ONCA, ONCA_CONTORNO, 1, _poses_onca()
    velocidade, ritmo = 0.8, 2
    quadros_andar = ("andar0", "andar1", "andar2", "andar3")
    altura_balao = 40
    cenas = (("descanso", 50), ("passeio", 18), ("espreguica", 8), ("rabo", 8), ("caca", 10))
    brincadeiras = ("espreguica", "rabo", "caca")
    extras = {"borboleta": OBJETOS["borboleta0"][2]}
    variantes = {n: OBJETOS[n][2] for n in ("borboleta0", "borboleta1")}

    def cena_descanso(self):
        yield from self.ir(self.app.base)
        pose = random.choice(["pe", "senta", "senta", "deita"])
        if random.random() < 0.2:
            yield from self.bocejar()
        yield from self.quieta(pose, random.randint(90, 170))

    def quieta(self, pose, quadros):
        pisca = 0
        for t in range(quadros):
            if random.random() < 0.025:
                pisca = 2
            if pisca > 0:
                self.eu.pose = "pisca" if pose == "pe" else f"{pose}_pisca"
            else:
                self.eu.pose = "pe_rabo" if pose == "pe" and t % 40 > 32 else pose
            pisca -= 1
            yield

    def bocejar(self):
        yield from self.tocar(("boceja1", 3), ("boceja2", 14), ("boceja1", 3), ("senta_pisca", 4))

    def cena_espreguica(self):
        yield from self.ir(self.app.base)
        self.eu.olhar(random.choice((-1, 1)))
        yield from self.tocar(("pe", 8), ("estica", 30), ("pe", 6))
        yield from self.bocejar()

    def cena_rabo(self):
        yield from self.ir(self.app.base)
        yield from self.tocar(("pe", 6))
        for t in range(random.randint(3, 5) * 4):
            fase = t % 4
            self.eu.espelhada = fase >= 2
            self.eu.y = 1 if fase % 2 else 0
            for _ in range(3 if t < 8 else 2):
                self.eu.pose = "gira" if fase % 2 else "andar0"
                yield
        self.eu.y = 0
        self.eu.espelhada = False
        yield from self.quieta("senta", 25)

    def borboleta(self, x, altura, t):
        self.objeto("borboleta", f"borboleta{t // 2 % 2}", x, altura)

    def cena_caca(self):
        yield from self.ir(random.choice((0, self.folga)))
        c = self.eu
        direita = c.x < self.folga / 2
        c.espelhada = not direita
        sentido = 1 if direita else -1
        ax = self.coluna(62, 11)  # onde a borboleta pousa no ar, à frente
        for t in range(46):  # ela chega; a onça espreita
            f = min(t / 30, 1)
            c.pose = f"toca{t // 4 % 2}" if t > 30 else "toca0"
            self.borboleta(ax + sentido * 30 * (1 - f), 8 + 16 * (1 - f) + 2 * math.sin(t / 3), t)
            yield
        x0 = c.x
        for t in range(1, 13):  # o bote
            f = t / 12
            c.x = min(max(x0 + sentido * 22 * f, 0), self.folga)
            c.y = round(9 * math.sin(math.pi * f))
            c.pose = "bote"
            self.borboleta(ax + sentido * 6 * f, 8 + 34 * f, t)  # escapa por cima
            yield
        c.y = 0
        bx = ax + sentido * 6
        for t in range(1, 26):
            c.pose = "senta"
            self.borboleta(bx - sentido * t, 42 + 1.5 * t + 2 * math.sin(t), t)
            yield
        self.sumir("borboleta")
        yield from self.quieta("senta", 30)

    def preparar_sono(self):
        yield from self.bocejar()
        yield from self.tocar(("deita", 14))

    def zzz(self, t):
        self.por_z(42, 20 + self.altura_chapeu(), t)

    def cena_despertar(self):
        yield from self.tocar(("deita", 10), ("estica", 18), ("pe", 8))

    def atento(self, t):
        self.eu.pose = "senta_pisca" if t % 34 > 31 else "senta"


class Jabuticaba(Desenhado):
    nome = raca = "Jabuticaba"
    folha, contorno, desce, poses = GATO, GATO_CONTORNO, 1, _poses_gato()
    velocidade, ritmo = 0.6, 2
    quadros_andar = ("andar0", "andar1", "andar2", "andar3")
    altura_balao = 38
    cenas = (("descanso", 50), ("passeio", 16), ("lamber", 9), ("copo", 9), ("novelo", 10))
    brincadeiras = ("lamber", "copo", "novelo")
    extras = _objetos("mesinha") | {"copo": OBJETOS["copo"][2], "novelo": OBJETOS["novelo0"][2]}
    variantes = {n: OBJETOS[n][2] for n in ("copo", "copo_torto", "copo_caido", "novelo0", "novelo1",
                                             "mesinha")}

    def olhar_cursor(self):
        """Direção do cursor vista dos olhos: (-1, 0 ou 1) em cada eixo. Só lê a posição."""
        app = self.app
        olho_x = app.x + (self.coluna(20)) * app.zoom
        olho_y = app.area[3] - (self.desce_olho + self.eu.y) * app.zoom
        dx = app.root.winfo_pointerx() - olho_x
        dy = app.root.winfo_pointery() - olho_y
        zona = 14 * app.zoom
        sx = 0 if abs(dx) < zona else (1 if dx > 0 else -1)
        sy = 0 if abs(dy) < zona else (1 if dy > 0 else -1)
        return (-sx if self.eu.espelhada else sx), sy

    desce_olho = 27  # altura dos olhos acima do chão, sentado

    def sentado(self, t, pisca=False):
        rabo = (0, 0, 1, 1, 0, 0, 2, 2)[t // 5 % 8]
        if pisca:
            self.eu.pose = f"pisca_{rabo}"
        else:
            dx, dy = self.olhar_cursor()
            self.eu.pose = f"olha{dx}{dy}_{rabo}"

    def pose_parada(self, t, pisca):
        self.sentado(t, pisca)
        return self.eu.pose

    def cena_lamber(self):
        yield from self.ir(self.app.base)
        self.eu.espelhada = False
        yield from self.ficar(8)
        for t in range(random.randint(10, 16)):
            yield from self.tocar((f"lambe{1 + t % 2}", 4))
        yield from self.ficar(20)

    def cena_copo(self):
        yield from self.ir(0)
        c = self.eu
        c.espelhada = False
        mx, mh = self.coluna(52), len(OBJETOS["mesinha"][2])
        self.objeto("mesinha", "mesinha", mx, 0)
        x = mx + 1
        self.objeto("copo", "copo", x, mh)
        yield from self.tocar(("lado_baixo", 20))
        for empurrao in range(3):  # cada patada leva o copo mais para a beirada
            yield from self.tocar(("empurra1", 4))
            for _ in range(4):
                x += 0.75
                self.objeto("copo", "copo", x, mh)
                c.pose = "empurra2"
                yield
            yield from self.tocar(("lado_olha", 9 + empurrao * 3))
        yield from self.tocar(("empurra2", 3))
        self.objeto("copo", "copo_torto", x + 2, mh - 1)
        yield from self.tocar(("lado_baixo", 3))
        for t in range(1, 8):  # caiu
            self.objeto("copo", "copo_torto", x + 2 + t, mh - 1 - t * t / 4)
            c.pose = "lado_baixo"
            yield
        self.objeto("copo", "copo_caido", x + 9, 0)
        yield from self.tocar(("lado_baixo", 14))
        yield from self.ficar(45)  # e olha para você
        self.sumir("copo", "mesinha")

    def cena_novelo(self):
        yield from self.ir(0)
        c = self.eu
        c.espelhada = False
        bx, vx = 52.0, 0.0
        for volta in range(random.randint(3, 4)):
            for t in range(10):
                c.pose = "lado_baixo"
                self.objeto("novelo", "novelo0", bx, 0)
                yield
            vx = 2.4 if bx < 70 else -2.4
            c.olhar(1 if bx > c.x + 25 else -1)
            yield from self.tocar(("empurra1", 3), ("empurra2", 2))
            t = 0
            while abs(vx) > 0.35:  # o novelo rola e o gato vai atrás
                bx += vx
                if not 2 <= bx <= PALCO_L - 13:
                    vx = -vx
                    bx = min(max(bx, 2), PALCO_L - 13)
                vx *= 0.9
                alvo = bx - 42 if not c.espelhada else bx + 4
                alvo = min(max(alvo, 0), self.folga)
                if abs(alvo - c.x) > 1:
                    c.x += 1.2 if alvo > c.x else -1.2
                    c.pose = self.pose_andando(t)
                else:
                    c.pose = "lado_baixo"
                self.objeto("novelo", f"novelo{int(bx // 3) % 2}", bx, 0)
                t += 1
                yield
        self.sumir("novelo")
        yield from self.ficar(25)

    def preparar_sono(self):
        yield from self.tocar(("lambe1", 6), ("lambe2", 6), ("pisca_0", 8))

    def zzz(self, t):
        self.por_z(30, 20 + self.altura_chapeu(), t)

    def cena_despertar(self):
        yield from self.tocar(("lado", 6), ("lambe1", 5), ("lambe2", 5))
        yield from self.ficar(10)

    def atento(self, t):
        self.sentado(t, t % 34 > 31)


class Crimpinho(Desenhado):
    nome = raca = "Crimpinho"
    folha, contorno, desce, poses = CRIMPINHO, CRIMPINHO_CONTORNO, 1, _poses_crimpinho()
    velocidade, ritmo = 1.0, 2
    altura_balao = 44
    da_dicas = True
    cenas = (("descanso", 50), ("passeio", 16), ("acenar", 9), ("tomada", 10), ("malabarismo", 10))
    brincadeiras = ("acenar", "tomada", "malabarismo")
    atras = ("tomada",)
    extras = {"tomada": OBJETOS["tomada0"][2], **{f"pacote{i}": OBJETOS[f"pacote{i}"][2] for i in range(3)}}
    variantes = {n: OBJETOS[n][2] for n in ("tomada0", "tomada1", "tomada2", "pacote0", "pacote1",
                                             "pacote2")}

    def pose_andando(self, t):  # pulinhos usando o cabo como mola
        fase = t % 8
        self.eu.y = (0, 0, 2, 4, 5, 4, 2, 0)[fase]
        return "pulo0" if fase < 2 else "pulo1"

    def pose_parada(self, t, pisca):
        self.eu.y = 0
        return "pisca" if pisca else "pe_cabo" if t % 48 > 40 else "pe"

    def cena_acenar(self):
        yield from self.ir(self.app.base)
        for _ in range(random.randint(5, 8)):
            yield from self.tocar(("acena1", 4), ("acena2", 4))
        yield from self.ficar(20)

    def cena_tomada(self):
        yield from self.ir(self.app.base)
        c = self.eu
        c.espelhada = False
        x, h = round(c.x) + 8, 39
        self.objeto("tomada", "tomada0", x, h)
        yield from self.tocar(("cima", 14), ("pulo0", 6))
        for t in range(1, 9):
            c.y = t
            c.pose = "cima"
            yield
        for t in range(56):  # encaixado: os LEDs acendem e piscam
            led = 0 if t < 8 else 2 if t > 20 and t % 6 < 4 else 1
            self.objeto("tomada", f"tomada{led}", x, h)
            c.pose = "ligado" if t > 10 else "cima"
            yield
        for t in range(8, -1, -1):
            c.y = t
            c.pose = "pulo1"
            yield
        self.objeto("tomada", "tomada0", x, h)
        yield from self.tocar(("pulo0", 4), ("feliz", 10))
        self.sumir("tomada")
        yield from self.ficar(15)

    def cena_malabarismo(self):
        yield from self.ir(self.app.base)
        c = self.eu
        c.espelhada = False
        meio = round(c.x) + 21
        base = 22
        alto = min(20 + self.altura_chapeu() + 8, PALCO_A - 7 - base)
        for t in range(random.randint(100, 140)):
            c.pose = f"malab{t // 5 % 2}"
            for i in range(3):
                fase = (t / 30 + i / 3) % 1
                x = meio - 22 * math.cos(math.pi * fase)
                self.objeto(f"pacote{i}", f"pacote{i}", x, base + alto * math.sin(math.pi * fase))
            yield
        self.sumir("pacote0", "pacote1", "pacote2")
        yield from self.tocar(("feliz", 12))

    def cena_falar(self):
        """Enquanto o balãozinho de dica está na tela."""
        t = 0
        self.eu.y = 0
        while self.app.dica:
            self.eu.pose = f"fala{t // 3 % 2}" if t < 30 else "pisca" if t % 34 > 31 else "feliz"
            t += 1
            yield

    def preparar_sono(self):
        yield from self.tocar(("pisca", 6), ("pulo0", 6))

    def zzz(self, t):
        self.por_z(38, 36 + self.altura_chapeu(), t)

    def cena_despertar(self):
        yield from self.tocar(("pisca", 6), ("pulo1", 4), ("acena1", 5), ("acena2", 5), ("acena1", 5))

    def atento(self, t):
        self.eu.pose = ("acena1" if t // 4 % 2 else "acena2") if t % 60 < 24 else (
            "pisca" if t % 34 > 31 else "pe")


class Cafezinho(Desenhado):
    nome = raca = "Cafezinho"
    folha, contorno, desce, poses = CAFE, CAFE_CONTORNO, 0, _poses_cafe()
    velocidade, ritmo = 0.5, 2
    altura_balao = 36
    cenas = (("descanso", 50), ("passeio", 14), ("balancar", 8), ("transbordar", 7),
             ("biscoito", 8), ("beber", 10))
    brincadeiras = ("balancar", "transbordar", "biscoito", "beber")
    extras = {"bule": OBJETOS["bule0"][2]}
    variantes = {n: OBJETOS[n][2] for n in ("bule0", "bule1", "bule2")}

    def __init__(self, app):
        super().__init__(app)
        self.nivel = 4  # quanto café há na xícara (0 a 4)

    def pose_andando(self, t):  # desliza aos pulinhos no pires
        fase = ("amassa", "pulo", "pulo", "v0")[t // 2 % 4]
        return f"n{self.nivel}_{fase}"

    def pose_parada(self, t, pisca):
        self.eu.y = 0
        return f"n{self.nivel}_pisca" if pisca else f"n{self.nivel}_v{t // 5 % 3}"

    def cena_balancar(self):
        yield from self.ir(self.app.base)
        for _ in range(random.randint(4, 6)):
            for fase in ("esq", "v0", "dir", "v1"):
                yield from self.tocar((f"n{self.nivel}_{fase}", 3))
        yield from self.ficar(20)

    def cena_transbordar(self):
        yield from self.ir(self.app.base)
        self.nivel = 4
        yield from self.ficar(10)
        yield from self.tocar(("transborda0", 6), ("transborda1", 6), ("transborda2", 40))
        yield from self.tocar(("n4_amassa", 6))
        yield from self.ficar(20)

    def cena_biscoito(self):
        yield from self.ir(self.app.base)
        self.eu.espelhada = False
        yield from self.tocar(("biscoito0", 14), ("biscoito1", 5), ("biscoito2", 4), ("biscoito3", 4),
                              ("biscoito4", 12), ("biscoito2", 4), ("biscoito3", 4), ("biscoito4", 10),
                              ("mordeu", 18))
        self.nivel = 4
        yield from self.ficar(20)

    def cena_beber(self):
        """O café baixa aos poucos; quando acaba, o bule aparece e enche."""
        yield from self.ir(self.app.base)
        c = self.eu
        c.espelhada = False
        yield from self.ficar(14)
        while self.nivel > 0:
            yield from self.tocar((f"n{self.nivel}_amassa", 4))
            self.nivel -= 1
            yield from self.ficar(14)
        x = round(c.x) + 27
        alto = 29 + self.altura_chapeu()
        for t in range(12):  # o bule desce
            self.objeto("bule", "bule0", x, PALCO_A - 20 - (PALCO_A - 20 - alto) * t / 11)
            yield
        while self.nivel < 4:
            for t in range(9):
                self.objeto("bule", f"bule{1 + t // 2 % 2}", x, alto)
                c.pose = f"n{self.nivel}_v{t // 3 % 3}"
                yield
            self.nivel += 1
        for t in range(10):
            self.objeto("bule", "bule0", x, alto + t * 2)
            c.pose = "n4_pulo" if t % 4 < 2 else "n4_v0"
            yield
        self.sumir("bule")
        yield from self.ficar(20)

    def dormindo(self, t):
        self.eu.pose = f"dorme{t // 14 % 2}"
        self.zzz(t)

    def zzz(self, t):  # o vapor vira "z"
        self.por_z(22, 31 + self.altura_chapeu(), t)

    def cena_despertar(self):
        yield from self.tocar((f"n{self.nivel}_pisca", 6), (f"n{self.nivel}_pulo", 4))
        yield from self.ficar(15)

    def atento(self, t):
        self.eu.pose = self.pose_parada(t, t % 34 > 31)


class Servidorzinho(Desenhado):
    nome = raca = "Servidorzinho"
    folha, contorno, desce, poses = SERVIDOR, SERVIDOR_CONTORNO, 0, _poses_servidor()
    velocidade, ritmo = 0.45, 3
    quadros_andar = ("andar0", "andar1", "andar2", "andar3")
    altura_balao = 40
    cenas = (("descanso", 50), ("passeio", 16), ("esquentar", 9), ("reiniciar", 8), ("cafune", 9))
    brincadeiras = ("esquentar", "reiniciar", "cafune")
    extras = {"ventilador": OBJETOS["ventilador0"][2], "mao": OBJETOS["mao"][2],
              "coracao": OBJETOS["coracao"][2]}
    variantes = {n: OBJETOS[n][2] for n in ("ventilador0", "ventilador1", "mao", "coracao")}

    def pose_parada(self, t, pisca):
        self.eu.y = 0
        led = (0, 1, 2, 1)[t // 6 % 4]
        if pisca:
            return f"pisca{led}"
        return f"{'contente' if t % 90 > 75 else 'feliz'}{led}"

    def cena_esquentar(self):
        yield from self.ir(self.app.base)
        c = self.eu
        c.espelhada = False
        yield from self.tocar(("surpreso0", 8))
        for t in range(40):
            c.pose = f"quente{t // 4 % 2}"
            yield
        x = round(c.x) - 13 if c.x >= 14 else round(c.x) + 48
        for t in range(50):  # o ventilador resolve
            self.objeto("ventilador", f"ventilador{t % 2}", x, 0)
            c.pose = f"quente{t // 4 % 2}" if t < 22 else "alivio"
            yield
        self.sumir("ventilador")
        yield from self.ficar(20)

    def cena_reiniciar(self):
        yield from self.ir(self.app.base)
        self.eu.espelhada = False
        yield from self.tocar(("surpreso1", 10), ("desligado", 14))
        for i in range(6):
            yield from self.tocar((f"barra{i}", 9 if i < 5 else 6))
        yield from self.tocar(("contente0", 8), ("contente1", 8))
        yield from self.ficar(15)

    def cena_cafune(self):
        yield from self.ir(self.app.base)
        c = self.eu
        c.espelhada = False
        alto = 37 + self.altura_chapeu()
        x = round(c.x) + 17
        for t in range(60):
            self.objeto("mao", "mao", x + round(5 * math.sin(t / 3)), alto + (1 if t % 6 < 3 else 0))
            c.pose = f"contente{t // 6 % 3}"
            if t > 14:
                self.objeto("coracao", "coracao", round(c.x) + 40, 30 + (t - 14) % 22)
            yield
        self.sumir("mao", "coracao")
        yield from self.tocar(("contente0", 14))

    def preparar_sono(self):
        yield from self.tocar(("pisca0", 8), ("desligado", 8))

    def dormindo(self, t):
        self.eu.pose = "dorme0" if t % 24 < 6 else "dorme1"  # um LED pulsando
        self.zzz(t)

    def cena_despertar(self):
        yield from self.tocar(("barra2", 4), ("barra4", 4), ("barra5", 4), ("pisca0", 4))
        yield from self.ficar(12)

    def atento(self, t):
        self.eu.pose = self.pose_parada(t, t % 34 > 31)


class Carcara(Desenhado):
    nome = raca = "Carcará"
    folha, contorno, desce, poses = CARCARA, CARCARA_CONTORNO, 0, _poses_carcara()
    velocidade, ritmo = 0.6, 3
    quadros_andar = ("andar0", "andar1", "andar2", "andar3")
    altura_balao = 40
    cenas = (("descanso", 50), ("passeio", 15), ("penas", 8), ("cantar", 9), ("voo", 8), ("ciscar", 10))
    brincadeiras = ("penas", "cantar", "voo", "ciscar")
    extras = {"minhoca": OBJETOS["minhoca0"][2], "nota0": OBJETOS["nota0"][2],
              "nota1": OBJETOS["nota1"][2]}
    variantes = {n: OBJETOS[n][2] for n in ("minhoca0", "minhoca1", "nota0", "nota1")}

    def cena_penas(self):
        yield from self.ir(self.app.base)
        self.eu.olhar(random.choice((-1, 1)))
        for _ in range(random.randint(3, 5)):
            for i in range(6):
                yield from self.tocar((f"ajeita{i % 2}", 3))
            yield from self.tocar(("pe", 6))
        yield from self.tocar(("sacode", 4), ("pe", 3), ("sacode", 4))
        yield from self.ficar(15)

    def cena_cantar(self):
        yield from self.ir(self.app.base)
        c = self.eu
        c.espelhada = random.random() < 0.5
        yield from self.tocar(("canta", 6), ("pe", 4), ("canta", 6))
        boca = self.coluna(33, 8)
        lado = -1 if c.espelhada else 1
        for t in range(64):
            c.pose = f"tras{t // 3 % 2}"
            for i in range(2):
                fase = (t + i * 12) % 24
                self.objeto(f"nota{i}", f"nota{i}", boca + lado * (i * 5 + fase // 3),
                            38 + fase // 2 + self.altura_chapeu() // 2)
            yield
        self.sumir("nota0", "nota1")
        yield from self.ficar(20)

    def cena_voo(self):
        """Voo curto, sem sair do palco: sobe batendo as asas, plana e pousa."""
        yield from self.ir(self.app.base)
        c = self.eu
        x0 = c.x
        destino = 0 if x0 > self.folga / 2 else self.folga
        c.olhar(1 if destino > x0 else -1)
        asas = ("voa", "voa_meio", "voa_baixo", "voa_meio")
        total = 64
        for t in range(1, total + 1):
            f = t / total
            c.x = x0 + (destino - x0) * f
            c.y = round(min(10, 10 * f / 0.3, 10 * (1 - f) / 0.25))
            planando = 0.35 < f < 0.7
            c.pose = "voa_meio" if planando else asas[t // 2 % 4]
            yield
        c.y = 0
        self.app.base = round(c.x)
        yield from self.tocar(("sacode", 4))
        yield from self.ficar(25)

    def cena_ciscar(self):
        yield from self.ir(self.app.base)
        c = self.eu
        c.olhar(random.choice((-1, 1)))
        for _ in range(random.randint(3, 4)):
            yield from self.tocar(("cisca_pe", 3), ("cisca0", 4), ("cisca1", 3), ("cisca0", 4), ("pe", 6))
        x = self.coluna(38, 11)
        for t in range(14):  # achou!
            self.objeto("minhoca", f"minhoca{t // 2 % 2}", x, 0)
            c.pose = "cisca0"
            yield
        for t in range(20):  # levanta com ela no bico
            self.objeto("minhoca", f"minhoca{t // 2 % 2}", self.coluna(39, 11), 28)
            c.pose = "pe"
            yield
        self.sumir("minhoca")
        yield from self.tocar(("pisca", 4), ("canta", 3), ("pisca", 4), ("canta", 3))
        yield from self.ficar(15)

    def preparar_sono(self):
        yield from self.tocar(("sacode", 5), ("pisca", 8))

    def zzz(self, t):
        self.por_z(36, 34 + self.altura_chapeu(), t)

    def cena_despertar(self):
        yield from self.tocar(("pisca", 6), ("sacode", 5), ("voa", 4), ("voa_baixo", 4), ("pe", 4))
        yield from self.ficar(10)

    def atento(self, t):
        self.eu.pose = "olha_pisca" if t % 34 > 31 else "olha"


class Clickzinho(Desenhado):
    nome = raca = "Clickzinho"
    folha, contorno, desce, poses = CLICK, CLICK_CONTORNO, 0, _poses_click()
    velocidade, ritmo = 0.9, 4
    altura_balao = 44
    cenas = (("descanso", 50), ("passeio", 15), ("acenar", 6), ("cliques", 8), ("rodinha", 7),
             ("seta", 8), ("pasta", 7))
    brincadeiras = ("acenar", "cliques", "rodinha", "seta", "pasta", "declarar")
    fala_cursor = True  # tem o item "Falar com o cursor"
    extras = {"clic": OBJETOS["clic"][2], "seta": OBJETOS["seta0"][2], "pasta": OBJETOS["pasta"][2],
              "flor": OBJETOS["flor"][2], "placa": OBJETOS["placa"][2],
              **{f"cor{i}": OBJETOS["coracao"][2] for i in range(MAX_CORACOES)}}
    variantes = {n: OBJETOS[n][2] for n in ("clic", "seta0", "seta1", "pasta", "flor", "placa",
                                             "coracao")}

    def __init__(self, app):
        super().__init__(app)
        self.coracoes = []  # [x, altura, idade]
        self.filas = {}  # frases ainda não ditas, por assunto
        self.sobre = self.perto = self.ficou = False
        self.olhar_xy = (0, 0)
        self.ponteiro = None  # só a posição do quadro anterior; nada é guardado
        self.sobre_desde = self.longe_desde = None
        self.vaivem, self.rumo = [], 0
        self.proxima_espontanea = time.monotonic() + PRIMEIRA_FALA_S
        self.proxima_reacao = 0.0

    # ----- o cursor de verdade: só lê a posição, nunca mexe nele
    def falar(self, assunto, reacao=False):
        app, agora = self.app, time.monotonic()
        if not app.pode_falar() or (reacao and agora < self.proxima_reacao):
            return
        if not self.filas.get(assunto):
            self.filas[assunto] = random.sample(FRASES[assunto], len(FRASES[assunto]))
        self.proxima_reacao = agora + INTERVALO_REACAO_S
        app.falar(self.filas[assunto].pop(), FALA_DURA_S)

    def soltar(self, quantos=1):
        for _ in range(min(quantos, MAX_CORACOES - len(self.coracoes))):
            self.coracoes.append([self.eu.x + random.randint(4, 38), 28 + random.randint(0, 8), 0])

    def depois_do_quadro(self):
        for coracao in self.coracoes:
            coracao[1] += 1
            coracao[2] += 1
        self.coracoes = [c for c in self.coracoes if c[2] < 18]
        for i in range(MAX_CORACOES):
            if i < len(self.coracoes):
                x, altura, idade = self.coracoes[i]
                self.objeto(f"cor{i}", "coracao", x + (idade // 3 % 2), altura)
            else:
                self.sumir(f"cor{i}")

    def observar(self):
        """Uma leitura do ponteiro por quadro decide o que ele sente."""
        app, c, agora = self.app, self.eu, time.monotonic()
        if app.area is None:
            return
        px, py = app.root.winfo_pointerx(), app.root.winfo_pointery()
        z, escala = app.zoom, app.escala
        dx = px - (app.x + (c.x + 24) * z)
        dy = app.area[3] - (20 + c.y) * z - py  # positivo = acima dele
        distancia = math.hypot(dx, dy)
        antes, self.ponteiro = self.ponteiro, (px, py)
        andou = math.hypot(px - antes[0], py - antes[1]) if antes else 0
        em_cima = abs(dx) <= 18 * z and -21 * z <= dy <= 22 * z
        self.perto = distancia <= PERTO_PX * escala
        zona = 12 * z
        self.olhar_xy = ((dx > zona) - (dx < -zona), (dy < -zona) - (dy > zona))
        if self.perto:
            self.longe_desde = None
        elif self.longe_desde is None:
            self.longe_desde = agora
        if app.balao or app.arrasto or app.nome_cena == "atencao":
            self.sobre, self.ficou = em_cima, False
            return
        if app.nome_cena in ("dormir", "cochilo"):
            if em_cima and not self.sobre:
                self.soltar()  # um coração, e continua dormindo
            self.sobre, self.ficou = em_cima, False
            return

        entrou, self.sobre = em_cima and not self.sobre, em_cima
        if entrou:
            self.sobre_desde = agora
        if antes and andou > RAPIDO_PX * escala and distancia < 90 * escala and app.nome_cena != "susto":
            app.trocar_cena("susto")
            self.falar("susto", reacao=True)
        elif entrou and app.nome_cena not in ("susto", "carinho"):
            app.trocar_cena("amor")
            self.falar("sobre", reacao=True)

        # carinho: o cursor indo e vindo por cima dele
        if abs(dx) <= 30 * z and -24 * z <= dy <= 28 * z and antes and abs(px - antes[0]) >= 6 * escala:
            rumo = 1 if px > antes[0] else -1
            if self.rumo and rumo != self.rumo:
                self.vaivem = [t for t in self.vaivem if agora - t < 2.5] + [agora]
            self.rumo = rumo
            if len(self.vaivem) >= 3 and app.nome_cena != "carinho":
                self.vaivem = []
                app.trocar_cena("carinho")
                self.falar("carinho", reacao=True)

        if em_cima:
            self.ficou = self.ficou or agora - (self.sobre_desde or agora) >= 1
        elif self.ficou and distancia > 110 * escala:
            self.ficou = False
            app.trocar_cena("tchau")
            self.falar("tchau", reacao=True)

        if (agora >= self.proxima_espontanea and app.nome_cena == "descanso" and not em_cima
                and not eh_noite() and segundos_ocioso() < 60 and app.pode_falar()):
            self.proxima_espontanea = agora + INTERVALO_FALA_S
            chamar = self.longe_desde is not None and agora - self.longe_desde >= LONGE_S
            app.trocar_cena("chamar" if chamar else "declarar")

    def virar_para_o_cursor(self):
        if self.olhar_xy[0]:
            self.eu.olhar(self.olhar_xy[0])

    def cena_amor(self):
        t = 0
        while self.sobre or t < 8:
            self.eu.pose = "derrete" if t % 16 > 8 else "amor"
            if t % 5 == 0:
                self.soltar()
            t += 1
            yield

    def cena_carinho(self):
        for t in range(34):
            self.eu.pose = f"treme{t % 2}"
            if t % 6 == 0:
                self.soltar(3)
            yield

    def cena_susto(self):
        self.virar_para_o_cursor()
        for y in (3, 5, 4, 2, 0, 0, 0, 0, 0, 0):
            self.eu.pose, self.eu.y = "susto", y
            yield
        yield from self.tocar(("riso", 6), ("pisca", 3), ("riso", 8))

    def cena_tchau(self):
        self.virar_para_o_cursor()
        yield from self.tocar(("triste", 14))
        for _ in range(4):
            yield from self.tocar(("tchau0", 4), ("tchau1", 4))

    def cena_chamar(self):
        self.virar_para_o_cursor()
        self.falar("chamar")
        for t in range(48):
            self.eu.y = (0, 2, 4, 5, 4, 2, 0, 0)[t % 8]
            self.eu.pose = f"chama{t // 4 % 2}"
            yield
        self.eu.y = 0

    def cena_declarar(self):
        """Uma florzinha ou uma plaquinha de coração, na direção do cursor."""
        yield from self.ir(self.app.base)
        self.virar_para_o_cursor()
        objeto = random.choice(("flor", "placa"))
        self.falar("declarar")
        largura = len(OBJETOS[objeto][2][0])
        for t in range(50):
            self.eu.pose = "oferece" if t % 24 < 20 else "riso"
            self.objeto(objeto, objeto, self.coluna(43, largura), 4 + (t // 6 % 2))
            if t % 12 == 0:
                self.soltar()
            yield
        self.sumir(objeto)
        yield from self.ficar(12)

    def pose_andando(self, t):  # desliza inclinando de leve, com o sensor piscando
        return f"desliza{t // self.ritmo % 2}"

    def pose_parada(self, t, pisca):
        self.eu.y = 0
        self.virar_para_o_cursor()
        if pisca:
            return "pisca"
        dx, dy = self.olhar_xy
        dx = -dx if self.eu.espelhada else dx
        if self.perto:  # animado: bochechas rosadas, acena e se inclina
            return f"perto{dx}{'b' if t // 4 % 2 else ''}"
        return "luz" if t % 40 > 34 else "pe" if dx == dy == 0 else f"olha{dx}{dy}"

    def cena_acenar(self):
        yield from self.ir(self.app.base)
        for _ in range(random.randint(5, 8)):
            yield from self.tocar(("acena1", 4), ("acena2", 4))
        yield from self.ficar(20)

    def cena_cliques(self):
        yield from self.ir(self.app.base)
        self.eu.espelhada = False
        x = round(self.eu.x)
        for i in range(random.randint(6, 9)):
            lado = random.choice("ed")
            alto = 34 + self.altura_chapeu() // 2
            self.objeto("clic", "clic", x - 6 if lado == "e" else x + 40, alto + i % 2 * 3)
            yield from self.tocar((f"clica_{lado}", 5))
            self.sumir("clic")
            yield from self.tocar(("pe", random.randint(2, 6)))
        yield from self.ficar(20)

    def cena_rodinha(self):
        yield from self.ir(self.app.base)
        for t in range(random.randint(45, 70)):
            self.eu.pose = f"roda{t // 2 % 3}"
            yield
        yield from self.ficar(20)

    def cena_seta(self):
        """A setinha foge pelo palco; quando ele a alcança, é levado por ela."""
        yield from self.ir(0)
        c = self.eu
        c.espelhada = False
        y = 24.0
        x = 44.0
        for t in range(56):  # perseguição: ela sempre um pouco à frente
            f = t / 55
            x = 44 + 48 * f
            y = 22 + 9 * math.sin(f * math.pi * 3)
            self.objeto("seta", f"seta{t // 3 % 2}", x, y)
            c.x = min(max(x - 50, 0), self.folga)
            c.pose = f"persegue{t // 3 % 2}"
            yield
        for t in range(1, 11):  # alcançou: a seta para na mão dele
            c.pose = "levado"
            self.objeto("seta", "seta0", x + (c.x + 41 - x) * t / 10, y + (36 - y) * t / 10)
            yield
        x0 = c.x
        for t in range(1, 41):  # e sai voando com ele
            f = t / 40
            c.x = x0 * (1 - f)
            c.y = round(8 * math.sin(math.pi * f))
            c.pose = "levado"
            self.objeto("seta", f"seta{t // 3 % 2}", c.x + 41, 36 + c.y)
            yield
        c.y = 0
        for t in range(1, 13):
            c.pose = "solta"
            self.objeto("seta", "seta0", c.x + 41 + t * 4, 36 + t * 2)
            yield
        self.sumir("seta")
        yield from self.ficar(25)

    def cena_pasta(self):
        yield from self.ir(0)
        c = self.eu
        c.espelhada = False
        self.objeto("pasta", "pasta", 46, 0)
        yield from self.tocar(("pe", 10), ("clica_e", 8))
        t = 0
        while c.x < self.folga:  # arrasta
            c.x = min(c.x + 0.8, self.folga)
            c.pose = f"arrasta{t // 4 % 2}"
            self.objeto("pasta", "pasta", c.x + 46, 3 + (t % 4 < 2))
            t += 1
            yield
        for altura in (3, 2, 1, 0, 2, 0):  # solta
            c.pose = "solta"
            self.objeto("pasta", "pasta", c.x + 46, altura)
            yield
        yield from self.tocar(("feliz", 20))
        self.sumir("pasta")
        yield from self.ficar(15)

    def preparar_sono(self):
        yield from self.tocar(("pisca", 6), ("luz", 4), ("pisca", 6))

    def zzz(self, t):
        self.por_z(34, 36 + self.altura_chapeu(), t)

    def cena_despertar(self):
        yield from self.tocar(("pisca", 6), ("clica_e", 3), ("pe", 3), ("clica_d", 3))
        yield from self.ficar(12)

    def atento(self, t):
        self.eu.pose = ("acena1" if t // 4 % 2 else "acena2") if t % 60 < 24 else (
            "pisca" if t % 34 > 31 else "pe")


MASCOTES = {m.nome: m for m in (Dupla, Capivara, Onca, Carcara, Jabuticaba, Crimpinho,
                                Clickzinho, Cafezinho, Servidorzinho)}


def _ler_config():
    try:
        return ARQUIVO_MASCOTE.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return []


def ler_mascote():
    """Nome do último mascote escolhido; a dupla se o arquivo faltar ou estiver estragado."""
    linhas = _ler_config()
    nome = linhas[0].strip() if linhas else ""
    return nome if nome in MASCOTES else Dupla.nome


def ler_dicas():
    """"Dar dicas" vem ligado; só a linha "dicas=não" desliga."""
    return "dicas=não" not in [linha.strip() for linha in _ler_config()[1:]]


def ler_fala():
    # "Falar com o cursor" também vem ligado
    return "fala=não" not in [linha.strip() for linha in _ler_config()[1:]]


def ler_tamanho():
    """"médio" se não houver a linha "tamanho=..." ou se o valor não existir."""
    for linha in _ler_config()[1:]:
        chave, _, valor = linha.strip().partition("=")
        if chave == "tamanho" and valor in TAMANHOS:
            return valor
    return "médio"


def zoom_do_tamanho(medio, tamanho):
    """Zoom inteiro do desenho em cada tamanho, a partir do zoom médio."""
    if tamanho == "pequeno":
        return max(1, min(medio - 1, round(medio * 2 / 3)))
    if tamanho == "grande":
        return max(medio + 1, round(medio * 4 / 3))
    return medio


def gravar_mascote(nome, dicas=True, fala=True, tamanho="médio"):
    try:
        ARQUIVO_MASCOTE.write_text(nome + "\n" + ("" if dicas else "dicas=não\n")
                                   + ("" if fala else "fala=não\n")
                                   + ("" if tamanho == "médio" else f"tamanho={tamanho}\n"),
                                   encoding="utf-8")
    except OSError:
        pass  # pasta protegida: só não lembra na próxima vez


# ---------------------------------------------------------------- dicas de rede do Crimpinho
DICA_PRIMEIRA_S, DICA_INTERVALO_S, DICA_DURA_S = 600, 3600, 12
DICAS = (
    "Sem rede? Confira primeiro se o cabo está bem encaixado.",
    "Um ping no gateway mostra se o problema está na rede local.",
    "Pingou um IP mas não o nome? O problema pode estar no DNS.",
    "No Windows, o comando ipconfig mostra o seu endereço IP.",
    "O tracert mostra por onde os pacotes passam até o destino.",
    "Use o nslookup para testar se o DNS está respondendo.",
    "Um cabo de par trançado vai até 100 metros por trecho.",
    "HTTPS costuma usar a porta 443; o HTTP, a porta 80.",
    "O SSH usa a porta 22 por padrão.",
    "No padrão T568B, o primeiro fio é o branco com laranja.",
    "LED de link apagado? Teste outro cabo ou outra porta.",
    "Troque a senha padrão do roteador assim que instalar.",
    "No Wi-Fi, prefira WPA3; se não houver, use WPA2.",
    "A faixa de 5 GHz é mais rápida; a de 2,4 GHz vai mais longe.",
    "IP começando com 169.254? O DHCP não respondeu.",
    "O DHCP entrega IP, máscara, gateway e DNS automaticamente.",
    "O DNS traduz nomes como exemplo.com em endereços IP.",
    "O switch liga aparelhos; o roteador liga redes diferentes.",
    "VLANs separam redes lógicas no mesmo equipamento.",
    "Antes de reiniciar o roteador, anote o que estava falhando.",
    "Etiquetar os cabos poupa horas de procura depois.",
    "Não dobre o cabo de rede com força: os fios podem partir.",
    "Evite passar cabo de rede junto de cabos de energia.",
    "Fibra óptica não sofre interferência eletromagnética.",
    "O netstat mostra as conexões e portas abertas no computador.",
    "Antes de mudar uma configuração, faça um backup dela.",
)


class Imagens(dict):
    """Cria cada imagem só quando ela aparece: a troca de mascote fica rápida."""

    def __init__(self, mestre, grades, zoom):
        super().__init__()
        self.mestre, self.grades, self.zoom = mestre, grades, zoom

    def __missing__(self, chave):
        self[chave] = img = criar_imagem(self.mestre, self.grades[chave], self.zoom)
        return img


# ---------------------------------------------------------------- programa
class Aplicativo:
    """Janela, balão, menu, mouse, sono, bandeja e fantasias: vale para qualquer mascote."""

    def __init__(self, root):
        self.root = root
        dpi = root.winfo_fpixels("1i")
        self.escala = dpi / 96
        self.zoom_medio = max(2, round(3 * self.escala))
        self.tamanho = ler_tamanho()
        self.zoom = zoom_do_tamanho(self.zoom_medio, self.tamanho)  # só o desenho muda
        self.zoom_letra = max(2, round(2 * self.escala))
        self.escolha = "automática"  # ou "nenhuma", ou o nome de uma fantasia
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

        # itens que valem para todos; os do mascote são criados em 'carregar'
        self.img_z = criar_imagem(root, LETRA_Z, self.zoom)
        self.z = self.tela.create_image(0, 0, anchor="nw", image=self.img_z, state="hidden",
                                        tags="sobre")
        self.placa = self.tela.create_rectangle(0, 0, 0, 0, fill="#fffaf0", outline=CORES["2"],
                                                state="hidden", tags="sobre")
        self.placa_texto = self.tela.create_image(0, 0, state="hidden", tags="sobre")
        self.sob_mouse = self.espera_nome = None
        self.dicas = ler_dicas()
        self.fala = ler_fala()
        self.dica, self.dica_fim, self.extra = None, 0.0, 0  # balãozinho e altura que ele pede
        self.proxima_dica, self.fila_dicas = 0.0, []
        self.area = None
        self.carregar(ler_mascote())

        self.area = area_util(root)
        self.x = self.area[2] - self.larg  # posição da janela
        self.ultima_interacao = time.monotonic()
        if eh_noite():
            self.ultima_interacao -= SONO_S  # aberto de madrugada: já começa dormindo
        self.com_sono = eh_noite()
        self.marcar_cochilo()
        self.segundos = 0
        self.balao = None
        self.fechado_por_foco = 0.0
        self.arrasto = None  # (x do ponteiro, x inicial, arrastou?, balão aberto?)
        self.oculto = False
        self.nome_cena, self.cena = "", None

        self.paradas = False  # opção "Ficar no lugar"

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

    # ----- mascote e fantasias
    def carregar(self, nome):
        """Troca o mascote: saem os itens e as imagens do anterior, entram os do novo."""
        self.cena = None
        self.fechar_dica()
        self.esconder_nome()
        self.tela.itemconfigure(self.placa_texto, image="")  # o nome antigo vai embora
        self.tela.delete("mascote")
        self.mascote = MASCOTES[nome](self)
        self.base = self.mascote.base_inicial  # onde ele descansa dentro do palco (0 a folga)
        for c in self.mascote.integrantes:
            c.item = self.tela.create_image(0, 0, anchor="nw", tags="mascote")
        desenhos = {**self.mascote.extras, **self.mascote.variantes}
        self.imagens_extras = {n: criar_imagem(self.root, g, self.zoom) for n, g in desenhos.items()}
        self.itens = {n: self.tela.create_image(0, 0, anchor="nw", image=self.imagens_extras[n],
                                                state="hidden", tags="mascote")
                      for n in self.mascote.extras}
        for n in self.mascote.atras:
            self.tela.tag_lower(self.itens[n])
        self.tela.tag_raise("sobre")
        if self.mascote.da_dicas:
            self.proxima_dica = max(self.proxima_dica, time.monotonic() + DICA_PRIMEIRA_S)
        self.img_nomes = {c: imagem_texto(self.root, [c.nome], CORES["2"], self.zoom_letra)
                          for c in self.mascote.integrantes if c.nome}
        self.fantasia, self.imagens = None, None
        self.vestir()

    def vestir(self):
        """Redesenha o mascote só quando a fantasia muda."""
        nova = {"automática": fantasia_do_dia(datetime.date.today()), "nenhuma": None}.get(
            self.escolha, self.escolha)
        if self.imagens is not None and nova == self.fantasia:
            return
        self.fantasia = nova
        self.grades = self.mascote.grades(nova)
        antigas = self.imagens  # vivas até as novas entrarem na tela
        self.imagens = Imagens(self.root, self.grades, self.zoom)
        for c in self.mascote.integrantes:
            c.desenhado = None
        self.desenhar()
        del antigas

    # ----- posição e desenho
    def posicionar(self):
        _, _, dir_, base = self.area
        self.x = min(max(self.x, self.limite_esquerdo()), dir_ - self.larg)
        alt = self.alt + self.extra
        self.root.geometry(f"{self.larg}x{alt}+{int(self.x)}+{base - alt}")

    def limite_esquerdo(self):
        """O mascote fica só em cima da bandeja, da setinha até o relógio."""
        esq, _, dir_, _ = self.area
        bandeja = inicio_da_bandeja()
        if bandeja is None or not esq <= bandeja < dir_:
            return dir_ - self.larg
        return max(esq, min(bandeja, dir_ - self.larg))

    def esticar(self, extra):
        """Altura a mais no alto da janela, para o balãozinho ou o nome."""
        self.extra = extra
        self.tela.configure(height=self.alt + extra, scrollregion=(0, -extra, self.larg, self.alt))
        self.tela.yview_moveto(0)

    def aplicar_tamanho(self, tamanho):
        """Muda o zoom do desenho sem mexer no lugar, na fantasia nem na cena em andamento."""
        self.fechar_dica()
        self.esconder_nome()
        integrantes = self.mascote.integrantes
        meio = sum(c.centro for c in integrantes) / len(integrantes)
        centro = self.x + meio * self.zoom  # fica no mesmo ponto da tela
        antigo, self.tamanho = self.zoom, tamanho
        self.zoom = zoom_do_tamanho(self.zoom_medio, tamanho)
        self.larg, self.alt = PALCO_L * self.zoom, PALCO_A * self.zoom
        self.tela.configure(width=self.larg)
        self.esticar(0)
        # objetos parados não são reposicionados a cada quadro: as coordenadas mudam aqui
        for item in (self.z, *self.itens.values()):
            x, y = self.tela.coords(item)
            self.tela.coords(item, round(x / antigo) * self.zoom, round(y / antigo) * self.zoom)
        antigas = self.img_z, self.imagens_extras, self.imagens  # vivas até as novas entrarem
        self.img_z = criar_imagem(self.root, LETRA_Z, self.zoom)
        self.tela.itemconfigure(self.z, image=self.img_z)
        nomes = {str(img): n for n, img in self.imagens_extras.items()}
        self.imagens_extras = {n: criar_imagem(self.root, g, self.zoom) for n, g in
                               {**self.mascote.extras, **self.mascote.variantes}.items()}
        for item in self.itens.values():  # cada objeto continua com o desenho que mostrava
            atual = nomes[self.tela.itemcget(item, "image")]
            self.tela.itemconfigure(item, image=self.imagens_extras[atual])
        self.imagens = Imagens(self.root, self.grades, self.zoom)
        for c in integrantes:
            c.desenhado = None
        self.desenhar()
        del antigas
        self.x = centro - meio * self.zoom
        self.posicionar()

    def por(self, item, x, y, altura):
        """Coloca um item com a base a 'y' células do chão."""
        self.tela.coords(item, round(x) * self.zoom, (PALCO_A - altura - round(y)) * self.zoom)

    def desenhar(self):
        for c in self.mascote.integrantes:
            c.x = min(max(c.x, 0), PALCO_L - c.larg)  # nunca cortado pelo palco
            estado = (c.pose, c.espelhada, round(c.x), round(c.y))
            if estado != c.desenhado:
                c.desenhado = estado
                self.tela.itemconfigure(c.item, image=self.imagens[c.raca, c.pose, c.espelhada])
                self.por(c.item, c.x, c.y, c.alt)

    def esconder_extras(self):
        for item in (self.z, *self.itens.values()):
            self.tela.itemconfigure(item, state="hidden")
        for c in self.mascote.integrantes:
            c.y = 0

    # ----- cenas: cada uma é um gerador que avança um quadro por 'yield'
    def trocar_cena(self, nome):
        self.esconder_extras()
        self.nome_cena = nome
        dono = self if nome == "cochilo" else self.mascote
        self.cena = getattr(dono, "cena_" + nome)()

    def proxima_cena(self):
        nomes = [n for n, _ in self.mascote.cenas]
        pesos = [p for _, p in self.mascote.cenas]
        if self.paradas:
            pesos[nomes.index("passeio")] = 0  # só cenas que não deslocam a janela
        if self.nome_cena != "descanso":  # sempre uma pausa entre as agitadas
            return self.trocar_cena("descanso")
        if time.monotonic() >= self.hora_do_cochilo:
            return self.trocar_cena("cochilo")
        self.trocar_cena(random.choices(nomes, pesos)[0])

    def marcar_cochilo(self):
        self.hora_do_cochilo = time.monotonic() + random.uniform(*ENTRE_COCHILOS_S)

    def cena_cochilo(self):
        """Sono curto de dia: acorda sozinho."""
        acordar = time.monotonic() + random.uniform(*COCHILO_S)
        for _ in self.mascote.cena_dormir():
            if time.monotonic() >= acordar:
                break
            yield
        self.marcar_cochilo()
        self.esconder_extras()
        yield from self.mascote.cena_despertar()

    def brincar_agora(self):
        self.fechar_balao()
        self.ultima_interacao = time.monotonic()
        opcoes = list(self.mascote.brincadeiras)
        if self.mascote.da_dicas and self.dicas:
            opcoes.append("dica")
        escolha = random.choice(opcoes)
        if escolha == "dica":
            self.mostrar_dica()
        else:
            self.trocar_cena(escolha)

    # ----- dicas: um balãozinho desenhado na própria janela, que não tira o foco do teclado
    def pode_dar_dica(self):
        return (self.mascote.da_dicas and self.dicas and not self.dica and not self.balao
                and not self.arrasto and not self.oculto and not self.com_sono and not eh_noite()
                and self.nome_cena not in ("dormir", "cochilo") and not tela_cheia())

    def proximo_texto_de_dica(self):
        if not self.fila_dicas:  # só repete depois de passar por todas
            self.fila_dicas = random.sample(DICAS, len(DICAS))
        return self.fila_dicas.pop()

    def mostrar_dica(self):
        self.proxima_dica = time.monotonic() + DICA_INTERVALO_S
        self.falar(self.proximo_texto_de_dica(), DICA_DURA_S)
        self.trocar_cena("falar")

    def pode_falar(self):
        return (self.fala and not self.dica and not self.balao and not self.arrasto
                and not self.oculto and not self.com_sono
                and self.nome_cena not in ("dormir", "cochilo") and not tela_cheia())

    def alternar_fala(self):
        self.fala = not self.fala
        if not self.fala:
            self.fechar_dica()
        gravar_mascote(self.mascote.nome, self.dicas, self.fala, self.tamanho)
        self.fechar_balao()

    def falar(self, texto, duracao):
        # balãozinho desenhado na própria janela
        self.fechar_dica()
        self.esconder_nome()
        zl = self.zoom_letra
        self.dica = texto
        self.dica_fim = time.monotonic() + duracao
        # janela estreita (pequeno): letra menor só se a maior palavra não couber
        maior = max(pixels_texto(palavra)[1] for palavra in texto.split())
        while zl > 1 and maior > self.larg // zl - 8:
            zl -= 1
        linhas = quebrar_linhas(self.dica, self.larg // zl - 14)
        self.img_dica = imagem_texto(self.root, linhas, CORES["2"], zl)
        larg = self.img_dica.width() + 8 * zl
        alt = self.img_dica.height() + 4 * zl
        ponta = 4 * zl
        c = self.mascote.integrantes[0]
        grade = self.grades[c.raca, c.pose, c.espelhada]
        cabeca = next((i for i, l in enumerate(grade) if l.strip(".")), 0)
        # a ponta encosta um pouco acima da cabeça; a janela só cresce o que faltar
        y1 = (PALCO_A - c.alt - round(c.y) + cabeca) * self.zoom - ponta - 2 * zl
        y0 = y1 - alt
        meio = c.centro * self.zoom
        x0 = int(min(max(meio - larg / 2, 0), self.larg - larg))
        x1 = x0 + larg
        self.esticar(max(0, -int(y0)))
        tags, borda, fundo = ("dica", "sobre"), CORES["2"], "#fffaf0"
        px = min(max(meio, x0 + 3 * ponta), x1 - 3 * ponta)

        def bloco(a, b, d, e, cor):
            self.tela.create_rectangle(a, b, d, e, fill=cor, width=0, tags=tags)

        bloco(x0 + zl, y0, x1 - zl, y1, borda)
        bloco(x0, y0 + zl, x1, y1 - zl, borda)
        bloco(x0 + zl, y0 + zl, x1 - zl, y1 - zl, fundo)
        for i in range(4):  # a pontinha em degraus
            meia = (4 - i) * zl
            bloco(px - meia, y1 + (i - 1) * zl, px + meia, y1 + i * zl, borda)
            bloco(px - meia + zl, y1 + (i - 1) * zl, px + meia - zl, y1 + i * zl, fundo)
        self.tela.create_image((x0 + x1) // 2, y0 + 2 * zl, anchor="n", image=self.img_dica,
                               tags=tags)
        if self.area:
            self.posicionar()

    def fechar_dica(self):
        if not self.dica:
            return
        self.dica = None
        self.tela.delete("dica")
        self.esticar(0)
        self.posicionar()

    def cuidar_das_dicas(self):
        if self.dica:
            if (time.monotonic() >= self.dica_fim or self.com_sono
                    or self.nome_cena in ("dormir", "cochilo")):
                self.fechar_dica()
        elif time.monotonic() >= self.proxima_dica and self.pode_dar_dica():
            self.mostrar_dica()

    def alternar_dicas(self):
        self.dicas = not self.dicas
        if not self.dicas:
            self.fechar_dica()
        gravar_mascote(self.mascote.nome, self.dicas, self.fala, self.tamanho)
        self.fechar_balao()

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
        self.cuidar_das_dicas()
        self.mascote.observar()
        try:
            next(self.cena)
        except StopIteration:
            self.proxima_cena()
        self.mascote.depois_do_quadro()
        self.desenhar()

    def sentir_sono(self):
        """Dorme à noite e quando ninguém está usando o PC."""
        sem_clique = time.monotonic() - self.ultima_interacao
        self.com_sono = segundos_ocioso() >= OCIOSO_S or (eh_noite() and sem_clique >= SONO_S)

    def vigiar(self):
        """A cada segundo: tela cheia; a cada 3 s: área útil e sempre-no-topo."""
        self.root.after(1000, self.vigiar)
        cheia = tela_cheia()
        if cheia != self.oculto:
            self.oculto = cheia
            if cheia:
                self.fechar_dica()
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
    def personagem_em(self, px, py):
        """Qual personagem tem um pixel pintado neste ponto do palco."""
        for c in reversed(self.mascote.integrantes):  # o da frente primeiro
            x = px // self.zoom - round(c.x)
            y = py // self.zoom - (PALCO_A - c.alt - round(c.y))
            if 0 <= x < c.larg and 0 <= y < c.alt:
                if self.grades[c.raca, c.pose, c.espelhada][y][x] != ".":
                    return c
        return None

    def passou_mouse(self, ev):
        c = self.personagem_em(ev.x, ev.y - self.extra)
        if c is self.sob_mouse:
            return
        self.esconder_nome()
        self.sob_mouse = c
        if c and c.nome:
            self.espera_nome = self.root.after(600, self.mostrar_nome, c)

    def mostrar_nome(self, c):
        x, folga = c.centro * self.zoom, round(4 * self.escala)
        img, zl = self.img_nomes[c], self.zoom_letra
        # no pequeno, letra menor se o nome for mais largo que a janela
        while self.zoom < self.zoom_medio and zl > 1 and img.width() + 2 * folga + 2 > self.larg:
            zl -= 1
            img = self.img_nome_menor = imagem_texto(self.root, [c.nome], CORES["2"], zl)
        meia = TEXTO_A * zl // 2 + 2
        if self.mascote.placa_acima:
            grade = self.grades[c.raca, c.pose, c.espelhada]
            cabeca = next(i for i, l in enumerate(grade) if l.strip("."))

        def altura(zoom):
            y = meia + (PALCO_A - 46) * zoom  # na altura de sempre, perto de quem é
            if self.mascote.placa_acima:
                topo = (PALCO_A - c.alt - round(c.y) + cabeca) * zoom
                y = max(meia, min(y, topo - meia))
            return y

        y = altura(self.zoom)
        if self.zoom < self.zoom_medio:  # não desce sobre o rosto mais do que no médio
            y = min(y, (altura(self.zoom_medio) + meia) * self.zoom // self.zoom_medio - meia)
        if self.zoom != self.zoom_medio:  # e não sai pelos lados da janela
            borda = img.width() // 2 + folga + 1
            x = min(max(x, borda), self.larg - borda)
        if y < meia:  # faltou espaço em cima: a janela cresce, como no balãozinho
            self.esticar(max(self.extra, int(meia - y)))
            self.posicionar()
        self.tela.coords(self.placa_texto, x, y)
        self.tela.itemconfigure(self.placa_texto, image=img, state="normal")
        x0, y0, x1, y1 = self.tela.bbox(self.placa_texto)
        self.tela.coords(self.placa, x0 - folga, y0 - 1, x1 + folga, y1 + 1)
        self.tela.itemconfigure(self.placa, state="normal")

    def esconder_nome(self):
        if self.espera_nome:
            self.root.after_cancel(self.espera_nome)
        self.espera_nome = self.sob_mouse = None
        for item in (self.placa, self.placa_texto):
            self.tela.itemconfigure(item, state="hidden")
        if self.extra and not self.dica:
            self.esticar(0)
            self.posicionar()

    # ----- mouse
    def apertou(self, ev):
        self.ultima_interacao = time.monotonic()
        if self.dica:  # um clique dispensa a dica; no balãozinho, só isso
            x, y = ev.x, ev.y - self.extra
            no_balao = any("dica" in self.tela.gettags(i)
                           for i in self.tela.find_overlapping(x, y, x, y))
            self.fechar_dica()
            self.trocar_cena("descanso")
            if no_balao:
                self.arrasto = None
                return
        self.esconder_nome()
        # o FocusOut pode fechar o balão antes deste clique chegar
        aberto = bool(self.balao) or time.monotonic() - self.fechado_por_foco < 0.3
        self.arrasto = (ev.x_root, self.x, False, aberto)
        self.x_antes = [c.x for c in self.mascote.integrantes]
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
            # o que a janela não andou, o mascote anda dentro do palco
            resto = (querido - self.x) / self.zoom
            menor = min(self.x_antes)
            maior = max(x + c.larg for x, c in zip(self.x_antes, self.mascote.integrantes))
            resto = min(max(resto, -menor), PALCO_L - maior)
            for x, c in zip(self.x_antes, self.mascote.integrantes):
                c.x = x + resto
            primeiro = self.mascote.integrantes[0]
            self.base = min(max(round(primeiro.x), 0), self.mascote.folga)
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
        itens = [("Ficar no lugar", self.alternar_paradas, self.paradas),
                 ("Brincar agora", self.brincar_agora, "vazio"),
                 (f"Fantasia: {self.escolha} >", lambda: self.abrir_lista("fantasia"), "vazio"),
                 (f"Mascote: {self.mascote.nome} >", lambda: self.abrir_lista("mascote"), "vazio"),
                 (f"Tamanho: {self.tamanho} >", lambda: self.abrir_lista("tamanho"), "vazio"),
                 ("Iniciar com o Windows", self.alternar_inicio, inicia_com_windows()),
                 ("Sair", self.root.destroy, "vazio")]
        if self.mascote.da_dicas:
            itens.insert(5, ("Dar dicas", self.alternar_dicas, self.dicas))
        if self.mascote.fala_cursor:
            itens.insert(5, ("Falar com o cursor", self.alternar_fala, self.fala))
        maiores = ["Iniciar com o Windows", "Falar com o cursor", "Fantasia: Dia dos Namorados >"]
        maiores += [f"Mascote: {nome} >" for nome in MASCOTES]
        maiores += [f"Tamanho: {tamanho} >" for tamanho in TAMANHOS]
        larg = max(pixels_texto(texto)[1] for texto in maiores) + 26
        for texto, acao, marca in itens:
            self.botoes.append(BotaoPixel(self.quadro, texto, acao, larg, self.zoom_letra, marca))
            self.botoes[-1].pack(pady=self.zoom_letra)
        self.mostrar_janela(foco)

    # ----- listas de escolha (mascote, fantasia e tamanho)
    def abrir_lista(self, tipo):
        """Todas as opções de uma vez, no lugar do menu."""
        self.ultima_interacao = time.monotonic()
        self.esconder_nome()
        esq, topo, dir_, base = self.area
        # mais colunas e, se preciso, letra menor, até caber na área útil
        for zoom in range(self.zoom_letra, 0, -1):
            for colunas in (3,) if tipo == "tamanho" else (2, 3, 4):  # os três numa linha
                atual = self.montar_lista(tipo, zoom, colunas)
                self.balao.update_idletasks()
                if (self.balao.winfo_reqwidth() <= dir_ - esq - 8
                        and self.balao.winfo_reqheight() <= base - topo - 8):
                    return self.mostrar_janela(atual)
        self.mostrar_janela(atual)

    def montar_lista(self, tipo, zoom, colunas):
        """Monta a janela da lista e devolve a posição da opção atual."""
        if tipo == "mascote":
            titulo, opcoes, atual = "Escolha o mascote", list(MASCOTES), self.mascote.nome
        elif tipo == "tamanho":
            titulo, opcoes, atual = "Escolha o tamanho", list(TAMANHOS), self.tamanho
        else:
            titulo, atual = "Escolha a fantasia", self.escolha
            opcoes = ["automática", *FANTASIAS, "nenhuma"]
        self.nova_janela(zoom)
        self.texto([titulo], CORES["2"], zoom=zoom).pack(pady=(0, zoom))
        if tipo == "fantasia":
            hoje = fantasia_do_dia(datetime.date.today()) or "sem fantasia"
            self.texto([f"automática hoje: {hoje}"], CORES["2"], zoom=zoom).pack()
        grade = tk.Frame(self.quadro, bg=self.quadro["bg"])
        grade.pack(pady=zoom)
        larg = max(pixels_texto(opcao)[1] for opcao in opcoes) + 26
        for i, opcao in enumerate(opcoes):
            botao = BotaoPixel(grade, opcao, lambda o=opcao: self.escolher(tipo, o), larg, zoom,
                               opcao == atual)
            botao.grid(row=i // colunas, column=i % colunas, padx=zoom, pady=zoom)
            self.botoes.append(botao)
        self.botoes.append(BotaoPixel(self.quadro, "Voltar", lambda: self.voltar_ao_menu(tipo),
                                      larg, zoom))
        self.botoes[-1].pack(pady=zoom)
        self.lista = (opcoes, colunas)
        self.balao.bind("<Escape>", lambda e: self.voltar_ao_menu(tipo))
        for tecla, dx, dy in (("Left", -1, 0), ("Right", 1, 0), ("Up", 0, -1), ("Down", 0, 1)):
            self.balao.bind(f"<{tecla}>", lambda e, x=dx, y=dy: self.andar_lista(x, y))
        return opcoes.index(atual)

    def andar_lista(self, dx, dy):
        """Setas respeitando as colunas; 'Voltar' fica embaixo de todas."""
        opcoes, colunas = self.lista
        total = len(opcoes)
        foco = self.balao.focus_get()
        i = self.botoes.index(foco) if foco in self.botoes else 0
        if i == total:  # em "Voltar"
            i = total - 1 if dy < 0 else 0 if dy > 0 else total
        elif dx:
            inicio = i - i % colunas
            i = inicio + (i - inicio + dx) % min(colunas, total - inicio)
        else:
            i += dy * colunas
            if not 0 <= i < total:
                i = total
        self.botoes[i].focus_set()

    def escolher(self, tipo, opcao):
        """Aplica na hora e deixa a lista aberta, no mesmo lugar."""
        self.ultima_interacao = time.monotonic()
        if tipo == "fantasia":
            self.escolha = opcao
            self.vestir()
        elif tipo == "tamanho":
            if opcao != self.tamanho:
                self.aplicar_tamanho(opcao)
                gravar_mascote(self.mascote.nome, self.dicas, self.fala, opcao)
                self.posicionar_balao()  # o mascote grande não fica coberto
        elif opcao != self.mascote.nome:
            self.carregar(opcao)
            gravar_mascote(opcao, self.dicas, self.fala, self.tamanho)
            self.trocar_cena("atencao")
        for botao, nome in zip(self.botoes, self.lista[0]):
            botao.marcar(nome == opcao)

    def voltar_ao_menu(self, tipo):
        self.abrir_menu(None, foco={"fantasia": 2, "mascote": 3, "tamanho": 4}[tipo])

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
    def nova_janela(self, zoom=None):
        """Moldura vazia em pixel art, com os cantos recortados."""
        self.fechar_dica()
        self.fechar_balao()
        z, fundo, borda = zoom or self.zoom_letra, "#fffaf0", CORES["2"]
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

    def texto(self, linhas, cor, negrito=False, zoom=None):
        """Label com texto em pixel art (a imagem fica guardada no próprio label)."""
        img = imagem_texto(self.root, linhas, cor, zoom or self.zoom_letra, negrito)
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
        integrantes = self.mascote.integrantes
        meio = self.x + sum(c.centro for c in integrantes) / len(integrantes) * self.zoom
        x = min(max(int(meio - w / 2), esq + 4), dir_ - w - 4)
        livre = self.mascote.altura_balao + (TOPO if self.fantasia else 0)
        y = max(base - livre * self.zoom - h - 6, topo + 4)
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
    Aplicativo(root)
    root.mainloop()


if __name__ == "__main__":
    main()
