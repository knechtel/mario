# Aventura do Pip

Jogo de plataforma 2D feito em Python com [Pygame](https://pyga.me/) (`pygame-ce`).
Ajude o Pip a atravessar a fase, desviar dos inimigos, juntar moedas e chegar até a bandeira!

## Requisitos

- Python 3.10 ou mais recente
- `pygame-ce` (instalado pelo `requirements.txt`)

## Instalação

```bash
cd ~/Documents/code/mario
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

> Se a pasta `.venv` já existir, pule direto para "Como jogar".

## Como jogar

```bash
.venv/bin/python jogo.py
```

Ou, com o ambiente virtual ativado:

```bash
source .venv/bin/activate
python jogo.py
```

## Controles

| Tecla                        | Ação                                    |
|------------------------------|-----------------------------------------|
| ← → ou A / D                 | Andar                                   |
| Shift ou X                   | Correr                                  |
| Espaço, ↑, W ou Z            | Pular (segure para pular mais alto)     |
| Enter                        | Começar / jogar de novo                 |
| Esc                          | Sair                                    |

## Regras

- **Bolotas** (marrons): pule em cima delas para derrotá-las. Pular em várias seguidas sem tocar o chão dá mais pontos.
- **Espinhos** (roxos): não podem ser pisados. Desvie deles!
- **Caixas de cristal** (azuis): bata nelas por baixo para ganhar moedas ou a **fruta estelar**.
- **Fruta estelar**: faz o Pip crescer. Grande, ele aguenta um golpe a mais e quebra tijolos com a cabeça.
- Bater num bloco derruba o inimigo que estiver em cima dele.
- Cair num buraco ou deixar o tempo acabar custa uma vida.
- 100 moedas valem uma vida extra.
- Pegue a bandeira o mais alto possível para ganhar mais pontos; o tempo que sobrar vira bônus no final.

## Pontuação

| Ação                    | Pontos            |
|-------------------------|-------------------|
| Moeda                   | 200               |
| Derrotar inimigo        | 100 (×combo)      |
| Quebrar tijolo          | 50                |
| Fruta estelar           | 1000              |
| Bandeira                | 400 a 5000        |
| Tempo restante          | 50 por unidade    |

## Editando a fase

A fase é montada na função `construir_fase()` em `jogo.py`. Lá dá para mudar a posição de
blocos, buracos, pilares, escadas, inimigos e moedas. Os blocos usam estes caracteres:

| Caractere | Bloco                          |
|-----------|--------------------------------|
| `X`       | Chão                           |
| `B`       | Tijolo                         |
| `?`       | Caixa de cristal com moeda     |
| `P`       | Caixa de cristal com fruta     |
| `U`       | Caixa já usada                 |
| `H`       | Bloco de pedra                 |
| `S`       | Tronco (pilar)                 |
