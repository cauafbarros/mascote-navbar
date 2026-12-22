# mascote-navbar

Duas cachorrinhas em pixel art, uma labrador champanhe e uma beagle tricolor, que ficam em cima da barra de tarefas do Windows e abrem o Claude.

![As duas deitadas, brincando e passeando](imagens/cachorrinhas.png)

## O que elas fazem

- Descansam juntas, passeiam, brincam, correm atrás da bolinha e dormem depois de 3 minutos sem interação.
- **Clique esquerdo:** pergunta onde abrir o Claude (App, Navegador ou Terminal).
- Ficam só em cima da bandeja, da setinha até o relógio.
- **Arrastar:** muda as duas de lugar dentro dessa área.
- **Clique direito:** ficar paradas, brincar agora, iniciar com o Windows ou sair.
- Somem quando há um programa em tela cheia.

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

O programa só abre outros programas. Não lê o login do Claude, não faz pedidos à internet por conta própria e só grava no registro do Windows (`HKCU\...\Run`) se você marcar "Iniciar com o Windows".

Projeto pessoal, sem vínculo com a Anthropic.
