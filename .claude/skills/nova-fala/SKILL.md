---
name: nova-fala
description: Adiciona ou altera falas e legendas do jogo na tabela textos/legendas.csv, com código, personagem, referência do áudio e texto em português. Use quando pedirem uma fala, legenda ou diálogo novo.
argument-hint: "[fase] [cena] [personagem] [texto]"
---

# Nova fala

As falas do jogo são latidos, miados e outros sons, com legenda em português. Cada uma é uma linha de `textos/legendas.csv`.

## Antes de escrever

- **O repositório é público.** Se a fala revela o mistério ou o final, não grave. Avise o Caego e espere a decisão dele.
- Use a fala do roteiro aprovado, se existir. Se você inventar, diga isso ao entregar.
- Público de 10 a 12 anos: frase curta, até cerca de 80 caracteres por legenda. Fala maior vira duas linhas seguidas.
- Respeite o jeito de cada personagem, descrito em `docs/desenho-do-jogo.md`.

## Código

`<fase>_c<cena>_<personagem>_<número>`, por exemplo `quintal_c3_florzinha_01`.

- **fase**: nome de uma pasta de `fases/`
- **cena**: número da cena no roteiro
- **personagem**: nome de uma pasta de `personagens/`, ou o nome em minúsculas e sem acento de um general ou morador
- **número**: dois dígitos, contando as falas desse personagem nessa cena. Continue do maior que já existe

Nunca mude o código de uma fala existente, porque cenas e áudios apontam para ele. Para corrigir, altere só o texto.

## Tabela

Se `textos/legendas.csv` ainda não existe, crie em UTF-8 com este cabeçalho:

```csv
keys,pt_BR,_personagem,_som
```

O Godot ignora as colunas que começam com `_`. Elas servem para quem grava e revisa. Exemplo de linha:

```csv
quintal_c3_florzinha_01,"Calma, eu seguro a porta.",florzinha,res://audio/vozes/quintal/quintal_c3_florzinha_01.ogg
```

- Texto sempre entre aspas. Aspas dentro do texto são dobradas: `""`.
- Mantenha juntas as linhas da mesma cena, na ordem em que são ditas.
- O som é sempre `res://audio/vozes/<fase>/<código>.ogg`. Não crie arquivo de áudio vazio: liste o que falta gravar.

Na primeira fala do projeto, rode a conferência abaixo para o Godot gerar a tradução. Depois registre em `project.godot`, na seção `[internationalization]` que já existe:

```
locale/translations=PackedStringArray("res://textos/legendas.pt_BR.translation")
```

## Conferir

1. Nenhum código repetido: `cut -d, -f1 textos/legendas.csv | sort | uniq -d` não mostra nada.
2. `bash .claude/hooks/conferir.sh` termina sem erros.
3. Inclua no commit o `textos/legendas.csv.import`. Os `.translation` ficam fora, porque o Godot os recria.

Ao entregar, mostre as falas criadas e quais áudios ainda faltam.
