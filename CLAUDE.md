# Paçoca no Espaço

Jogo 3D em Godot 4.8 e GDScript, para 10 a 12 anos. Responda ao Caego em português.

- Leia antes de mudar o jogo: `docs/desenho-do-jogo.md` (como se joga), `docs/estrutura-tecnica.md` (pastas, nomes e sistemas) e `docs/etapas.md`.
- As etapas 4 em diante criam algo jogável e só começam com autorização expressa do Caego.
- O repositório é público: nada do roteiro que revele o mistério ou o final entra em arquivos, commits ou pull requests.

## Conferir o trabalho

No computador, os hooks de `.claude/settings.json` fazem isto sozinhos. Nas conversas na nuvem de um projeto eles não rodam, então execute você:

- Depois de editar `.gd`: `bash .claude/hooks/formatar.sh <arquivos>`. Se faltar o `gdformat`: `pip install "gdtoolkit==4.8.0"`.
- Antes de concluir mudanças em código, cenas ou recursos: `bash .claude/hooks/conferir.sh`. Na nuvem, ele baixa o Godot na primeira vez.
- Antes de abrir um pull request com fases, falas, personagens, inimigos ou documentos: peça a revisão do subagente `revisor-pacoca`.
