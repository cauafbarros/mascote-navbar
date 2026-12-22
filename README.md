# mascote-navbar

Duas cachorrinhas em pixel art, uma labrador champanhe e uma beagle tricolor, que ficam em cima da barra de tarefas do Windows e abrem o Claude.

![As duas deitadas, brincando e passeando](imagens/cachorrinhas.png)

## O que elas fazem

- Descansam juntas, passeiam, brincam, correm atrás da bolinha e tiram cochilos curtos.
- Das 00h às 8h só dormem. Um clique acorda, e elas voltam a dormir depois de 3 minutos.
- Também dormem quando o PC fica 10 minutos sem uso, e acordam quando você volta.
- **Clique esquerdo:** pergunta onde abrir o Claude (App, Navegador ou Terminal).
- Ficam só em cima da bandeja, da setinha até o relógio.
- **Arrastar:** muda as duas de lugar dentro dessa área.
- **Clique direito:** ficar paradas, brincar agora, provar fantasias, iniciar com o Windows ou sair.
- Usam uma fantasia nas datas comemorativas.
- Somem quando há um programa em tela cheia.

## Fantasias

![As duas com cada uma das fantasias](imagens/fantasias.png)

Elas se vestem 1 dia antes e ficam assim até o fim da data.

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

**Nomes (opcional):** crie um `nomes.txt` na mesma pasta, com o nome da labrador na primeira linha e o da beagle na segunda. Eles aparecem ao passar o mouse. O git ignora esse arquivo.

## Privacidade

O programa só abre outros programas. Para saber se o PC está parado, consulta no Windows há quanto tempo não há uso do mouse e do teclado, sem ler o que é digitado. Não lê o login do Claude, não faz pedidos à internet por conta própria e só grava no registro do Windows (`HKCU\...\Run`) se você marcar "Iniciar com o Windows".

Projeto pessoal, sem vínculo com a Anthropic.
