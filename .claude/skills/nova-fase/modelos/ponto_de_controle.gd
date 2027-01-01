class_name PontoDeControle
extends Area3D
## Avisa quando o jogador chega. Quem salva o progresso escuta o sinal.

signal alcancado(codigo: StringName)

## Único no jogo inteiro, como "quintal_01".
@export var codigo: StringName

var _ja_alcancado := false


func _ready() -> void:
	body_entered.connect(_ao_entrar)


func _ao_entrar(_corpo: Node3D) -> void:
	if _ja_alcancado:
		return
	_ja_alcancado = true
	alcancado.emit(codigo)
