"""Track 4: endgames, with the first mates to play out against the engine."""
from .steps import explore, lesson, line, play, show, try_

TRACK = {
    "id": "finais",
    "title": "Finais",
    "blurb": "Os mates básicos e as ideias que decidem os finais: oposição, ponte e promoção.",
    "level": "Iniciante",
    "cover": "8/8/8/4k3/8/8/8/KQ6 w - - 0 1",
    "lessons": [
        lesson("mate-dama", "Mate com rei e dama",
               "O primeiro mate que todo jogador precisa dominar.", [
            show("Com **rei e dama contra rei**, o plano é confinar o rei inimigo com a dama a um cavalo de distância, "
                 "trazer o seu rei e dar o mate. O maior risco: **afogamento**. Se o rei adversário não tem lances e não está em xeque, é empate.",
                 fen="8/8/8/4k3/8/8/8/KQ6 w - - 0 1", title="Rei e dama contra rei"),
            play("Dê xeque-mate. Dica: use a dama a um cavalo de distância do rei adversário, aproxime o seu rei e cuidado com o afogamento!",
                 "8/8/8/4k3/8/8/8/KQ6 w - - 0 1", goal="mate", elo=1500,
                 ok="Mate! Com prática, esse final leva menos de dez lances.",
                 fail="A partida terminou sem mate. Tente de novo: mantenha a dama longe do rei e traga o seu rei para ajudar.",
                 title="Hora de jogar"),
        ]),
        lesson("mate-torre", "Mate com rei e torre",
               "Mais lento que o da dama, mas igualmente importante.", [
            show("Com **rei e torre contra rei**, a torre corta o rei adversário em uma linha e o seu rei vai chegando por trás, "
                 "até o rei inimigo ficar na borda. Depois, um lance de espera e o xeque-mate na borda.",
                 fen="8/8/8/4k3/8/8/8/K6R w - - 0 1", title="Rei e torre contra rei"),
            play("Dê xeque-mate. Dica: use a torre para empurrar o rei para a borda, depois leve o seu rei para a oposição.",
                 "8/8/8/4k3/8/8/8/K6R w - - 0 1", goal="mate", elo=1500,
                 ok="Mate! O padrão é sempre o mesmo: cortar, aproximar o rei, oposição e xeque.",
                 fail="A partida terminou sem mate. Tente de novo com calma: cada lance deve manter o rei preso na área.",
                 title="Hora de jogar"),
        ]),
        lesson("oposicao", "Rei e peão: a oposição",
               "O final mais importante do xadrez, e a ideia por trás de quase todos os outros.", [
            show("Quando os dois reis ficam frente a frente com uma casa no meio, **quem tem o lance perde a oposição**: precisa recuar ou ceder o caminho. "
                 "Para ganhar um final de peão, seu rei deve ficar **à frente** do peão e conquistar a oposição.",
                 fen="4k3/8/4K3/4P3/8/8/8/8 b - - 0 1", title="Oposição"),
            try_("Seu rei já está à frente do peão. Avance o rei para uma casa que garanta o avanço do peão.",
                 "4k3/8/4K3/4P3/8/8/8/8 w - - 0 1", ["e6d6", "e6f6"],
                 ok="Kd6 (ou Kf6) abre caminho. O rei vai à frente e o peão promove.", hint="O rei vai para o lado, mantendo-se na frente do peão.",
                 wrong="Nesse caso o rei não sai do caminho. Procure um lance que deixe o peão avançar.",
                 wrong_by={"e6f5": "Esse lance perde o controle da frente do peão, e a partida acaba empatada.",
                           "e6d5": "Esse lance deixa o rei atrás do peão: dá empate. Mantenha o rei à frente."}, title="Conquiste a oposição"),
            play("Agora leve o peão à promoção, com o rei branco à frente dele.", "4k3/8/4K3/4P3/8/8/8/8 w - - 0 1",
                 goal="promote", elo=1800, ok="Promoção! Agora o final de rei e dama contra rei você já sabe.",
                 fail="O peão não chegou à promoção. Repita e mantenha o rei à frente.", title="Hora de jogar"),
            explore("Compare: se o rei branco estiver atrás do peão, o final fica empatado. Experimente jogar com o rei e o peão e perceba que não consegue ganhar.",
                    "8/8/8/4k3/8/4K3/4P3/8 w - - 0 1"),
        ]),
        lesson("lucena", "Posição de Lucena",
               "Como ganhar um final de torre com peão na sétima fileira.", [
            show("A **posição de Lucena** é a mais famosa de finais de torre: o peão está na sétima fileira e o rei está à frente dele, "
                 "mas o rei adversário está cortado. O truque é a **ponte**: a torre vai à quarta fileira para proteger o seu rei dos xeques.",
                 fen="1K1k4/1P6/8/8/8/8/r7/2R5 w - - 0 1", title="Lucena"),
            line("Rd1+ Ke7 Rd4", "Siga os três primeiros lances do plano de vitória.",
                 fen="1K1k4/1P6/8/8/8/8/r7/2R5 w - - 0 1",
                 comments={0: "Primeiro, xeque na torre para empurrar o rei preto para longe da coluna do peão.",
                           1: "O rei preto sai para e7.", 2: "A ponte! A torre na quarta fileira vai proteger o rei dos xeques laterais."},
                 title="O plano"),
        ]),
        lesson("quadrado", "A regra do quadrado",
               "Dá para saber se um rei alcança um peão passado sem calcular lance a lance.", [
            show("Desenhe um quadrado imaginário a partir do peão até a casa de promoção. Se o rei adversário estiver **dentro** desse quadrado quando for a vez dele, "
                 "ele alcança o peão. Se estiver fora, o peão promove.",
                 fen="8/8/8/8/P7/8/8/2K4k w - - 0 1", marks={"a4": "hint", "a8": "hint", "e8": "hint", "e4": "hint"}, title="O quadrado do peão"),
            explore("Experimente avançar o peão com as brancas. O rei preto está fora do quadrado e não alcança a promoção.",
                    "8/8/8/8/P7/8/8/2K4k w - - 0 1"),
        ]),
    ],
}
