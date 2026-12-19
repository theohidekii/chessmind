"""Track 1: first steps. The board, the pieces, the rules."""
from .steps import LONE, START, explore, lesson, line, show, try_

AFTER_E4 = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1"

TRACK = {
    "id": "primeiros",
    "title": "Primeiros passos",
    "blurb": "O tabuleiro, como cada peça anda e as regras que todo jogador precisa saber.",
    "level": "Iniciante",
    "cover": "8/8/8/8/8/8/PPPPPPPP/RNBQKBNR w - - 0 1",
    "lessons": [
        lesson("tabuleiro", "O tabuleiro e as coordenadas",
               "Como achar qualquer casa e por que as brancas ficam embaixo.", [
            show("O tabuleiro tem 64 casas: 8 colunas, de **a** até **h**, e 8 fileiras, de **1** até **8**. "
                 "As peças brancas começam embaixo, nas fileiras 1 e 2. As pretas começam em cima, nas fileiras 7 e 8.",
                 fen=START, title="64 casas"),
            show("Cada casa tem um endereço formado pela coluna e pela fileira: **e4** é a casa na coluna e, fileira 4. "
                 "Os endereços aparecem nas bordas do tabuleiro.",
                 fen=START, marks={"e4": "hint", "d5": "hint"}, title="O endereço de cada casa"),
            show("Truque para montar o tabuleiro certo: a casa do canto inferior direito (**h1**) é sempre clara. "
                 "E a dama fica na casa da sua própria cor: a dama branca em d1 (clara), a preta em d8 (escura).",
                 fen=START, marks={"h1": "hint", "d1": "hint", "d8": "hint"}, title="Como montar"),
            try_("Mova o peão da casa **e2** para a casa **e4**. Clique no peão e depois na casa de destino (ou arraste).",
                 START, ["e2e4"], ok="Esse é o lance de abertura mais jogado da história.",
                 hint="O peão de e2 anda duas casas na primeira vez que se move.", title="Seu primeiro lance"),
            try_("Agora é a vez das pretas. Mova o peão de **e7** para **e5**.", AFTER_E4, ["e7e5"],
                 ok="Pronto: vocês dois ocuparam o centro. É assim que muitas partidas começam.",
                 hint="O peão preto também pode andar duas casas.", title="A resposta"),
        ]),
        lesson("peao", "O peão",
               "A peça mais numerosa: anda para a frente, mas captura na diagonal.", [
            explore("O peão anda **para a frente**, uma casa por vez. Só no primeiro lance dele pode andar uma ou duas casas. "
                    "Clique no peão para ver para onde ele vai.", "7k/8/8/8/8/8/4P3/K7 w - - 0 1"),
            show("O peão **captura na diagonal**, uma casa à frente. É a única peça que captura de um jeito diferente do que anda.",
                 fen="7k/8/8/3p4/4P3/8/8/K7 w - - 0 1", arrows=[("e4", "d5", "gold")], title="A captura"),
            try_("Capture o peão preto com o seu peão.", "7k/8/8/3p4/4P3/8/8/K7 w - - 0 1", ["e4d5"],
                 ok="Isso. Note que o peão agora está em d5: na coluna do peão capturado.",
                 hint="Capture na diagonal: de e4 para d5."),
            explore("Peões frente a frente se bloqueiam: nenhum dos dois consegue andar. Experimente clicar no peão branco.",
                    "7k/8/8/4p3/4P3/8/8/K7 w - - 0 1"),
            show("Duas coisas que o peão **nunca** faz: voltar e capturar de frente. E quando chega à última fileira, "
                 "ele se transforma em outra peça (veja a aula de regras especiais).", fen=START),
        ]),
        lesson("torre", "A torre",
               "Anda em linha reta, quantas casas quiser, mas não pula peças.", [
            explore("A **torre** anda em linha reta: para a frente, para trás e para os lados, quantas casas quiser, "
                    "até encontrar outra peça. Ela não pula por cima de nada.", "7k/8/8/8/3R4/8/8/K7 w - - 0 1"),
            try_("Capture o peão preto com a torre.", "7k/8/8/8/3R2p1/8/8/K7 w - - 0 1", ["d4g4"],
                 ok="A torre vale 5 pontos e fica muito forte em colunas e fileiras abertas.",
                 hint="O peão está na mesma fileira da torre."),
        ]),
        lesson("bispo", "O bispo",
               "Anda nas diagonais e passa a vida inteira numa só cor de casa.", [
            explore("O **bispo** anda nas diagonais, quantas casas quiser. Ele nunca muda de cor: "
                    "o bispo que começa numa casa clara só pisa em casas claras.", "8/7k/8/8/3B4/8/8/K7 w - - 0 1"),
            try_("Capture a torre preta com o bispo.", "8/r6k/8/8/3B4/8/8/1K6 w - - 0 1", ["d4a7"],
                 ok="Cada jogador tem dois bispos, um de cada cor. Juntos, eles cobrem o tabuleiro todo.",
                 hint="A torre está na mesma diagonal que o bispo."),
        ]),
        lesson("dama", "A dama",
               "A peça mais forte: junta os movimentos da torre e do bispo.", [
            explore("A **dama** anda como uma torre e como um bispo ao mesmo tempo: em linha reta e nas diagonais. "
                    "Vale 9 pontos, mas justamente por isso não convém arriscá-la cedo.", "8/7k/8/8/3Q4/8/8/K7 w - - 0 1"),
            try_("Capture o bispo preto com a dama.", "8/7k/1b6/8/3Q4/8/8/K7 w - - 0 1", ["d4b6"],
                 ok="Bem jogado. Uma regra de bolso: a dama sai para lutar quando já há outras peças em campo.",
                 hint="O bispo está na diagonal da dama."),
        ]),
        lesson("rei", "O rei",
               "Anda uma casa para qualquer lado, mas nunca para uma casa atacada.", [
            explore("O **rei** anda uma casa em qualquer direção. É a peça mais importante: se ele for capturado, a partida acaba. "
                    "Por isso ele nunca pode ir para uma casa que esteja sendo atacada.", "7k/8/8/8/3K4/8/8/8 w - - 0 1"),
            try_("A torre preta ataca o seu rei: isso é um **xeque**. Tire o rei do ataque.",
                 "7k/8/8/8/3K4/8/8/3r4 w - - 0 1", ["d4c3", "d4c4", "d4c5", "d4e3", "d4e4", "d4e5"],
                 ok="Isso. Sair da linha de ataque é uma das três formas de escapar de um xeque.",
                 hint="A torre controla toda a coluna d. Saia dela.",
                 wrong="Esse lance continua na coluna d, que a torre ataca. Mova o rei para fora dela."),
        ]),
        lesson("cavalo", "O cavalo",
               "Anda em L e é a única peça que pula por cima das outras.", [
            explore("O **cavalo** anda em **L**: duas casas em linha reta e uma para o lado. "
                    "É a única peça que pula por cima de outras, por isso é ótimo em posições cheias.",
                    "7k/8/8/8/3N4/8/8/K7 w - - 0 1"),
            try_("Desenvolva o cavalo do rei: mova o cavalo de **g1** para **f3**.", START, ["g1f3"],
                 ok="Cavalo em f3: controla o centro e prepara o roque. Um dos melhores primeiros lances.",
                 hint="Duas casas para a frente e uma para o lado: g1 → f3."),
        ]),
        lesson("xeque-mate", "Xeque e xeque-mate",
               "Como o jogo acaba: atacar o rei sem que ele consiga escapar.", [
            show("Quando um rei está sendo atacado, isso é **xeque**. Quem está em xeque é obrigado a sair dele, de uma destas formas: "
                 "**mover o rei**, **bloquear** o ataque com outra peça ou **capturar** a peça que ataca.",
                 fen="4k3/8/8/8/8/8/8/4RK2 b - - 0 1", arrows=[("e1", "e8", "red")], title="Xeque"),
            try_("Você joga com as pretas e está em xeque. Escape movendo o rei.",
                 "4k3/8/8/8/8/8/8/4RK2 b - - 0 1", ["e8d8", "e8f8", "e8d7", "e8f7"],
                 ok="Isso. Fora da coluna e, o rei está a salvo.", hint="Qualquer casa fora da coluna e serve."),
            show("Se o rei está em xeque e **não há nenhuma defesa**, é **xeque-mate** e a partida termina. "
                 "Quem dá o mate vence.", fen="6k1/5ppp/8/8/8/8/8/R3K3 w - - 0 1", title="Xeque-mate"),
            try_("Dê **xeque-mate** em um lance. O rei preto está preso atrás dos próprios peões.",
                 "6k1/5ppp/8/8/8/8/8/R3K3 w - - 0 1", ["a1a8"], ok="Mate! A torre ataca o rei e os peões dele tapam as saídas. "
                 "Esse é o famoso mate do corredor.", hint="Leve a torre para a fileira 8."),
            try_("Mais um: as pretas acabaram de jogar o pior lance possível. Dê o mate com a dama.",
                 "rnbqkbnr/pppp1ppp/8/4p3/6P1/5P2/PPPPP2P/RNBQKBNR b KQkq g3 0 2".replace(" b ", " b ", 1),
                 ["d8h4"], ok="É o mate mais rápido do xadrez, em dois lances: o mate do louco.",
                 hint="A dama preta vai de d8 até h4, pela diagonal.", flip=True, title="O mate mais rápido"),
        ]),
        lesson("regras-especiais", "Roque, en passant e promoção",
               "Os três lances especiais que costumam confundir iniciantes.", [
            show("O **roque** move o rei duas casas em direção a uma torre, e a torre pula para o outro lado do rei. "
                 "É o único lance em que duas peças se movem. Só vale se: o rei e essa torre nunca mexeram, "
                 "não há peças entre eles, o rei não está em xeque e não passa por casa atacada.",
                 fen="r3k2r/pppppppp/8/8/8/8/PPPPPPPP/R3K2R w KQkq - 0 1", arrows=[("e1", "g1", "gold"), ("h1", "f1", "blue")],
                 title="Roque"),
            try_("Faça o **roque pequeno** (para o lado do rei): mova o rei duas casas, de e1 para g1.",
                 "r3k2r/pppppppp/8/8/8/8/PPPPPPPP/R3K2R w KQkq - 0 1", ["e1g1"],
                 ok="O rei foi para um canto protegido e a torre entrou em jogo. É por isso que se rocou cedo.",
                 hint="Clique no rei e leve-o duas casas para a direita."),
            show("O **en passant** (\"de passagem\") acontece quando um peão avança duas casas e para ao lado de um peão inimigo. "
                 "No lance seguinte, e só nele, o inimigo pode capturá-lo como se tivesse andado uma casa.",
                 fen="rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 3", arrows=[("e5", "d6", "gold")],
                 title="En passant"),
            try_("As pretas acabaram de jogar d7-d5. Capture esse peão **en passant**.",
                 "rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 3", ["e5d6"],
                 ok="Note: o seu peão foi para d6, a casa por onde o peão preto passou, e o peão de d5 saiu do tabuleiro.",
                 hint="Capture como se o peão preto tivesse andado só uma casa: e5 para d6."),
            show("A **promoção** acontece quando um peão chega à última fileira: ele vira **dama, torre, bispo ou cavalo**, "
                 "à sua escolha. Quase sempre se escolhe a dama.", fen="8/P6k/8/8/8/8/8/K7 w - - 0 1",
                 arrows=[("a7", "a8", "gold")], title="Promoção"),
            try_("Promova o peão: leve-o até a8 e escolha a **dama**.", "8/P6k/8/8/8/8/8/K7 w - - 0 1", ["a7a8q"],
                 ok="Agora você tem duas damas... quer dizer, uma dama onde antes havia um peão.",
                 hint="Mova o peão para a8 e escolha a dama na janelinha."),
        ]),
        lesson("empate", "Afogamento e outros empates",
               "Nem toda partida termina com vencedor, e há um erro clássico que transforma vitória em empate.", [
            show("Há **afogamento** quando o jogador da vez não está em xeque, mas também não tem nenhum lance legal. "
                 "A partida termina **empatada**, mesmo que um lado tenha muito mais material.",
                 fen="7k/5K2/6Q1/8/8/8/8/8 b - - 0 1", arrows=[("g6", "g8", "red"), ("g6", "h7", "red")],
                 title="Afogamento"),
            try_("As brancas têm a dama a mais. Dê **xeque-mate**, mas cuidado: um dos lances parece bom e é afogamento!",
                 "7k/5K2/8/8/8/8/8/6Q1 w - - 0 1", ["g1g7", "g1h2", "g1g8"],
                 ok="Mate! Antes de cada lance, pergunte-se: o rei adversário ainda tem para onde ir?",
                 hint="Procure um lance que dê xeque.",
                 wrong_by={"g1g6": "Afogamento! O rei preto não tem lances e não está em xeque: empate.",
                           "g1f1": "Esse lance deixa o rei preto fugir. Procure o mate."}, title="Mate ou afogamento?"),
            show("Outros jeitos de empatar: **repetição** (a mesma posição três vezes), **regra dos 50 lances** (50 lances sem captura nem movimento de peão), "
                 "**material insuficiente** (por exemplo, rei contra rei, ou rei e bispo contra rei) e **acordo** entre os jogadores.",
                 fen="8/8/4k3/8/8/4K3/8/8 w - - 0 1", title="Mais empates"),
        ]),
        lesson("valor-pecas", "O valor das peças",
               "Uma tabela simples que ajuda a decidir se uma troca vale a pena.", [
            show("Para comparar trocas, damos pontos às peças: **peão 1**, **cavalo 3**, **bispo 3**, **torre 5**, **dama 9**. "
                 "O rei não tem valor: ele é inestimável.", fen=START, title="A tabela"),
            show("Trocar peças de mesmo valor é neutro. Ganhar uma peça de valor maior por uma menor é vantagem: "
                 "uma torre por um cavalo, por exemplo, rende +2. Uma ideia útil: dois bispos, ou bispo e cavalo, juntos valem mais que uma torre e um peão.",
                 fen="r1bqk2r/ppp2ppp/2n2n2/3pp3/1b2P3/2NP1N2/PPP2PPP/R1BQKB1R w KQkq - 0 6", title="Na prática"),
            try_("O cavalo branco pode capturar a dama preta. Faça isso: 9 pontos por nada!",
                 "7k/8/3q4/8/4N3/8/PPP5/K7 w - - 0 1", ["e4d6"], ok="Uma dama inteira de graça. É para isso que serve olhar as peças soltas.",
                 hint="O cavalo anda em L: e4 → d6."),
        ]),
        lesson("notacao", "Como ler a notação",
               "O código que livros, sites e este app usam para registrar lances.", [
            show("Cada lance é escrito com a **letra da peça** e a **casa de destino**. "
                 "Padrão internacional: **K** rei, **Q** dama, **R** torre, **B** bispo, **N** cavalo (Knight). "
                 "Os peões não têm letra: **e4** é um peão indo para e4. "
                 "Em português antigo é comum ver R (rei), D (dama), T (torre), B (bispo) e C (cavalo); este app usa o padrão internacional.",
                 fen=START, title="Peça e casa"),
            line("e4 e5 Nf3 Nc6 Bb5 a6 Bxc6 dxc6 O-O", "Veja alguns lances escritos: o número vem antes do lance das brancas.",
                 comments={0: "**e4**: peão vai para e4.", 2: "**Nf3**: cavalo vai para f3.",
                           4: "**Bb5**: bispo vai para b5.", 6: "**Bxc6**: o bispo captura (**x**) a peça que estava em c6.",
                           7: "**dxc6**: o peão da coluna d captura em c6.", 8: "**O-O**: roque pequeno. O roque grande é **O-O-O**."},
                 title="Lendo uma partida"),
            show("Símbolos extras: **+** é xeque, **#** é xeque-mate, **=Q** é promoção a dama (como em **e8=Q**), "
                 "**!** é um lance bom e **?** é um erro.", fen=START, title="Símbolos"),
            try_("Jogue **Nf3**: o cavalo vai para f3.", START, ["g1f3"], ok="É assim que se lê: letra da peça mais a casa para onde ela vai.",
                 hint="N é o cavalo. Ele vai para f3."),
        ]),
    ],
}
