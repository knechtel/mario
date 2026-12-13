#!/usr/bin/env python3
"""
Aventura do Pip — jogo de plataforma 2D feito com Pygame.

Controles:
  ← → / A D             andar
  Espaço / Cima / W / Z pular (segure para pular mais alto)
  Shift / X             correr
  Enter                 começar / continuar
  Esc                   sair
"""
import math
import random
import sys

import pygame

LARG, ALT = 800, 480
TILE = 40
FPS = 60

GRAV = 0.7
GRAV_SEGURANDO = 0.38
MAX_QUEDA = 12

SOLIDOS = set("XBH?PUS")

TECLAS_PULO = (pygame.K_SPACE, pygame.K_UP, pygame.K_w, pygame.K_z)


# ============================================================== FASE
def construir_fase():
    """Monta a fase em uma grade de caracteres.

    X chão   B tijolo   ? caixa de moeda   P caixa de fruta
    U caixa usada   H bloco de pedra   S tronco (pilar)
    """
    cols, linhas = 220, 12
    g = [[" "] * cols for _ in range(linhas)]

    def linha(c, r, s):
        for i, ch in enumerate(s):
            if ch != " ":
                g[r][c + i] = ch

    def pilar(c, alt):
        for r in range(10 - alt, 10):
            g[r][c] = g[r][c + 1] = "S"

    def escada(c, alt, sobe=True):
        for i in range(alt):
            h = i + 1 if sobe else alt - i
            for r in range(10 - h, 10):
                g[r][c + i] = "H"

    buracos = [(45, 46), (92, 94), (141, 142)]
    for c in range(cols):
        if not any(a <= c <= b for a, b in buracos):
            g[10][c] = g[11][c] = "X"

    linha(14, 6, "?BPB?")
    linha(16, 2, "?")
    pilar(24, 2)
    pilar(33, 3)
    pilar(40, 3)
    linha(52, 6, "B?B")
    linha(56, 3, "BBBBBB")
    linha(63, 3, "BB?")
    linha(70, 6, "B?B?B")
    linha(80, 6, "?  ?  ?")
    linha(83, 2, "P")
    linha(98, 6, "BBPBB")
    linha(106, 6, "?  ?  ?")
    linha(109, 2, "?")
    escada(118, 4)
    escada(124, 4, sobe=False)
    escada(137, 4)
    escada(143, 4, sobe=False)
    linha(150, 6, "BPB?B")
    linha(165, 6, "??")
    pilar(175, 2)
    escada(185, 8)

    inimigos = [
        (22, "bolota"), (30, "bolota"), (37, "bolota"), (50, "bolota"),
        (58, "bolota"), (60, "bolota"), (64, "bolota"), (66, "bolota"),
        (75, "espinho"), (78, "bolota"), (88, "bolota"), (90, "bolota"),
        (100, "espinho"), (105, "bolota"), (108, "bolota"), (114, "bolota"),
        (131, "espinho"), (133, "bolota"), (150, "bolota"), (152, "bolota"),
        (160, "espinho"), (165, "bolota"), (167, "bolota"), (178, "espinho"),
        (180, "bolota"),
    ]

    moedas = []
    moedas += [(c, 7) for c in range(27, 30)]
    moedas += [(c, 2) for c in range(57, 61)]
    moedas += [(c, 7) for c in range(92, 95)]
    moedas += [(c, 5) for c in range(110, 114)]
    moedas += [(c, 7) for c in range(155, 161)]
    moedas += [(c, 4) for c in range(195, 198)]

    return g, inimigos, moedas, 201


class Fase:
    def __init__(self):
        self.grid, self.inimigos, self.moedas, self.bandeira_col = construir_fase()
        self.linhas = len(self.grid)
        self.cols = len(self.grid[0])
        self.largura = self.cols * TILE

    def tile(self, c, r):
        if 0 <= r < self.linhas and 0 <= c < self.cols:
            return self.grid[r][c]
        return " "

    def solido(self, c, r):
        return self.tile(c, r) in SOLIDOS

    def colisores(self, rect):
        c0, c1 = rect.left // TILE, (rect.right - 1) // TILE
        r0, r1 = rect.top // TILE, (rect.bottom - 1) // TILE
        res = []
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                if self.solido(c, r):
                    res.append((pygame.Rect(c * TILE, r * TILE, TILE, TILE), (c, r)))
        return res


def mover(ent, fase):
    """Move a entidade eixo por eixo, resolvendo colisões com a fase.

    Retorna (blocos atingidos com a cabeça, bateu_na_parede).
    """
    cabeca = []
    parede = False
    ent.no_chao = False

    ent.x += ent.vx
    r = ent.rect()
    for tr, _ in fase.colisores(r):
        if not r.colliderect(tr):
            continue
        if ent.vx > 0:
            ent.x = tr.left - ent.w
        elif ent.vx < 0:
            ent.x = tr.right
        parede = True
        r = ent.rect()

    ent.y += ent.vy
    r = ent.rect()
    for tr, cr in fase.colisores(r):
        if not r.colliderect(tr):
            continue
        if ent.vy > 0:
            ent.y = tr.top - ent.h
            ent.no_chao = True
        elif ent.vy < 0:
            ent.y = tr.bottom
            cabeca.append(cr)
        r = ent.rect()
    if ent.no_chao or cabeca:
        ent.vy = 0
    return cabeca, parede


# ============================================================== ENTIDADES
class Jogador:
    def __init__(self, x, y_chao):
        self.w, self.h = 28, 36
        self.x, self.y = float(x), float(y_chao - self.h)
        self.vx = self.vy = 0.0
        self.grande = False
        self.no_chao = False
        self.dir = 1
        self.invenc = 0
        self.anim = 0.0
        self.coyote = 0
        self.buffer_pulo = 0
        self.visivel = True

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)

    def crescer(self):
        if not self.grande:
            self.grande = True
            self.y -= 34
            self.h = 70

    def encolher(self):
        self.grande = False
        self.y += 34
        self.h = 36
        self.invenc = 120

    def atualizar(self, teclas, fase):
        esq = teclas[pygame.K_LEFT] or teclas[pygame.K_a]
        dirt = teclas[pygame.K_RIGHT] or teclas[pygame.K_d]
        correr = teclas[pygame.K_LSHIFT] or teclas[pygame.K_RSHIFT] or teclas[pygame.K_x]
        segurando = any(teclas[k] for k in TECLAS_PULO)

        maxv = 6.0 if correr else 3.8
        acel = 0.3 if self.no_chao else 0.2
        if esq and not dirt:
            self.vx -= acel
            self.dir = -1
        elif dirt and not esq:
            self.vx += acel
            self.dir = 1
        else:
            self.vx *= 0.85 if self.no_chao else 0.97
            if abs(self.vx) < 0.15:
                self.vx = 0
        if self.vx > maxv:
            self.vx = max(maxv, self.vx - 0.3)
        elif self.vx < -maxv:
            self.vx = min(-maxv, self.vx + 0.3)

        # "coyote time" e buffer de pulo deixam o controle mais justo
        self.coyote = 6 if self.no_chao else max(0, self.coyote - 1)
        if self.buffer_pulo > 0:
            if self.coyote > 0:
                self.vy = -(10.5 + abs(self.vx) * 0.3)
                self.coyote = 0
                self.buffer_pulo = 0
            else:
                self.buffer_pulo -= 1

        g = GRAV_SEGURANDO if (segurando and self.vy < 0) else GRAV
        self.vy = min(self.vy + g, MAX_QUEDA)

        cabeca, parede = mover(self, fase)
        if parede:
            self.vx = 0
        if self.no_chao:
            self.anim += abs(self.vx) * 0.12
        if self.invenc > 0:
            self.invenc -= 1
        return cabeca, segurando


class Inimigo:
    def __init__(self, x, y_chao, tipo):
        self.tipo = tipo
        self.w, self.h = 32, 30
        self.x, self.y = float(x), float(y_chao - self.h)
        self.vx, self.vy = -1.0, 0.0
        self.no_chao = False
        self.ativo = False
        self.estado = "vivo"
        self.timer = 0
        self.anim = 0

    @property
    def vivo(self):
        return self.estado == "vivo"

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)

    def esmagar(self):
        self.estado = "esmagado"
        self.timer = 30

    def derrubar(self):
        self.estado = "derrubado"
        self.vy = -7
        self.vx = random.choice((-1.5, 1.5))

    def atualizar(self, fase, cam):
        if not self.ativo:
            if self.x < cam + LARG + 40:
                self.ativo = True
            else:
                return
        if self.estado == "esmagado":
            self.timer -= 1
            return
        if self.estado == "derrubado":
            self.vy += 0.5
            self.x += self.vx
            self.y += self.vy
            return
        self.vy = min(self.vy + 0.6, MAX_QUEDA)
        antes = self.vx
        _, parede = mover(self, fase)
        if parede:
            self.vx = -antes
        self.anim += 1

    def remover(self, cam):
        return ((self.estado == "esmagado" and self.timer <= 0)
                or self.y > ALT + 100 or self.x < cam - 300)


class Fruta:
    """Fruta estelar: faz o Pip crescer."""

    def __init__(self, c, r):
        self.w = self.h = 32
        self.x, self.y = float(c * TILE + 4), float(r * TILE)
        self.vx, self.vy = 2.0, 0.0
        self.emergindo = 34
        self.no_chao = False

    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), self.w, self.h)

    def atualizar(self, fase):
        if self.emergindo > 0:
            self.y -= 1
            self.emergindo -= 1
            return
        self.vy = min(self.vy + 0.6, MAX_QUEDA)
        antes = self.vx
        _, parede = mover(self, fase)
        if parede:
            self.vx = -antes


class Particula:
    def __init__(self, x, y, vx, vy, cor, vida=60, tam=10):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.cor, self.vida, self.tam = cor, vida, tam

    def atualizar(self):
        self.vy += 0.5
        self.x += self.vx
        self.y += self.vy
        self.vida -= 1


class MoedaPulando:
    def __init__(self, x, y):
        self.x, self.y, self.vy, self.vida = x, y, -9.0, 32

    def atualizar(self):
        self.vy += 0.6
        self.y += self.vy
        self.vida -= 1


class TextoFlutuante:
    def __init__(self, x, y, texto):
        self.x, self.y, self.texto, self.vida = x, y, texto, 45

    def atualizar(self):
        self.y -= 1
        self.vida -= 1


# ============================================================== GRÁFICOS
def criar_ceu():
    s = pygame.Surface((LARG, ALT))
    topo, base = (94, 166, 235), (190, 228, 250)
    for y in range(ALT):
        t = y / ALT
        cor = [int(topo[i] + (base[i] - topo[i]) * t) for i in range(3)]
        pygame.draw.line(s, cor, (0, y), (LARG, y))
    return s


def criar_tiles():
    rnd = random.Random(7)
    t = {}

    terra = pygame.Surface((TILE, TILE))
    terra.fill((134, 84, 46))
    for _ in range(7):
        x, y = rnd.randrange(3, TILE - 3), rnd.randrange(3, TILE - 3)
        pygame.draw.circle(terra, (110, 66, 36), (x, y), rnd.choice((2, 3)))
    t["terra"] = terra

    grama = terra.copy()
    pygame.draw.rect(grama, (88, 180, 72), (0, 0, TILE, 12))
    for x in range(0, TILE, 8):
        pygame.draw.circle(grama, (88, 180, 72), (x + 4, 12), 4)
    pygame.draw.line(grama, (130, 214, 100), (0, 1), (TILE, 1), 2)
    t["grama"] = grama

    tijolo = pygame.Surface((TILE, TILE))
    tijolo.fill((196, 112, 70))
    arg = (120, 64, 40)
    for i, y in enumerate((0, 10, 20, 30)):
        pygame.draw.line(tijolo, arg, (0, y), (TILE, y), 2)
        off = 0 if i % 2 == 0 else 10
        for x in range(off, TILE, 20):
            pygame.draw.line(tijolo, arg, (x, y), (x, y + 10), 2)
    pygame.draw.rect(tijolo, arg, tijolo.get_rect(), 2)
    t["B"] = tijolo

    caixa = pygame.Surface((TILE, TILE))
    caixa.fill((40, 120, 170))
    pygame.draw.rect(caixa, (70, 170, 215), (3, 3, TILE - 6, TILE - 6))
    pygame.draw.rect(caixa, (20, 70, 110), caixa.get_rect(), 3)
    for cx, cy in ((7, 7), (TILE - 8, 7), (7, TILE - 8), (TILE - 8, TILE - 8)):
        pygame.draw.circle(caixa, (20, 70, 110), (cx, cy), 2)
    t["?"] = caixa

    usada = pygame.Surface((TILE, TILE))
    usada.fill((128, 116, 104))
    pygame.draw.rect(usada, (90, 80, 72), usada.get_rect(), 3)
    for cx, cy in ((7, 7), (TILE - 8, 7), (7, TILE - 8), (TILE - 8, TILE - 8)):
        pygame.draw.circle(usada, (90, 80, 72), (cx, cy), 2)
    t["U"] = usada

    pedra = pygame.Surface((TILE, TILE))
    pedra.fill((150, 152, 164))
    pygame.draw.polygon(pedra, (196, 198, 210), [(0, 0), (TILE, 0), (TILE - 6, 6), (6, 6), (6, TILE - 6), (0, TILE)])
    pygame.draw.polygon(pedra, (96, 98, 112), [(TILE, TILE), (0, TILE), (6, TILE - 6), (TILE - 6, TILE - 6), (TILE - 6, 6), (TILE, 0)])
    t["H"] = pedra

    tronco = pygame.Surface((TILE, TILE))
    tronco.fill((150, 100, 56))
    for x in range(4, TILE, 9):
        pygame.draw.line(tronco, (118, 76, 40), (x, 0), (x, TILE), 2)
    t["S"] = tronco
    topo = tronco.copy()
    pygame.draw.rect(topo, (118, 76, 40), (0, 0, TILE, 12))
    pygame.draw.rect(topo, (222, 186, 130), (0, 0, TILE, 9))
    t["S_topo"] = topo
    return t


def sprite_jogador(grande, quadro, no_ar):
    h = 70 if grande else 36
    s = pygame.Surface((32, h), pygame.SRCALPHA)
    pele, roupa, gorro, bota = (250, 205, 160), (40, 160, 150), (240, 130, 40), (90, 56, 30)
    cachecol = (210, 50, 60)
    if grande:
        cab_c, cab_r = (16, 13), 11
        corpo = pygame.Rect(5, 23, 22, 28)
        perna_y, perna_h, perna_w = 51, 19, 8
    else:
        cab_c, cab_r = (16, 10), 9
        corpo = pygame.Rect(6, 18, 20, 11)
        perna_y, perna_h, perna_w = 29, 7, 7

    # pernas
    if no_ar:
        offs = (-3, 3)
    else:
        a = math.sin(quadro) * 3
        offs = (a, -a)
    pygame.draw.rect(s, bota, (8 + offs[0], perna_y, perna_w, perna_h), border_radius=2)
    pygame.draw.rect(s, bota, (17 + offs[1], perna_y, perna_w, perna_h), border_radius=2)
    # corpo
    pygame.draw.rect(s, roupa, corpo, border_radius=5)
    if grande:
        pygame.draw.line(s, (30, 120, 112), (16, corpo.top + 4), (16, corpo.bottom - 2), 2)
        pygame.draw.circle(s, (250, 220, 90), (12, corpo.top + 14), 2)
    # cachecol esvoaçando para trás
    pygame.draw.rect(s, cachecol, (corpo.left, corpo.top - 2, corpo.width, 5), border_radius=2)
    pygame.draw.polygon(s, cachecol, [(corpo.left + 2, corpo.top), (0, corpo.top + 7), (4, corpo.top + 9)])
    # cabeça
    pygame.draw.circle(s, pele, cab_c, cab_r)
    # gorro com pompom
    cx, cy = cab_c
    pygame.draw.ellipse(s, gorro, (cx - cab_r - 1, cy - cab_r - 2, cab_r * 2 + 2, cab_r + 4))
    pygame.draw.rect(s, (200, 100, 30), (cx - cab_r - 1, cy - 2, cab_r * 2 + 2, 3))
    pygame.draw.circle(s, (255, 240, 220), (cx - cab_r + 2, cy - cab_r - 1), 3)
    # olho e bochecha
    pygame.draw.circle(s, (30, 30, 40), (cx + cab_r // 2 + 1, cy + 3), 2)
    pygame.draw.circle(s, (245, 160, 150), (cx + cab_r // 2 - 3, cy + cab_r // 2 + 2), 2)
    return s


def desenhar_inimigo(tela, e, cam, quadro):
    r = e.rect().move(-int(cam), 0)
    if e.estado == "esmagado":
        pygame.draw.ellipse(tela, (130, 80, 40), (r.x, r.bottom - 10, r.w, 10))
        return
    surf = pygame.Surface((32, 30), pygame.SRCALPHA)
    passo = (e.anim // 10) % 2
    if e.tipo == "bolota":
        pygame.draw.ellipse(surf, (80, 50, 30), (2 + passo * 4, 24, 10, 6))
        pygame.draw.ellipse(surf, (80, 50, 30), (20 - passo * 4, 24, 10, 6))
        pygame.draw.ellipse(surf, (176, 112, 60), (1, 8, 30, 20))
        pygame.draw.ellipse(surf, (110, 70, 36), (0, 2, 32, 14))
        for x in range(4, 30, 6):
            pygame.draw.line(surf, (88, 54, 28), (x, 5), (x + 3, 12), 1)
        pygame.draw.line(surf, (88, 54, 28), (16, 2), (18, -2), 3)
        olho = (30, 20, 10)
    else:  # espinho
        for i in range(5):
            x = 3 + i * 6.5
            pygame.draw.polygon(surf, (230, 230, 240), [(x, 10), (x + 3, 0), (x + 6, 10)])
        pygame.draw.ellipse(surf, (80, 40, 90), (2 + passo * 4, 24, 10, 6))
        pygame.draw.ellipse(surf, (80, 40, 90), (20 - passo * 4, 24, 10, 6))
        pygame.draw.ellipse(surf, (150, 70, 170), (1, 6, 30, 22))
        olho = (20, 10, 30)
    # olhos olhando para onde anda
    d = -2 if e.vx < 0 else 2
    for ox in (10, 20):
        pygame.draw.circle(surf, (255, 255, 255), (ox, 16), 4)
        pygame.draw.circle(surf, olho, (ox + d, 17), 2)
    if e.tipo == "espinho":
        pygame.draw.line(surf, olho, (6, 10), (13, 13), 2)
        pygame.draw.line(surf, olho, (26, 10), (19, 13), 2)
    if e.estado == "derrubado":
        surf = pygame.transform.flip(surf, False, True)
    tela.blit(surf, r.topleft)


def desenhar_fruta(tela, f, cam, quadro):
    x, y = int(f.x - cam), int(f.y)
    brilho = 30 * math.sin(quadro * 0.2)
    cor = (255, int(150 + brilho), 40)
    pygame.draw.circle(tela, cor, (x + 16, y + 18), 14)
    pygame.draw.circle(tela, (255, 220, 150), (x + 11, y + 13), 4)
    pygame.draw.ellipse(tela, (70, 170, 70), (x + 16, y, 14, 8))
    pygame.draw.line(tela, (90, 60, 30), (x + 16, y + 6), (x + 16, y + 1), 2)


def desenhar_moeda(tela, cx, cy, quadro):
    larg = max(2, int(abs(math.cos(quadro * 0.08)) * 16))
    pygame.draw.ellipse(tela, (200, 140, 20), (cx - larg // 2, cy - 13, larg, 26))
    if larg > 6:
        pygame.draw.ellipse(tela, (255, 215, 60), (cx - larg // 2 + 2, cy - 11, larg - 4, 22))
        pygame.draw.line(tela, (255, 250, 200), (cx, cy - 6), (cx, cy + 6), 2)


# ============================================================== JOGO
class Jogo:
    def __init__(self):
        pygame.init()
        self.tela = pygame.display.set_mode((LARG, ALT))
        pygame.display.set_caption("Aventura do Pip")
        self.relogio = pygame.time.Clock()
        self.fonte = pygame.font.Font(None, 30)
        self.fonte_p = pygame.font.Font(None, 22)
        self.fonte_g = pygame.font.Font(None, 72)
        self.ceu = criar_ceu()
        self.tiles = criar_tiles()
        self.sprites = {}
        self.quadro = 0
        self.estado = "titulo"
        self.vidas, self.pontos, self.moedas = 3, 0, 0
        self.iniciar_fase()

    # ---------------------------------------------------------- estado
    def novo_jogo(self):
        self.vidas, self.pontos, self.moedas = 3, 0, 0
        self.iniciar_fase()
        self.preparar()

    def preparar(self):
        self.estado = "preparar"
        self.timer = 120

    def iniciar_fase(self):
        self.fase = Fase()
        chao = 10 * TILE
        self.jogador = Jogador(2 * TILE, chao)
        self.inimigos = [Inimigo(c * TILE + 4, chao, t) for c, t in self.fase.inimigos]
        self.moedas_soltas = [pygame.Rect(c * TILE + 12, r * TILE + 6, 16, 28) for c, r in self.fase.moedas]
        self.itens, self.pulos_moeda, self.particulas, self.textos = [], [], [], []
        self.batidas = {}
        self.cam = 0.0
        self.tempo = 300
        self.cont_tempo = 0
        self.combo = 0
        self.bandeira_y = 2 * TILE
        self.sub = None

    def morrer(self):
        self.estado = "morrendo"
        self.timer = 0
        self.jogador.vy = -11
        self.jogador.grande = False
        self.jogador.h = 36

    def ferir(self):
        if self.jogador.grande:
            self.jogador.encolher()
        else:
            self.morrer()

    def ganhar_pontos(self, valor, x, y):
        self.pontos += valor
        self.textos.append(TextoFlutuante(x, y, str(valor)))

    # ---------------------------------------------------------- blocos
    def bater_bloco(self, c, r):
        t = self.fase.grid[r][c]
        j = self.jogador
        if t in "?P":
            self.fase.grid[r][c] = "U"
            self.batidas[(c, r)] = 10
            if t == "?":
                self.moedas += 1
                self.pulos_moeda.append(MoedaPulando(c * TILE + 20, r * TILE - 10))
                self.ganhar_pontos(200, c * TILE + 8, r * TILE - 30)
            else:
                self.itens.append(Fruta(c, r))
        elif t == "B":
            if j.grande:
                self.fase.grid[r][c] = " "
                for vx, vy in ((-2, -9), (2, -9), (-1.5, -6), (1.5, -6)):
                    self.particulas.append(Particula(c * TILE + 20, r * TILE + 20, vx, vy, (196, 112, 70)))
                self.pontos += 50
            else:
                self.batidas[(c, r)] = 10
        else:
            return
        # derruba inimigos que estavam em cima do bloco
        topo = r * TILE
        for e in self.inimigos:
            er = e.rect()
            if e.vivo and abs(er.bottom - topo) <= 4 and er.right > c * TILE and er.left < (c + 1) * TILE:
                e.derrubar()
                self.ganhar_pontos(100, er.x, er.y - 20)

    # ---------------------------------------------------------- update
    def atualizar(self):
        self.quadro += 1
        if self.estado == "preparar":
            self.timer -= 1
            if self.timer <= 0:
                self.estado = "jogando"
        elif self.estado == "jogando":
            self.atualizar_jogando()
        elif self.estado == "morrendo":
            self.atualizar_morte()
        elif self.estado == "vitoria":
            self.atualizar_vitoria()
        self.atualizar_efeitos()

    def atualizar_efeitos(self):
        for k in list(self.batidas):
            self.batidas[k] -= 1
            if self.batidas[k] <= 0:
                del self.batidas[k]
        for lista in (self.particulas, self.pulos_moeda, self.textos):
            for p in lista:
                p.atualizar()
            lista[:] = [p for p in lista if p.vida > 0]

    def atualizar_jogando(self):
        teclas = pygame.key.get_pressed()
        j = self.jogador
        cabeca, segurando = j.atualizar(teclas, self.fase)

        if j.x < self.cam:
            j.x = self.cam
            j.vx = max(j.vx, 0)

        if cabeca:
            centro = j.x + j.w / 2
            c, r = min(cabeca, key=lambda cr: abs(cr[0] * TILE + TILE / 2 - centro))
            self.bater_bloco(c, r)

        alvo = j.x - LARG * 0.4
        self.cam = max(self.cam, min(alvo, self.fase.largura - LARG))

        if j.no_chao:
            self.combo = 0

        # inimigos
        for e in self.inimigos:
            e.atualizar(self.fase, self.cam)
        vivos = [e for e in self.inimigos if e.vivo and e.ativo]
        for i, a in enumerate(vivos):
            for b in vivos[i + 1:]:
                if a.rect().colliderect(b.rect()):
                    a.vx, b.vx = -a.vx, -b.vx
                    sep = 1 if a.x < b.x else -1
                    a.x -= sep
                    b.x += sep

        jr = j.rect()
        for e in vivos:
            if not jr.colliderect(e.rect()):
                continue
            if e.tipo == "bolota" and j.vy > 0 and jr.bottom - e.rect().top < 18:
                e.esmagar()
                j.vy = -11 if segurando else -7
                self.combo += 1
                self.ganhar_pontos(100 * self.combo, e.x, e.y - 20)
            elif j.invenc == 0:
                self.ferir()
                if self.estado != "jogando":
                    return
        self.inimigos = [e for e in self.inimigos if not e.remover(self.cam)]

        # itens
        for f in self.itens:
            f.atualizar(self.fase)
            if f.emergindo <= 0 and f.rect().colliderect(j.rect()):
                f.coletado = True
                j.crescer()
                self.ganhar_pontos(1000, f.x, f.y - 20)
        self.itens = [f for f in self.itens if not getattr(f, "coletado", False) and f.y < ALT + 50]

        # moedas
        jr = j.rect()
        restantes = []
        for m in self.moedas_soltas:
            if jr.colliderect(m):
                self.moedas += 1
                self.pontos += 200
            else:
                restantes.append(m)
        self.moedas_soltas = restantes
        if self.moedas >= 100:
            self.moedas -= 100
            self.vidas += 1
            self.textos.append(TextoFlutuante(j.x, j.y - 20, "+1 VIDA"))

        # tempo
        self.cont_tempo += 1
        if self.cont_tempo >= 24:
            self.cont_tempo = 0
            self.tempo -= 1
            if self.tempo <= 0:
                self.morrer()
                return

        if j.y > ALT:
            self.morrer()
            return

        # bandeira
        mastro_x = self.fase.bandeira_col * TILE + TILE // 2 - 2
        if j.rect().right >= mastro_x:
            self.estado = "vitoria"
            self.sub = "escorregar"
            altura = max(0, 10 * TILE - j.rect().bottom)
            bonus = 5000 if altura > 7 * TILE else 100 * (1 + altura // TILE) * 4
            self.ganhar_pontos(bonus, mastro_x + 10, j.y)
            j.x = mastro_x - j.w + 4
            j.vx = j.vy = 0
            j.dir = 1

    def atualizar_morte(self):
        self.timer += 1
        j = self.jogador
        if self.timer > 30:
            j.vy += 0.5
            j.y += j.vy
        if self.timer > 150:
            self.vidas -= 1
            if self.vidas > 0:
                self.iniciar_fase()
                self.preparar()
            else:
                self.estado = "gameover"

    def atualizar_vitoria(self):
        j = self.jogador
        chao = 10 * TILE
        if self.sub == "escorregar":
            if j.y + j.h < chao:
                j.y = min(j.y + 4, chao - j.h)
            if self.bandeira_y < chao - 40:
                self.bandeira_y += 4
            if j.y + j.h >= chao and self.bandeira_y >= chao - 40:
                self.sub = "andar"
                j.x += j.w
        elif self.sub == "andar":
            j.x += 2.5
            j.anim += 0.3
            j.no_chao = True
            porta = (self.fase.bandeira_col + 6) * TILE + 30
            if j.x >= porta:
                j.visivel = False
                self.sub = "contar"
        elif self.sub == "contar":
            if self.tempo > 0:
                passo = min(2, self.tempo)
                self.tempo -= passo
                self.pontos += 50 * passo
            else:
                self.sub = "fim"

    # ---------------------------------------------------------- desenho
    def desenhar_fundo(self):
        self.tela.blit(self.ceu, (0, 0))
        # montanhas distantes
        off = self.cam * 0.2
        for i in range(-1, 6):
            bx = i * 260 - off % 260
            h = 150 + (i * 53 + int(off // 260) * 53) % 70
            pygame.draw.polygon(self.tela, (140, 180, 200), [(bx - 40, 400), (bx + 110, 400 - h), (bx + 260, 400)])
            pygame.draw.polygon(self.tela, (235, 245, 250), [(bx + 80, 400 - h + 30), (bx + 110, 400 - h), (bx + 140, 400 - h + 30), (bx + 110, 400 - h + 22)])
        # colinas
        off = self.cam * 0.5
        for i in range(-1, 5):
            bx = i * 300 - off % 300
            pygame.draw.ellipse(self.tela, (110, 190, 100), (bx, 330, 260, 160))
        # nuvens
        off = self.cam * 0.3
        for i in range(-1, 5):
            k = i + int(off // 240)
            bx = i * 240 - off % 240 + (k * 37) % 60
            by = 50 + (k * 71) % 90
            for dx, dy, r in ((0, 10, 18), (20, 0, 24), (44, 8, 20), (24, 16, 18)):
                pygame.draw.circle(self.tela, (255, 255, 255), (int(bx + dx), by + dy), r)

    def desenhar_fase(self):
        c0 = int(self.cam // TILE)
        c1 = c0 + LARG // TILE + 2
        g = self.fase
        for r in range(g.linhas):
            for c in range(c0, min(c1, g.cols)):
                t = g.grid[r][c]
                if t == " ":
                    continue
                x = c * TILE - int(self.cam)
                y = r * TILE
                if (c, r) in self.batidas:
                    y -= int(math.sin(self.batidas[(c, r)] / 10 * math.pi) * 10)
                if t == "X":
                    img = self.tiles["grama"] if g.tile(c, r - 1) != "X" else self.tiles["terra"]
                elif t == "S":
                    img = self.tiles["S_topo"] if g.tile(c, r - 1) != "S" else self.tiles["S"]
                elif t == "P":
                    img = self.tiles["?"]
                else:
                    img = self.tiles[t]
                self.tela.blit(img, (x, y))
                if t in "?P":
                    b = int(200 + 55 * math.sin(self.quadro * 0.1 + c))
                    pts = [(x + 20, y + 9), (x + 30, y + 20), (x + 20, y + 31), (x + 10, y + 20)]
                    pygame.draw.polygon(self.tela, (b, b, 255), pts)
                    pygame.draw.polygon(self.tela, (20, 70, 110), pts, 2)

    def desenhar_bandeira(self):
        col = self.fase.bandeira_col
        mx = col * TILE + TILE // 2 - 2 - int(self.cam)
        if mx > LARG + 300:
            return
        pygame.draw.rect(self.tela, (230, 230, 230), (mx, TILE + 10, 4, 9 * TILE - 10))
        pygame.draw.circle(self.tela, (255, 210, 60), (mx + 2, TILE + 8), 7)
        by = int(self.bandeira_y)
        pygame.draw.polygon(self.tela, (220, 60, 80), [(mx, by), (mx - 44, by + 16), (mx, by + 32)])
        pygame.draw.circle(self.tela, (255, 255, 255), (mx - 14, by + 16), 5)
        # torre de pedra
        tx = (col + 5) * TILE - int(self.cam)
        chao = 10 * TILE
        pygame.draw.rect(self.tela, (170, 160, 150), (tx, chao - 160, 120, 160))
        for y in range(chao - 160, chao, 20):
            pygame.draw.line(self.tela, (130, 120, 112), (tx, y), (tx + 120, y), 2)
        for i in range(4):
            pygame.draw.rect(self.tela, (170, 160, 150), (tx + i * 32, chao - 180, 22, 20))
        pygame.draw.rect(self.tela, (60, 40, 30), (tx + 40, chao - 60, 40, 60), border_top_left_radius=20, border_top_right_radius=20)
        pygame.draw.rect(self.tela, (110, 170, 230), (tx + 50, chao - 130, 20, 26))

    def desenhar_jogador(self):
        j = self.jogador
        if not j.visivel:
            return
        if j.invenc and (j.invenc // 4) % 2:
            return
        morto = self.estado == "morrendo"
        quadro = int(j.anim) % 6 if not morto else 0
        chave = (j.grande, quadro, not j.no_chao)
        if chave not in self.sprites:
            self.sprites[chave] = sprite_jogador(j.grande, quadro * math.pi / 3, not j.no_chao)
        img = self.sprites[chave]
        if j.dir < 0:
            img = pygame.transform.flip(img, True, False)
        if morto:
            img = pygame.transform.flip(img, False, True)
        self.tela.blit(img, (int(j.x - self.cam) - 2, int(j.y)))

    def texto(self, txt, fonte, cor, centro=None, pos=None):
        sombra = fonte.render(txt, True, (0, 0, 0))
        img = fonte.render(txt, True, cor)
        r = img.get_rect()
        if centro:
            r.center = centro
        else:
            r.topleft = pos
        self.tela.blit(sombra, r.move(2, 2))
        self.tela.blit(img, r)

    def desenhar_hud(self):
        b = (255, 255, 255)
        self.texto(f"PONTOS {self.pontos:06d}", self.fonte, b, pos=(20, 12))
        self.texto(f"MOEDAS x{self.moedas:02d}", self.fonte, b, pos=(240, 12))
        self.texto("FASE 1", self.fonte, b, pos=(430, 12))
        self.texto(f"TEMPO {self.tempo:03d}", self.fonte, b, pos=(560, 12))
        self.texto(f"VIDAS {self.vidas}", self.fonte, (255, 120, 140), pos=(690, 12))

    def desenhar_mundo(self):
        self.desenhar_fundo()
        for f in self.itens:
            desenhar_fruta(self.tela, f, self.cam, self.quadro)
        self.desenhar_bandeira()
        self.desenhar_fase()
        for m in self.moedas_soltas:
            if -40 < m.x - self.cam < LARG + 40:
                desenhar_moeda(self.tela, int(m.centerx - self.cam), m.centery, self.quadro)
        for p in self.pulos_moeda:
            desenhar_moeda(self.tela, int(p.x - self.cam), int(p.y), self.quadro * 4)
        for e in self.inimigos:
            if e.ativo:
                desenhar_inimigo(self.tela, e, self.cam, self.quadro)
        self.desenhar_jogador()
        for p in self.particulas:
            pygame.draw.rect(self.tela, p.cor, (int(p.x - self.cam), int(p.y), p.tam, p.tam))
        for t in self.textos:
            self.texto(t.texto, self.fonte_p, (255, 255, 255), centro=(int(t.x - self.cam) + 16, int(t.y)))
        self.desenhar_hud()

    def desenhar(self):
        meio = (LARG // 2, ALT // 2)
        if self.estado == "titulo":
            self.desenhar_mundo()
            veu = pygame.Surface((LARG, ALT), pygame.SRCALPHA)
            veu.fill((0, 0, 0, 120))
            self.tela.blit(veu, (0, 0))
            self.texto("AVENTURA DO PIP", self.fonte_g, (255, 210, 80), centro=(LARG // 2, 140))
            if (self.quadro // 30) % 2 == 0:
                self.texto("Pressione ENTER para começar", self.fonte, (255, 255, 255), centro=(LARG // 2, 240))
            for i, l in enumerate(("Setas / A D: andar     Shift / X: correr",
                                   "Espaço / Cima / W / Z: pular (segure para ir mais alto)",
                                   "Pule em cima das bolotas  —  cuidado com os espinhos!",
                                   "Bata nas caixas de cristal por baixo para ganhar moedas e frutas")):
                self.texto(l, self.fonte_p, (230, 230, 230), centro=(LARG // 2, 310 + i * 28))
        elif self.estado == "preparar":
            self.tela.fill((0, 0, 0))
            self.texto("FASE 1", self.fonte_g, (255, 255, 255), centro=(LARG // 2, 190))
            self.texto(f"VIDAS x {self.vidas}", self.fonte_g, (255, 120, 140), centro=(LARG // 2, 270))
        elif self.estado == "gameover":
            self.tela.fill((0, 0, 0))
            self.texto("FIM DE JOGO", self.fonte_g, (255, 80, 80), centro=(LARG // 2, 190))
            self.texto(f"Pontuação: {self.pontos}", self.fonte, (255, 255, 255), centro=meio)
            self.texto("Pressione ENTER", self.fonte, (200, 200, 200), centro=(LARG // 2, 320))
        else:
            self.desenhar_mundo()
            if self.estado == "vitoria" and self.sub == "fim":
                self.texto("FASE CONCLUÍDA!", self.fonte_g, (255, 220, 90), centro=(LARG // 2, 170))
                self.texto(f"Pontuação: {self.pontos}", self.fonte, (255, 255, 255), centro=(LARG // 2, 230))
                self.texto("Pressione ENTER para jogar de novo", self.fonte, (255, 255, 255), centro=(LARG // 2, 280))
        pygame.display.flip()

    # ---------------------------------------------------------- loop
    def executar(self):
        while True:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                    pygame.quit()
                    sys.exit()
                if ev.type == pygame.KEYDOWN:
                    enter = ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                    if self.estado == "titulo" and enter:
                        self.novo_jogo()
                    elif self.estado == "gameover" and enter:
                        self.estado = "titulo"
                        self.iniciar_fase()
                    elif self.estado == "vitoria" and self.sub == "fim" and enter:
                        self.novo_jogo()
                    elif self.estado == "jogando" and ev.key in TECLAS_PULO:
                        self.jogador.buffer_pulo = 8
            self.atualizar()
            self.desenhar()
            self.relogio.tick(FPS)


if __name__ == "__main__":
    Jogo().executar()
