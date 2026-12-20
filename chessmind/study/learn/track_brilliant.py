"""Track 5: brilliant moves. Sound sacrifices, each one checked against Stockfish (the review grades them "Brilhante")."""
import chess

from .steps import START, line, lesson, show, try_


def pos(san):
    b = chess.Board()
    for m in san.split():
        b.push_san(m)
    return b.fen()


def gem(step):
    """A try step whose answer earns the brilliant badge."""
    return dict(step, brilliant=True)


LEGALL = "e4 e5 Nf3 d6 Bc4 Bg4 Nc3 g6"
FRIED = "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Nxd5"
OPERA = ("e4 e5 Nf3 d6 d4 Bg4 dxe5 Bxf3 Qxf3 dxe5 Bc4 Nf6 Qb3 Qe7 Nc3 c6 Bg5 b5 Nxb5 cxb5 Bxb5+ Nbd7 "
         "O-O-O Rd8 Rxd7 Rxd7 Rd1 Qe6 Bxd7+ Nxd7")
IMMORTAL = ("e4 e5 f4 exf4 Bc4 Qh4+ Kf1 b5 Bxb5 Nf6 Nf3 Qh6 d3 Nh5 Nh4 Qg5 Nf5 c6 g4 Nf6 Rg1 cxb5 h4 Qg6 h5 Qg5 "
            "Qf3 Ng8 Bxf4 Qf6 Nc3 Bc5 Nd5 Qxb2 Bd6 Bxg1 e5 Qxa1+ Ke2 Na6 Nxg7+ Kd8")

TRACK = {
    "id": "brilhantes",
    "title": "Lances brilhantes",
    "blurb": "O sacrifício que o motor aprova: entregar material para ganhar mais. Aprenda a reconhecer e a achar esses lances.",
    "level": "Intermediário",
    "cover": pos(FRIED),
    "lessons": [
        lesson("brilhante-o-que-e", "O que é um lance brilhante",
               "Dar material de propósito, em uma posição que ainda não estava ganha, e sair melhor.", [
            show("Um lance **brilhante** (!!) tem três ingredientes: você **entrega material** (uma peça ou mais), o lance é "
                 "**o melhor da posição** e você **não estava ganhando por folga** antes dele.\n\n"
                 "Trocar uma peça por um peão e um xeque-mate forçado é brilhante. Capturar uma dama solta não é.",
                 title="Os três ingredientes"),
            line("e4 e5 Nf3 d6 Bc4 Bg4 Nc3 g6 Nxe5 Bxd1 Bxf7+ Ke7 Nd5#",
                 "Este é o **mate de Légal**. Acompanhe e repare no momento em que as brancas entregam a dama.",
                 comments={8: "**Nxe5!!** O cavalo captura um peão e deixa a dama pendurada. Se as pretas aceitarem, perdem em poucos lances.",
                           9: "As pretas pegam a dama. Parece que as brancas só perderam material.",
                           10: "**Bxf7+** xeque. O rei não pode capturar com segurança.",
                           12: "**Nd5#** Xeque-mate com três peças menores. A dama valia menos que o ataque."},
                 title="O mate de Légal"),
            gem(try_("Agora é com você. As pretas acabaram de jogar g6 e o bispo de g4 crava o cavalo de f3 na dama. "
                     "Qual lance aparentemente perde material, mas ganha a partida?",
                     pos(LEGALL), ["f3e5"],
                     ok="Cxe5! Se Bxd1, vem Bxf7+ e Cd5#. As pretas deveriam ter capturado o cavalo e perdido só um peão.",
                     hint="O cavalo de f3 pode capturar um peão central e ainda deixa o bispo de c4 apontado para f7.",
                     title="Ache o sacrifício")),
        ]),
        lesson("brilhante-ataque-ao-rei", "Sacrifício para atacar o rei",
               "A razão mais comum para entregar material: o rei inimigo fica sem defesa.", [
            show("O rei é o alvo. Quando as peças inimigas estão longe dele, uma peça entregue pode abrir colunas, "
                 "diagonais e casas para o seu ataque. Pergunte: **o que eu ganho em dois ou três lances?**",
                 title="Por que sacrificar"),
            show("No ataque do **Fígado Frito**, o cavalo de g5 e o bispo de c4 miram f7, a casa mais fraca das pretas. "
                 "O peão de f7 só é defendido pelo rei.",
                 fen=pos(FRIED), arrows=[("g5", "f7", "gold"), ("c4", "f7", "gold")],
                 title="O alvo é f7"),
            gem(try_("Brancas jogam. Há um sacrifício de cavalo que arranca o rei do roque.",
                     pos(FRIED), ["g5f7"],
                     ok="Cxf7! O rei captura o cavalo, e Bxd5 recupera o material com o rei exposto no centro.",
                     hint="O peão de f7 só tem o rei como defensor. O que acontece se o cavalo o capturar?",
                     title="Sacrifício no peão de f7")),
            gem(try_("Outro sacrifício de dama! As brancas têm as torres na coluna d e o rei das pretas está preso. "
                     "Qual é o lance?", pos(OPERA), ["b3b8"],
                     ok="Db8+! As pretas precisam capturar com o cavalo, e Td8# é xeque-mate. É a Partida da Ópera, de 1858.",
                     hint="A dama vai para a última fileira com xeque. Quem pode capturá-la?",
                     title="A Partida da Ópera")),
        ]),
        lesson("brilhante-como-achar", "Como procurar lances brilhantes",
               "Um método simples para não passar reto por um sacrifício.", [
            show("Brilhantes não aparecem por inspiração. Aparecem para quem **olha os lances forçados primeiro**. "
                 "Antes de cada lance importante, faça a lista:\n\n"
                 "**1.** Que xeques eu tenho?\n\n**2.** Que capturas eu tenho?\n\n**3.** Que ameaças (mate, ganho de peça) eu posso criar?",
                 title="Xeques, capturas, ameaças"),
            show("Depois olhe os lances que **entregam algo**. Para cada um, calcule até o fim da linha forçada: "
                 "ou você recupera o material, ou dá mate, ou o adversário fica sem boas respostas. "
                 "Se não conseguir ver o fim, não jogue.\n\n"
                 "No treino, o motor é o juiz: ative **Avaliar meus lances** em Praticar e veja se o seu sacrifício vira um !!.",
                 title="Calcule até o fim"),
            gem(try_("Aplique o método. O rei branco está seguro e a dama preta está longe. Que xeque com a dama "
                     "abre o caminho para o mate?", pos(IMMORTAL), ["f3f6"],
                     ok="Df6+! Se Cxf6, Be7# é mate com as peças menores. É o final da Partida Imortal (Anderssen x Kieseritzky, 1851).",
                     hint="Comece pelos xeques. A dama pode ir para uma casa que as pretas só capturam com o cavalo.",
                     title="Final da Partida Imortal")),
        ]),
    ],
}
