# Estrutura técnica

## Escolhas

| Assunto | Escolha | Motivo |
|---|---|---|
| Motor | Godot 4.8 | Escolha do Caego. É gratuito, sem royalties, e 4.8 é a versão estável mais recente em janeiro de 2027 |
| Linguagem | GDScript | Integrada ao Godot, dispensa instalar o .NET |
| Desenho 3D | Forward+ | Permite a névoa e as luzes que Maré e Penumbra pedem |
| Física | Jolt | Já vem no Godot |
| Modelos 3D | Arquivos `.glb`, feitos no Blender | Formato recomendado pelo Godot |
| Sistemas | Windows primeiro, Linux depois | Windows é o mais comum em casa |

**Ponto a testar cedo:** Forward+ exige mais da placa de vídeo. Se ficar lento em computadores simples, trocamos para o modo Mobile do Godot, que é mais leve e perde parte dos efeitos. Isso precisa ser medido na primeira versão jogável, antes de produzir a arte.

## Pastas

```
project.godot          configurações e controles
docs/                  documentos (o Godot ignora esta pasta)
personagens/           pacoca, florzinha, stark, dino, vandinha, rapadura, pelucio, seu_lalau, moradores
inimigos/              comuns e generais
fases/                 abertura, feira_do_osso, quintal, ferrugem, mare, penumbra, colosso
objetos/               biscoitos, portas, alavancas, ímãs, pontos de controle
sistemas/              regras que valem no jogo inteiro (tabela abaixo)
interface/             menus, legendas, loja, corações
dados/                 preços, melhorias, itens e habilidades, sem código
textos/                legendas e menus em português
audio/                 musica, vozes, efeitos
arte/                  materiais, texturas e shaders usados em mais de um lugar
testes/                testes automáticos
```

Cada personagem, inimigo ou fase guarda na própria pasta a cena, o código e o modelo. Só vai para `arte/` ou `objetos/` o que é usado em mais de um lugar.

## Sistemas

Os que o Godot mantém sempre carregados (*autoload*) são poucos, para evitar que tudo dependa de tudo.

| Sistema | Responsabilidade | Sempre carregado |
|---|---|---|
| `progresso` | Fase atual, amigos resgatados, biscoitos, melhorias, pistas, missões e pontos de patrulha; salvar e carregar | Sim |
| `troca_de_fase` | Carregar fases com tela de transição | Sim |
| `legendas` | Fila de falas: quem fala, som e texto | Sim |
| `opcoes` | Dificuldade, controles, som e acessibilidade | Sim |
| `jogador` | Movimento e estados de qualquer personagem controlado | Não |
| `companheiro` | Amigo que segue a Paçoca e executa a ajuda pedida | Não |
| `voo` | Nave na Abertura e nos trechos espaciais | Não |
| `chefe` | Etapas de uma luta contra general | Não |
| `missao` | Objetivos, situação e recompensa de uma missão extra, descritos em `dados/` | Não |
| `camera` | Câmera que segue, evita paredes e enquadra chefes | Não |

### Como as partes conversam

- **Um corpo, vários personagens.** `jogador` cuida de andar, pular e atacar. As habilidades são peças encaixadas em cada personagem. É isso que permite controlar a Vandinha e, no final, trocar entre os cinco sem refazer o jogo.
- **Objetos dizem de que ajuda precisam.** Uma porta pesada pede `forca`, um vidro pede `miado`. O amigo não conhece a porta, só responde ao pedido. Assim, um obstáculo novo não exige mexer nos amigos.
- **Avisos por sinais.** Quem junta um biscoito emite um sinal, e a tela escuta. A tela nunca muda as regras.
- **Números fora do código.** Vida, preços e tempos ficam em `dados/`, em arquivos `Resource` do Godot, para ajustar sem programar.

### Legendas

Cada fala tem um código, como `quintal_c3_florzinha_01`, com quem fala, o som e o texto. Os textos ficam em uma tabela CSV em `textos/`, que o Godot lê como tradução. Isso facilita corrigir falas e, se um dia fizer sentido, traduzir o jogo.

### Jogo salvo

Três espaços, em arquivos JSON na pasta de usuário do Godot (`user://`). Cada arquivo leva um número de versão, para que atualizações do jogo não estraguem um progresso antigo. Nada é enviado pela internet, e o jogo não coleta dados das crianças.

### Camadas de colisão

| Camada | Uso |
|---|---|
| 1 | Cenário |
| 2 | Jogador |
| 3 | Amigos |
| 4 | Inimigos |
| 5 | Objetos de interação |
| 6 | Itens para juntar |
| 7 | Metal para as botas magnéticas |
| 8 | Água |

## Regras de organização

- Nomes de arquivos e pastas em português, minúsculos, sem acento e com `_`: `general_jardineiro.tscn`.
- Cenas e recursos sempre em formato de texto (`.tscn` e `.tres`), para dar para comparar versões.
- Arquivos `.import` entram no repositório. A pasta `.godot/` não entra.
- Quando chegarem os modelos e as músicas, avaliar o Git LFS para arquivos grandes, antes de enviar o primeiro.
- Tudo o que vier de fora, como sons e modelos prontos, precisa de licença registrada em `docs/creditos.md`.
- O repositório é público: o roteiro e falas que revelam o final não entram enquanto ele estiver assim.
