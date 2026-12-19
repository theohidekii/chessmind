"""Track 3: tactics. Short motifs, each one with positions to solve."""
from .steps import after, explore, lesson, line, show, try_

SUFOCADO = "5r1k/6pp/7N/8/8/1Q6/8/6K1 w - - 0 1"

TRACK = {
    "id": "taticas",
    "title": "Táticas",
    "blurb": "Os golpes que decidem partidas: garfos, cravadas, espetos e xeques-mate clássicos.",
    "level": "Iniciante",
    "cover": "r3k3/8/8/3N4/8/8/PPP5/4K3 w - - 0 1",
    "lessons": [
        lesson("garfo", "Garfo",
               "Uma peça ataca duas ao mesmo tempo. O adversário só consegue salvar uma.", [
            show("No **garfo**, uma peça ataca duas (ou mais) peças inimigas de uma vez. O cavalo é o rei dos garfos porque "
                 "seu ataque em L é difícil de bloquear, mas qualquer peça pode fazer isso.",
                 fen="r3k3/8/8/3N4/8/8/PPP5/4K3 w - - 0 1", arrows=[("d5", "c7", "gold"), ("c7", "e8", "red"), ("c7", "a8", "red")],
                 title="O garfo do cavalo"),
            try_("Encontre o garfo: um lance de cavalo que dá xeque no rei e ataca a torre.",
                 "r3k3/8/8/3N4/8/8/PPP5/4K3 w - - 0 1", ["d5c7"],
                 ok="Nc7+ ataca o rei e a torre. O rei precisa sair e a torre cai.",
                 hint="O cavalo precisa chegar a uma casa que ataque e8 e a8 ao mesmo tempo.", title="Garfo real"),
            try_("Outro garfo: a dama branca pode atacar duas peças soltas ao mesmo tempo. Qual lance?",
                 "4k3/8/8/2b5/8/8/8/Q3K3 w - - 0 1", ["a1e5"],
                 ok="Qe5+ dá xeque no rei e ataca o bispo de c5 (pela fileira 5). O bispo cai.",
                 hint="A dama pode dar xeque e atacar o bispo ao mesmo tempo.", title="A dama também faz garfo"),
        ]),
        lesson("cravada", "Cravada",
               "Uma peça não pode se mover porque deixaria outra, mais valiosa, exposta.", [
            show("Na **cravada**, uma peça fica presa na frente de outra mais valiosa (muitas vezes o rei). "
                 "Se for o rei, a peça cravada simplesmente não pode se mover. Dá para atacar a peça cravada e ganhá-la.",
                 fen="4k3/4n3/8/3P4/8/8/8/4R1K1 w - - 0 1", arrows=[("e1", "e8", "red")], title="A cavalo cravado"),
            try_("O cavalo preto está **cravado**: se sair da coluna e, o rei é atacado. Ataque-o com um peão.",
                 "4k3/4n3/8/3P4/8/8/8/4R1K1 w - - 0 1", ["d5d6"],
                 ok="O cavalo não pode fugir e vai cair. Atacar a peça cravada com uma peça de menor valor é a melhor forma de explorá-la.",
                 hint="Um peão ataca na diagonal: qual lance ataca e7?", title="Explore a cravada"),
        ]),
        lesson("espeto", "Espeto",
               "Como a cravada, mas ao contrário: a peça valiosa está na frente e precisa sair.", [
            show("No **espeto**, uma peça valiosa é atacada e, ao sair do caminho, revela uma peça de menor valor que fica atrás. "
                 "Costuma terminar com a captura da peça de trás.", fen="4k2r/8/8/8/8/8/8/R3K3 w - - 0 1",
                 arrows=[("a1", "a8", "gold")], title="O rei na frente"),
            try_("Dê xeque ao rei e ganhe a torre que está atrás dele.", "4k2r/8/8/8/8/8/8/R3K3 w - - 0 1", ["a1a8"],
                 ok="Ra8+ obriga o rei a sair e a torre de h8 fica indefesa.", hint="Leve a torre para a fileira 8 com xeque."),
        ]),
        lesson("descoberto", "Ataque descoberto",
               "Mover uma peça revela o ataque de outra, e as duas ameaçam ao mesmo tempo.", [
            show("No **ataque descoberto**, ao mover uma peça você abre a linha de ataque de outra. Se a peça que se moveu também ameaça algo, "
                 "o adversário tem de lidar com duas ameaças. O melhor caso é quando o ataque descoberto é um xeque.",
                 fen="4k3/8/3q4/8/4N3/8/8/4R1K1 w - - 0 1", arrows=[("e1", "e8", "gold")], title="A torre se revela"),
            try_("Mova o cavalo de modo que a torre dê xeque e o próprio cavalo capture algo valioso.",
                 "4k3/8/3q4/8/4N3/8/8/4R1K1 w - - 0 1", ["e4d6"],
                 ok="Nxd6+ captura a dama e o xeque da torre impede qualquer defesa. Uma dama por nada.",
                 hint="O cavalo ataca a dama e, ao sair, libera a coluna e."),
        ]),
        lesson("corredor", "Mate do corredor",
               "O rei preso atrás dos próprios peões e uma torre ou dama na última fileira.", [
            show("Quando o rei está no canto atrás de três peões e não abriu nenhuma casa de escape (uma 'janela'), "
                 "uma torre ou dama na última fileira dá **xeque-mate**. Por isso se faz um lance de 'luft' (h3 ou g3) cedo.",
                 fen="3r2k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1", arrows=[("d1", "d8", "gold")], title="Sem janela"),
            try_("As duas torres estão frente a frente. Capture a torre preta com **xeque-mate**.",
                 "3r2k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1", ["d1d8"], ok="Mate do corredor! A torre de d8 não tinha sustentação.",
                 hint="Capture a torre com a sua torre: o rei não tem para onde ir."),
        ]),
        lesson("sufocado", "Mate sufocado",
               "O rei é morto pelos próprios aliados e por um cavalo.", [
            show("No **mate sufocado**, um cavalo dá xeque num rei cujas casas de escape estão todas ocupadas por peças do próprio jogador. "
                 "É comum quando se sacrifica a dama para obrigar uma torre a tapar a saída.",
                 fen=SUFOCADO, arrows=[("b3", "g8", "gold"), ("h6", "f7", "gold")], title="Rei sem saída"),
            try_("Primeiro passo: sacrifique a dama com xeque, para atrair a torre.", SUFOCADO, ["b3g8"],
                 ok="Qg8+! O rei não pode capturar: o cavalo protege a dama. Só a torre pode.",
                 hint="A dama vai à casa g8 com xeque.", reply="f8g8", title="O sacrifício"),
            try_("A torre capturou. Agora o rei está trancado: dê o xeque-mate com o cavalo.", after(SUFOCADO, "b3g8", "f8g8"), ["h6f7"],
                 ok="Nf7#: o rei não tem casas, os próprios peões e a torre o sufocam.",
                 hint="O cavalo vai à casa f7, dando xeque.", title="O mate"),
        ]),
        lesson("peca-solta", "Peças soltas",
               "Antes de qualquer cálculo, procure peças desprotegidas.", [
            show("Uma peça solta (sem defesa) é um convite. A regra mais simples e eficiente de táticas: antes de mover, "
                 "olhe quais peças do adversário não estão defendidas e quais das suas também não estão.",
                 fen="7k/8/3q4/8/4N3/8/PPP5/K7 w - - 0 1", marks={"d6": "hint"}, title="Quem está sem defesa?"),
            try_("A dama preta está solta. Capture-a.", "7k/8/3q4/8/4N3/8/PPP5/K7 w - - 0 1", ["e4d6"],
                 ok="Dama ganha de graça. Olhar o que está solto leva um segundo e vale muito.", hint="O cavalo ataca a dama."),
        ]),
    ],
}
