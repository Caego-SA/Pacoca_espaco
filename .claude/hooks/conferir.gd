extends SceneTree
## Carrega todos os códigos, cenas e recursos do projeto. A importação sozinha
## não acusa erro de código nem referência quebrada.

const EXTENSOES: Array[String] = ["gd", "tscn", "tres", "gdshader"]


func _initialize() -> void:
	var falhas := _conferir("res://")
	quit(1 if falhas > 0 else 0)


func _conferir(pasta: String) -> int:
	var falhas := 0
	for nome in DirAccess.get_directories_at(pasta):
		if nome.begins_with(".") or nome == "addons":
			continue
		falhas += _conferir(pasta.path_join(nome))
	for nome in DirAccess.get_files_at(pasta):
		if nome.get_extension() not in EXTENSOES:
			continue
		var caminho := pasta.path_join(nome)
		var recurso := load(caminho)
		if recurso == null or (recurso is GDScript and not recurso.can_instantiate()):
			printerr("ERROR: não carregou: " + caminho)
			falhas += 1
	return falhas
