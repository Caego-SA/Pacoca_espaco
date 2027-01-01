# Paçoca no Espaço

Jogo de aventura 3D para computador. A Paçoca, uma bulldog francês de pelagem fulva e patrulheira espacial, atravessa quatro planetas para resgatar os amigos Florzinha, Stark, Dino e Vandinha.

**Situação:** em planejamento. O roteiro e a estrutura estão aprovados, e ainda não existe versão jogável.

| Documento | O que responde |
|---|---|
| [Desenho do jogo](docs/desenho-do-jogo.md) | Como se joga: habilidades, amigos, fases, chefes, Feira do Osso e dificuldade |
| [Estrutura técnica](docs/estrutura-tecnica.md) | Como o projeto é montado no Godot: pastas, sistemas e regras de organização |
| [Etapas](docs/etapas.md) | Em que ordem construir, e o que precisa estar pronto em cada etapa |

O roteiro completo fica fora deste repositório, porque o repositório é público e o roteiro conta o final.

## Abrir o projeto

1. Baixe o [Godot 4.8](https://godotengine.org/download), versão padrão (sem .NET).
2. No Godot, escolha **Importar** e selecione o arquivo `project.godot` desta pasta.

O projeto abre vazio: por enquanto há só as pastas, os controles e as configurações.

## Trabalhar com o Claude Code no computador

O projeto já traz automações em `.claude/`. Para funcionarem no Windows, instale:

1. [Git para Windows](https://git-scm.com/downloads/win), que executa os scripts.
2. [Python](https://www.python.org/downloads/) 3.11 ou mais novo e, no terminal, `pip install "gdtoolkit==4.8.0"`, que formata o código.
3. A variável de ambiente `GODOT`, com o caminho do executável do Godot 4.8.

Ao abrir esta pasta no Claude Code e confiar nela, aceite a instalação do plugin GodotPrompter.

| Automação | O que faz |
|---|---|
| Ao editar um `.gd` | Formata o código e aponta erros de estilo |
| Ao terminar uma tarefa | Abre o projeto no Godot sem janela e acusa erros |
| `/nova-fala` | Acrescenta uma fala à tabela de legendas |
| `/nova-fase` | Monta a base de uma fase, depois de autorizada |
| `revisor-pacoca` | Revisa público, violência, padrões e segredos da história |
