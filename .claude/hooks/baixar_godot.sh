#!/usr/bin/env bash
# Só na nuvem: baixa o Godot oficial, confere o arquivo e escreve o caminho dele.
set -eu

versao=4.8-stable
sha256=df6cc1aa1dab73ae61bfe9607a4cbcd8e9d8312f1c2792bc7234c2c3bb3b8893
destino=$HOME/.cache/godot/$versao
executavel=$destino/Godot_v${versao}_linux.x86_64

if [ ! -x "$executavel" ]; then
  mkdir -p "$destino"
  zip=$(mktemp)
  curl -sfL -o "$zip" \
    "https://github.com/godotengine/godot/releases/download/$versao/Godot_v${versao}_linux.x86_64.zip"
  echo "$sha256  $zip" | sha256sum -c - >&2
  unzip -qo "$zip" -d "$destino"
  rm -f "$zip"
fi
echo "$executavel"
