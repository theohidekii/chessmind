"""Track 2: strategy basics. Opening principles come first because they pay off immediately."""
from .steps import lesson, line, show, try_

TRACK = {
    "id": "estrategia",
    "title": "Estratégia",
    "blurb": "Como pensar quando não há tática à vista: princípios de abertura, estrutura de peões e planos.",
    "level": "Intermediário",
    "cover": "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4",
    "lessons": [
        lesson("principios", "Princípios de abertura",
               "Cinco ideias que funcionam em qualquer abertura.", [
            show("**1. Controle o centro** com peões (e4, d4) e peças. Quem domina o centro tem mais espaço para as peças.",
                 fen="rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2", marks={"e4": "hint", "e5": "hint", "d4": "hint", "d5": "hint"},
                 title="Controle o centro"),
            show("**2. Desenvolva as peças**: cavalos e bispos primeiro, em direção ao centro. Cada lance deve trazer uma peça nova ao jogo.",
                 fen="r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4", title="Desenvolva"),
            show("**3. Role cedo** para proteger o rei e conectar as torres. **4. Não mova a mesma peça duas vezes** sem motivo. "
                 "**5. Não saia com a dama cedo**: ela vira alvo e perde tempo.",
                 fen="r1bq1rk1/pppp1ppp/2n2n2/2b1p3/2B1P3/2NP1N2/PPP2PPP/R1BQ1RK1 w - - 0 6", title="Role, e deixe a dama para depois"),
            try_("Aplique os princípios: desenvolva o cavalo do rei, que também ataca o centro.",
                 "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2", ["g1f3"], ok="Nf3: ataca e5 e prepara o roque.",
                 hint="Mova o cavalo de g1.", title="Seu lance"),
        ]),
        lesson("estrutura", "Estrutura de peões",
               "Os peões não voltam: por isso definem o caráter da posição.", [
            show("**Peão isolado**: não tem peões amigos nas colunas vizinhas. É difícil de defender e fica fraco, mas as peças ao redor ficam ativas.",
                 fen="4k3/pp3ppp/8/3p4/8/8/PP3PPP/4K3 w - - 0 1", marks={"d5": "bad"}, title="Isolado"),
            show("**Peões dobrados**: dois peões na mesma coluna. Perdem mobilidade e protegem menos casas.",
                 fen="4k3/p4ppp/8/8/8/2P5/PP1P1PPP/4K3 w - - 0 1", marks={"c3": "bad", "c2": "bad"}, title="Dobrados"),
            show("**Peão passado**: nenhum peão inimigo pode bloqueá-lo nem capturá-lo no caminho até a promoção. É uma vantagem enorme no final. "
                 "*Um peão passado deve ser empurrado.*", fen="4k3/pp3ppp/8/8/3P4/8/P4PPP/4K3 w - - 0 1", marks={"d4": "good"},
                 title="Passado"),
        ]),
        lesson("colunas", "Colunas abertas e a torre",
               "As torres precisam de colunas sem peões para fazer diferença.", [
            show("Uma **coluna aberta** não tem peões. As torres ali ganham muito poder. Uma coluna **semi aberta** só tem peões do adversário.",
                 fen="4k3/pp2pppp/8/8/8/8/PP2PPPP/R3K2R w - - 0 1", marks={"d1": "hint"}, title="Coluna aberta"),
            try_("Leve a torre à coluna aberta.", "4k3/pp2pppp/8/8/8/8/PP2PPPP/R3K2R w - - 0 1", ["a1d1"],
                 ok="A torre na coluna d pressiona toda a posição. Depois ela pode invadir a sétima fileira.", hint="A coluna d não tem peões.",
                 wrong="Esse lance não ocupa a coluna aberta. Procure a coluna d."),
        ]),
        lesson("pensar", "Como pensar durante a partida",
               "Um roteiro de quatro perguntas, antes de cada lance.", [
            show("**1. O que o adversário ameaça?** Olhe a última jogada: ela cria um ataque, uma cravada ou uma peça solta?", fen="r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 3 3",
                 title="Pergunta 1"),
            show("**2. Eu tenho algum xeque, captura ou ameaça?** Calcule primeiro os lances forçados.", fen="rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2",
                 title="Pergunta 2"),
            show("**3. Qual a minha peça pior colocada?** Melhore-a. **4. O lance deixa algo sem defesa?** Faça um *blunder check*: toda peça movida ou atacada.",
                 fen="r1bq1rk1/pppp1ppp/2n2n2/2b1p3/2B1P3/2NP1N2/PPP2PPP/R1BQ1RK1 w - - 0 6", title="Perguntas 3 e 4"),
            try_("As brancas ameaçam o mate em f7. Responda com o lance que defende.",
                 "r1bqkbnr/pppp1ppp/2n5/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 3 3", ["g7g6", "d8e7", "d8f6", "g8h6"],
                 ok="Sempre comece pela ameaça do adversário. g6 também expulsa a dama.",
                 hint="O mate é Qxf7. Defenda f7 ou ataque a dama.", wrong="Esse lance não impede Qxf7#. Tente de novo.",
                 title="Aplicando o roteiro"),
        ]),
    ],
}
