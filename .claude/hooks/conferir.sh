#!/usr/bin/env bash
# Abre o projeto no Godot sem janela e falha se algum código, cena ou recurso não carregar.
#   bash .claude/hooks/conferir.sh          confere sempre
#   bash .claude/hooks/conferir.sh --hook   usado pelo Claude Code: só confere se algo mudou
set -u

pasta=$(cd "$(dirname "$0")" && pwd)
cd "$pasta/../.." || exit 1
hook=0
[ "${1:-}" = "--hook" ] && hook=1

# O Claude já recebeu os erros uma vez e está encerrando: não prender em um ciclo.
if [ "$hook" -eq 1 ] && grep -qE '"stop_hook_active"[[:space:]]*:[[:space:]]*true'; then
  exit 0
fi

marca=.godot/conferido
estado=$(git ls-files -co --exclude-standard -- \
  project.godot '*.gd' '*.tscn' '*.tres' '*.gdshader' '*.csv' '*.glb' 2>/dev/null |
  while IFS= read -r f; do [ -f "$f" ] && git hash-object "$f" && echo "$f"; done |
  git hash-object --stdin)
if [ "$hook" -eq 1 ] && [ "$(cat "$marca" 2>/dev/null)" = "$estado" ]; then
  exit 0
fi

godot=${GODOT:-}
[ -n "$godot" ] || godot=$(command -v godot || command -v godot4 || true)
if [ -z "$godot" ] && [ "${CLAUDE_CODE_REMOTE:-}" = "true" ]; then
  godot=$(bash "$pasta/baixar_godot.sh") || godot=""
fi
if [ -z "$godot" ]; then
  echo "Projeto não conferido: Godot não encontrado. Defina a variável GODOT com o caminho do executável." >&2
  exit 1
fi

importacao=$("$godot" --headless --path . --import 2>&1)
codigo1=$?
carga=$("$godot" --headless --path . --script "$pasta/conferir.gd" 2>&1)
codigo2=$?

# Em um clone novo, o Godot reclama da tradução antes de gerá-la, e do ícone que
# ilustraria esse aviso. Se ela continuar faltando, a segunda execução acusa.
erros=$(
  printf '%s\n' "$importacao" | grep 'ERROR:' | grep -vE '\.translation|p_image\.is_null'
  printf '%s\n' "$carga" | grep -A2 'ERROR:'
)
if [ "$codigo1" -ne 0 ] || [ "$codigo2" -ne 0 ] || [ -n "$erros" ]; then
  echo "O projeto tem erros no Godot:" >&2
  printf '%s\n' "${erros:-$importacao$carga}" | head -n 60 >&2
  exit 2
fi

mkdir -p .godot && echo "$estado" >"$marca"
[ "$hook" -eq 1 ] || echo "Projeto conferido no Godot, sem erros."
exit 0
