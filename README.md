# mascote-navbar

Mascotes em pixel art que ficam em cima da barra de tarefas do Windows e abrem o Claude. Quem vem primeiro são a Mila e a Leia, uma labrador champanhe e uma beagle tricolor.

![Os nove mascotes em ação](imagens/mascotes.gif)

## Os mascotes

| Mascote | Quem é | O que faz de especial |
|---|---|---|
| Mila e Leia | As duas cachorrinhas | Passeiam juntas, brincam e correm atrás da bolinha |
| Capivara | Uma capivara sossegada | Come capim, toma banho de tina quentinha, se sacode e recebe a visita de um passarinho |
| Onça | Uma onça-pintada de olhos verdes | Espreguiça, persegue o próprio rabo, dá o bote numa borboleta e boceja mostrando as presas |
| Carcará | Um carcará de topete | Anda de passo alto, ajeita as penas, joga a cabeça para trás e canta, voa um pouquinho e cisca até achar uma minhoca |
| Jabuticaba | Um gato preto de coleira lilás com pingente de lua | Segue o cursor com os olhos, lambe a pata, derruba um copinho e brinca com um novelo |
| Crimpinho | Um conector RJ45 com cabo de mola | Acena, pula, se encaixa na tomada de rede, faz malabarismo com pacotes e dá dicas de rede |
| Clickzinho | Um mouse retrô de fio, apaixonado pelo cursor | Desliza, acena, dá cliques, gira a rodinha, corre atrás de uma setinha que o leva embora, arrasta uma pastinha e reage ao seu cursor |
| Cafezinho | Uma xícara com pires | Balança, transborda e cora, ganha biscoito, vai esvaziando e é enchida pelo bule |
| Servidorzinho | Um servidor de bolso | Pisca os LEDs, esquenta e liga o ventilador, reinicia com barra de progresso e ganha cafuné |

![Os nove mascotes lado a lado](imagens/mascotes.png)

A Mila e a Leia, que deram origem ao projeto:

![As duas deitadas, brincando e passeando](imagens/cachorrinhas.png)

## Como trocar

![O menu do botão direito e as listas de mascotes, tamanhos e fantasias](imagens/menus.png)

Para trocar, clique com o botão direito e escolha **Mascote**: abre uma lista com os nove, e um clique já troca. A escolha fica em `mascote.txt`, na mesma pasta do programa, e vale na próxima vez que ele abrir. Sem o arquivo, voltam a Mila e a Leia.

Em **Fantasia** também abre uma lista, com "automática", as 11 fantasias e "nenhuma". As listas ficam abertas para você experimentar; "Voltar" ou `Esc` retorna ao menu.

Em **Tamanho** dá para deixar o mascote pequeno, médio (o padrão) ou grande. Só o desenho muda: menus, balões e letras ficam iguais. A escolha também fica em `mascote.txt`.

## Dicas do Crimpinho

Quando o Crimpinho é o mascote, ele solta uma dica curta de rede num balãozinho: a primeira depois de uns 10 minutos e, no máximo, uma por hora. O balão some em 12 segundos ou com um clique e não tira o foco do que você está digitando. Não aparece de madrugada, com o mascote dormindo, com o menu aberto ou com um programa em tela cheia. "Brincar agora" às vezes também mostra uma. Para desligar, desmarque **Dar dicas** no menu.

## Clickzinho e o seu cursor

![As reações do Clickzinho ao cursor](imagens/clickzinho.png)

O Clickzinho é apaixonado pelo cursor do computador. Ele só olha a posição do ponteiro: não move o seu cursor nem captura cliques fora da janela dele.

- Parado, acompanha o cursor com os olhos e se vira para o lado dele.
- Com o cursor por perto, se anima, cora e acena. Em cima, faz olhos de coração e solta coraçõezinhos.
- Vai e volta por cima dele (carinho) e ele treme de alegria. Se você chegar muito rápido, leva um susto.
- Quando o cursor vai embora, dá tchau. Se demora longe, ele chama ou se declara, com no mínimo 5 minutos entre uma vez e outra.
- Dormindo, solta só um coração quando o cursor passa. Para acordar, é preciso clicar.

As falas usam o mesmo balãozinho das dicas: somem em uns 4 segundos ou com um clique, não tiram o foco e não aparecem com o menu aberto ou com um programa em tela cheia. Para ficar só com as reações, desmarque **Falar com o cursor** no menu.

## O que eles fazem

- Descansam, passeiam, brincam e tiram cochilos curtos, cada um do seu jeito.
- Das 00h às 8h só dormem. Um clique acorda, e eles voltam a dormir depois de 3 minutos.
- Também dormem quando o PC fica 10 minutos sem uso, e acordam quando você volta.
- **Clique esquerdo:** pergunta onde abrir o Claude (App, Navegador ou Terminal).
- Ficam só em cima da bandeja, da setinha até o relógio.
- **Arrastar:** muda o mascote de lugar dentro dessa área.
- **Clique direito:** ficar no lugar, brincar agora, escolher a fantasia, o mascote e o tamanho, ligar ou desligar as dicas (Crimpinho) e as falas (Clickzinho), iniciar com o Windows ou sair.
- Usam uma fantasia nas datas comemorativas.
- Somem quando há um programa em tela cheia.

## Fantasias

![Os mascotes com cada uma das fantasias](imagens/fantasias.png)

Todos os mascotes se vestem 1 dia antes e ficam assim até o fim da data.

| Data | Fantasia aparece |
|---|---|
| Ano Novo | 30/12 a 01/01 |
| Carnaval | de sexta à Quarta-feira de Cinzas |
| Páscoa | de quinta ao domingo de Páscoa |
| Dia das Mães | sábado e domingo (segundo domingo de maio) |
| Dia dos Namorados | 11 e 12/06 |
| São João | 22 a 24/06 |
| Dia dos Pais | sábado e domingo (segundo domingo de agosto) |
| Independência | 06 e 07/09 |
| Dia das Crianças | 11 e 12/10 |
| Halloween | 30 e 31/10 |
| Natal | 23 a 25/12 |

As datas móveis são calculadas para qualquer ano.

## Requisitos

- Windows 10 ou 11
- Python 3.10 ou mais novo, do [python.org](https://www.python.org/downloads/windows/). Não precisa de `pip install`.
- App do Claude, para a opção App
- Claude Code, para a opção Terminal

## Como usar

Baixe o `mascote_claude.pyw`, guarde em uma pasta fixa e dê dois cliques nele.

Se o Claude Code estiver no WSL, troque `TERMINAL = "windows"` por `TERMINAL = "wsl"` no início do arquivo.

**Nomes (opcional):** ao passar o mouse, os outros mascotes mostram o próprio nome. Para as cachorrinhas, crie um `nomes.txt` na mesma pasta, com o nome da labrador na primeira linha e o da beagle na segunda. O git ignora esse arquivo.

## Privacidade

O programa só abre outros programas. Para saber se o PC está parado, consulta no Windows há quanto tempo não há uso do mouse e do teclado, sem ler o que é digitado. Para os olhos da Jabuticaba e as reações do Clickzinho, lê a posição do cursor na tela, usa só naquele momento e não grava nada sobre ela. As dicas vêm de uma lista dentro do próprio programa. Não lê o login do Claude, não faz pedidos à internet por conta própria e só grava no registro do Windows (`HKCU\...\Run`) se você marcar "Iniciar com o Windows".

Projeto pessoal, sem vínculo com a Anthropic.
