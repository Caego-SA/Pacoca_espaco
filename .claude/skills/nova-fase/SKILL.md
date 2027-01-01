---
name: nova-fase
description: Monta a base de uma fase do jogo (pasta, cena principal e pontos de controle) no padrão do projeto Paçoca no Espaço. Use quando pedirem para criar ou começar uma fase, planeta ou área jogável.
argument-hint: "[nome da fase]"
---

# Nova fase

## Antes de criar

- **Autorização.** Fases são da etapa 5 em diante em `docs/etapas.md`, e só começam com autorização expressa do Caego. Sem ela, pare e pergunte.
- Leia a fase em `docs/desenho-do-jogo.md`: ideia nova, amigo, moradores, chefe e missões extras. Uma fase que não está lá precisa da aprovação do Caego primeiro.
- Se a cena já existe, não sobrescreva.

## Criar

O nome é minúsculo, sem acento e com `_`, igual ao da pasta em `fases/`.

1. Copie [modelos/fase.tscn](modelos/fase.tscn) para `fases/<nome>/<nome>.tscn` e troque o nome do nó `Fase` pelo da fase em PascalCase, como `FeiraDoOsso`.
2. Se `objetos/ponto_de_controle/` não existe, copie para lá [modelos/ponto_de_controle.tscn](modelos/ponto_de_controle.tscn) e [modelos/ponto_de_controle.gd](modelos/ponto_de_controle.gd).
3. Crie sob `Trechos` um `Node3D` para cada trecho, na ordem do roteiro: `Trecho1`, `Trecho2` e assim por diante. Cada planeta tem cerca de cinco.
4. Coloque sob `PontosDeControle` uma instância de `ponto_de_controle.tscn` no começo de cada trecho e outra antes do chefe, cada uma com um `codigo` único: `<fase>_01`, `<fase>_02`.
5. Apague o `.gitkeep` da pasta.

## Padrões

- A ideia nova é ensinada em lugar seguro, depois usada com perigo e, por fim, cobrada no chefe.
- Camadas de colisão: use os nomes da tabela em `docs/estrutura-tecnica.md`. O cenário fica na camada 1.
- Objetos usados em mais de uma fase vão para `objetos/`. O que é só desta fase fica na pasta dela.
- Nada de preços, vidas ou tempos no código: eles ficam em `dados/`.
- Nomes de nós, arquivos e comentários não podem revelar o mistério nem o final, porque o repositório é público.

## Conferir

Rode `bash .claude/hooks/conferir.sh` e corrija o que aparecer. Ao entregar, diga o que já existe na fase e o que ainda é espaço vazio.
