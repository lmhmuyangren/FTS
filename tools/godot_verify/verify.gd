extends SceneTree
## Godot 4.5 导入验证：加载 assets/ 下全部 GLB，检查 MeshInstance3D / Skeleton3D / AnimationPlayer /
## 材质贴图 / AABB 尺寸，输出 verify_report.json。
## 运行：godot --headless --path tools/godot_verify --script res://verify.gd

const ASSET_DIR := "res://assets"
const OUT_PATH := "res://verify_report.json"


func _initialize() -> void:
	var files: Array[String] = []
	_collect(files, ASSET_DIR)
	files.sort()
	var results: Array = []
	var errors: Array = []
	for path in files:
		var rec := _inspect(path)
		results.append(rec)
		if rec["ok"] == false:
			errors.append({"file": path, "error": rec.get("error", "unknown")})
	var report := {
		"godot_version": Engine.get_version_info()["string"],
		"count": results.size(),
		"ok_count": results.filter(func(r): return r["ok"]).size(),
		"failed": errors,
		"assets": results,
	}
	var f := FileAccess.open(OUT_PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(report, "  "))
		f.close()
	print("GODOT_VERIFY count=%d ok=%d failed=%d -> %s" % [results.size(), report["ok_count"], errors.size(), OUT_PATH])
	for e in errors:
		print("  FAIL ", e["file"], ": ", e["error"])
	quit(0)


func _collect(out: Array[String], dir_path: String) -> void:
	var dir := DirAccess.open(dir_path)
	if dir == null:
		return
	dir.list_dir_begin()
	var name := dir.get_next()
	while name != "":
		if name.begins_with("."):
			name = dir.get_next()
			continue
		var full := dir_path.path_join(name)
		if dir.current_is_dir():
			_collect(out, full)
		elif name.to_lower().ends_with(".glb"):
			out.append(full)
		name = dir.get_next()
	dir.list_dir_end()


func _inspect(path: String) -> Dictionary:
	var rec := {"file": path.replace("res://assets/", ""), "ok": false}
	var packed := ResourceLoader.load(path) as PackedScene
	if packed == null:
		rec["error"] = "cannot load PackedScene"
		return rec
	var root: Node = packed.instantiate()
	if root == null:
		rec["error"] = "cannot instantiate"
		return rec
	var mesh_count := 0
	var total_tris := 0
	var total_verts := 0
	var surfaces := 0
	var materials := {}
	var textures := 0
	var skeleton_bones := 0
	var skeleton_count := 0
	var skin_count := 0
	var anims: Array = []
	var aabb := AABB()
	var first := true
	var stack: Array = [root]
	while stack.size() > 0:
		var node: Node = stack.pop_back()
		if node is MeshInstance3D:
			mesh_count += 1
			var mi := node as MeshInstance3D
			var mesh: Mesh = mi.mesh
			if mesh:
				var local_aabb: AABB = mi.get_aabb()
				var xf: Transform3D = mi.global_transform if mi.is_inside_tree() else mi.transform
				# 用根空间近似（未入场景树时 scene 根 origin 为 0）
				var world_aabb: AABB = mi.transform * local_aabb
				if first:
					aabb = world_aabb
					first = false
				else:
					aabb = aabb.merge(world_aabb)
				surfaces += mesh.get_surface_count()
				for s in range(mesh.get_surface_count()):
					var mat: Material = mesh.surface_get_material(s)
					if mat:
						materials[mat.resource_name if mat.resource_name != "" else str(mat.get_instance_id())] = true
						if mat is BaseMaterial3D:
							var bm := mat as BaseMaterial3D
							if bm.albedo_texture or bm.normal_texture or bm.orm_texture:
								textures += 1
					var arrays := mesh.surface_get_arrays(s)
					if arrays.size() > Mesh.ARRAY_MAX:
						var idx = arrays[Mesh.ARRAY_INDEX]
						var verts = arrays[Mesh.ARRAY_VERTEX]
						if idx is PackedInt32Array and idx.size() > 0:
							total_tris += int(idx.size() / 3)
						elif verts is PackedVector3Array:
							total_tris += int(verts.size() / 3)
						if verts is PackedVector3Array:
							total_verts += verts.size()
			if mi.skin != null:
				skin_count += 1
		elif node is Skeleton3D:
			skeleton_count += 1
			skeleton_bones += (node as Skeleton3D).get_bone_count()
		elif node is AnimationPlayer:
			var ap := node as AnimationPlayer
			for a in ap.get_animation_list():
				var anim := ap.get_animation(a)
				anims.append({"name": str(a), "length": snappedf(anim.length, 0.01)})
		for ch in node.get_children():
			stack.push_back(ch)
	rec["ok"] = mesh_count > 0
	rec["mesh_instances"] = mesh_count
	rec["surfaces"] = surfaces
	rec["triangles"] = total_tris
	rec["vertices"] = total_verts
	rec["materials"] = materials.keys()
	rec["textured_materials"] = textures
	rec["skeletons"] = skeleton_count
	rec["skeleton_bones"] = skeleton_bones
	rec["skin_instances"] = skin_count
	rec["animations"] = anims
	rec["aabb_size_m"] = [snappedf(aabb.size.x, 0.01), snappedf(aabb.size.y, 0.01), snappedf(aabb.size.z, 0.01)]
	if not rec["ok"]:
		rec["error"] = "no MeshInstance3D found"
	root.free()
	return rec
