#!/usr/bin/env bash
# Depois que o Claude edita um .gd: formata e aponta erros de estilo.
# Sem argumento, lê o aviso do Claude Code pela entrada padrão. Também aceita arquivos:
#   bash .claude/hooks/formatar.sh sistemas/progresso.gd
set -u

if [ $# -gt 0 ]; then
  arquivos=("$@")
else
  # Extrai "file_path" sem depender de jq, que não vem no Windows.
  caminho=$(tr -d '\n' | grep -oE '"file_path"[[:space:]]*:[[:space:]]*"([^"\\]|\\.)*"' | head -n 1 |
    sed -E 's/^"file_path"[[:space:]]*:[[:space:]]*"//; s/"$//; s/\\\\/\//g')
  arquivos=("$caminho")
fi

falhou=0
for arquivo in "${arquivos[@]}"; do
  case "$arquivo" in
    */addons/* | addons/*) continue ;; # código de terceiros
    *.gd) ;;
    *) continue ;;
  esac
  [ -f "$arquivo" ] || continue

  if ! command -v gdformat >/dev/null 2>&1; then
    echo "gdformat não está instalado, então $arquivo não foi conferido. Para instalar: pip install \"gdtoolkit==4.8.0\"" >&2
    exit 1 # avisa sem interromper
  fi
  saida=$(gdformat "$arquivo" 2>&1) || { falhou=1; echo "$saida" >&2; continue; }
  saida=$(gdlint "$arquivo" 2>&1) || { falhou=1; echo "$saida" >&2; }
done

# Código 2 devolve a mensagem para o Claude corrigir.
[ "$falhou" -eq 0 ] || exit 2
