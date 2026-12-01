import bpy
from mathutils import Matrix
from ..core.rig_dependencies import (
    discover_face_bones,
    remove_unwanted_collections,
    FACE_CONTROL_COLLECTIONS,
)


def _get_settings_objects(context):
    s = context.scene.rmt_settings
    source_rig = bpy.data.objects.get(s.source_rig)
    target_rig = bpy.data.objects.get(s.target_rig)
    face_copy = bpy.data.objects.get(s.face_copy)
    return s, source_rig, target_rig, face_copy


def _topology_matches(a, b):
    if len(a.data.vertices) != len(b.data.vertices):
        return False, "Vertex-Anzahl unterschiedlich."
    if len(a.data.edges) != len(b.data.edges):
        return False, "Edge-Anzahl unterschiedlich."
    if len(a.data.polygons) != len(b.data.polygons):
        return False, "Polygon-Anzahl unterschiedlich."
    for ea, eb in zip(a.data.edges, b.data.edges):
        if tuple(ea.vertices) != tuple(eb.vertices):
            return False, "Edge-Verbindungen/Reihenfolge unterschiedlich."
    for pa, pb in zip(a.data.polygons, b.data.polygons):
        if tuple(pa.vertices) != tuple(pb.vertices):
            return False, "Polygon-Verbindungen/Reihenfolge unterschiedlich."
    return True, ""


class RMT_OT_create_face_rig_copy(bpy.types.Operator):
    bl_idname = "rmt.create_face_rig_copy"
    bl_label = "Face-Rig kopieren"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        settings = context.scene.rmt_settings
        source = bpy.data.objects.get(settings.source_rig)
        copy_name = settings.face_copy
        root_name = settings.face_root

        if source is None or source.type != "ARMATURE":
            self.report({"ERROR"}, f"Quell-Rig '{settings.source_rig}' nicht gefunden.")
            return {"CANCELLED"}
        if source.mode != "OBJECT":
            self.report({"ERROR"}, "Bitte zuerst in den Object Mode wechseln.")
            return {"CANCELLED"}
        if bpy.data.objects.get(copy_name):
            self.report({"ERROR"}, f"'{copy_name}' existiert bereits. Bitte erst prüfen/umbenennen.")
            return {"CANCELLED"}

        try:
            keep_names, stretch_info = discover_face_bones(source, root_name)
        except Exception as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}

        wm = context.window_manager
        wm.progress_begin(0, 3)
        face_copy = None
        try:
            face_copy = source.copy()
            face_copy.data = source.data.copy()
            face_copy.name = copy_name
            face_copy.data.name = f"{copy_name}_ArmatureData"
            for collection in source.users_collection:
                collection.objects.link(face_copy)

            for pose_bone in face_copy.pose.bones:
                for constraint in pose_bone.constraints:
                    if getattr(constraint, "target", None) == source:
                        constraint.target = face_copy
                    if getattr(constraint, "pole_target", None) == source:
                        constraint.pole_target = face_copy

            wm.progress_update(1)
            for owner in (face_copy, face_copy.data):
                ad = owner.animation_data
                if not ad:
                    continue
                for fcurve in ad.drivers:
                    for variable in fcurve.driver.variables:
                        for target in variable.targets:
                            if target.id == source:
                                target.id = face_copy
                            elif target.id == source.data:
                                target.id = face_copy.data

            wm.progress_update(2)
            original_count = len(face_copy.data.bones)
            remove_names = {
                bone.name for bone in face_copy.data.bones
                if bone.name not in keep_names
            }
            bpy.ops.object.select_all(action="DESELECT")
            face_copy.select_set(True)
            context.view_layer.objects.active = face_copy
            bpy.ops.object.mode_set(mode="EDIT")
            for name in remove_names:
                eb = face_copy.data.edit_bones.get(name)
                if eb:
                    face_copy.data.edit_bones.remove(eb)
            bpy.ops.object.mode_set(mode="OBJECT")

            removed_collections = remove_unwanted_collections(face_copy)
            remaining = {b.name for b in face_copy.data.bones}
            missing_targets = {
                target for info in stretch_info.values()
                for target in info["targets"] if target not in remaining
            }
            if missing_targets:
                raise RuntimeError(f"Stretch-To-Ziele fehlen: {sorted(missing_targets)}")

            msg = (
                f"{copy_name}: {original_count} Ausgangs-Bones, "
                f"{len(remove_names)} entfernt, {len(remaining)} verblieben; "
                f"{len(removed_collections)} Collections entfernt."
            )
            self.report({"INFO"}, msg)
            print("\n=== FACE-RIG-COPY DIAGNOSE ===")
            print(msg)
            print("Face-Control-Bones aus Collections:", sorted(
                b.name for b in source.data.bones
                if {c.name for c in getattr(b, "collections", ())} & FACE_CONTROL_COLLECTIONS
            ))
            for bone_name, info in stretch_info.items():
                print(f"{bone_name}: vorhanden={info['exists']}, Stretch-To-Ziele={info['targets']}")
            print("Verbliebene Collections:", sorted(c.name for c in face_copy.data.collections))
            print("==============================\n")
            return {"FINISHED"}
        except Exception as exc:
            if bpy.context.object and bpy.context.object.mode != "OBJECT":
                bpy.ops.object.mode_set(mode="OBJECT")
            if face_copy and bpy.data.objects.get(face_copy.name):
                bpy.data.objects.remove(face_copy, do_unlink=True)
            self.report({"ERROR"}, f"Face-Rig-Kopie fehlgeschlagen: {exc}")
            return {"CANCELLED"}
        finally:
            wm.progress_end()


class RMT_OT_join_face_rig_to_mixamo(bpy.types.Operator):
    bl_idname = "rmt.join_face_rig_to_mixamo"
    bl_label = "Face-Rig mit Mixamo verbinden"
    bl_options = {"REGISTER", "UNDO"}

    manual_alignment_confirmed: bpy.props.BoolProperty(
        name="Manuelle Ausrichtung geprüft",
        description="Das Face-Rig ist im aktuellen Mixamo-Posezustand am Kopf ausgerichtet",
        default=False,
    )

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=500)

    def draw(self, context):
        layout = self.layout
        layout.label(text="Face-Rig vorher am aktuell geformten Kopf ausrichten.")
        layout.label(text="Der Pose-zu-Rest-Offset des Mixamo-Kopfes wird automatisch übernommen.")
        layout.label(text="Die Ausrichtung der Face-Bones und der Augen-Steuerung bleibt erhalten.")
        layout.prop(self, "manual_alignment_confirmed")

    def execute(self, context):
        if not self.manual_alignment_confirmed:
            self.report(
                {"WARNING"},
                "Abgebrochen: Face-Rig zuerst am aktuell geformten Kopf ausrichten und bestätigen."
            )
            return {"CANCELLED"}

        s, source_rig, target_rig, face_copy = _get_settings_objects(context)
        if target_rig is None or target_rig.type != "ARMATURE":
            self.report({"ERROR"}, f"Mixamo-Rig '{s.target_rig}' nicht gefunden.")
            return {"CANCELLED"}
        if face_copy is None or face_copy.type != "ARMATURE":
            self.report({"ERROR"}, f"Face-Copy '{s.face_copy}' nicht gefunden.")
            return {"CANCELLED"}
        if source_rig is None or source_rig.type != "ARMATURE":
            self.report({"ERROR"}, f"Source-Rig '{s.source_rig}' nicht gefunden.")
            return {"CANCELLED"}
        if target_rig == face_copy:
            self.report({"ERROR"}, "Face-Rig ist bereits das Mixamo-Rig.")
            return {"CANCELLED"}
        if target_rig.mode != "OBJECT" or face_copy.mode != "OBJECT":
            self.report({"ERROR"}, "Beide Rigs müssen im Object Mode sein.")
            return {"CANCELLED"}

        head_name = "mixamorig:Head"
        root_name = s.face_root
        head_rest = target_rig.data.bones.get(head_name)
        head_pose = target_rig.pose.bones.get(head_name)
        root_bone = face_copy.data.bones.get(root_name)
        if head_rest is None or head_pose is None:
            self.report({"ERROR"}, f"Mixamo-Knochen '{head_name}' fehlt.")
            return {"CANCELLED"}
        if root_bone is None:
            self.report({"ERROR"}, f"Face-Root '{root_name}' fehlt in der Kopie.")
            return {"CANCELLED"}

        # Read the evaluated pose position of the Mixamo head and its rest
        # position. This reproduces the user's Empty-parenting workflow:
        # Empty 2 is moved from posed-head position to rest-head position,
        # carrying Empty 1 (and therefore the Face-Rig origin) by that delta.
        try:
            context.view_layer.update()
            depsgraph = context.evaluated_depsgraph_get()
            target_eval = target_rig.evaluated_get(depsgraph)
            pose_head_eval = target_eval.pose.bones.get(head_name)
            if pose_head_eval is None:
                raise RuntimeError(f"Evaluierter Pose-Bone '{head_name}' fehlt.")

            pose_head_world = target_eval.matrix_world @ pose_head_eval.head
            rest_head_world = target_rig.matrix_world @ head_rest.head_local
            pose_to_rest_delta = rest_head_world - pose_head_world

            # Translate the whole face armature in world space. This is
            # equivalent to moving Empty 2 to the rest-head cursor while
            # Empty 1 is parented to it with Keep Offset, then snapping the
            # Face-Rig object origin to Empty 1.
            old_face_matrix = face_copy.matrix_world.copy()
            face_copy.matrix_world = (
                Matrix.Translation(pose_to_rest_delta) @ old_face_matrix
            )
            context.view_layer.update()

            root_head_world_after_offset = (
                face_copy.matrix_world @ root_bone.head_local
            )
            print("\\n=== RMT POSE/REST ALIGNMENT ===")
            print("Target rig:", target_rig.name)
            print("Head bone:", head_name)
            print("Pose head world:", tuple(pose_head_world))
            print("Rest head world:", tuple(rest_head_world))
            print("Applied pose-to-rest translation:", tuple(pose_to_rest_delta))
            print("Face root head world after offset:", tuple(root_head_world_after_offset))
            print("==============================\\n")
        except Exception as exc:
            self.report({"ERROR"}, f"Pose-/Rest-Offset konnte nicht berechnet werden: {exc}")
            return {"CANCELLED"}

        # Retarget constraints/drivers before joining.
        for pb in face_copy.pose.bones:
            for con in pb.constraints:
                if getattr(con, "target", None) == face_copy:
                    con.target = target_rig
                if getattr(con, "pole_target", None) == face_copy:
                    con.pole_target = target_rig
        for owner in (face_copy, face_copy.data):
            ad = owner.animation_data
            if not ad:
                continue
            for fc in ad.drivers:
                for var in fc.driver.variables:
                    for t in var.targets:
                        if t.id == face_copy:
                            t.id = target_rig
                        elif t.id == face_copy.data:
                            t.id = target_rig.data

        bpy.ops.object.select_all(action="DESELECT")
        face_copy.select_set(True)       # slave first
        target_rig.select_set(True)      # master last / active
        context.view_layer.objects.active = target_rig

        try:
            bpy.ops.object.join()

            # Parent ORG-face to Mixamo Head in rest/edit space. The
            # pose-to-rest offset was already applied exactly once above.
            bpy.ops.object.mode_set(mode="EDIT")
            root = target_rig.data.edit_bones.get(root_name)
            eyes = target_rig.data.edit_bones.get("eyes")
            head = target_rig.data.edit_bones.get(head_name)
            if root is None or eyes is None or head is None:
                missing = [
                    name for name, bone in (
                        (root_name, root),
                        ("eyes", eyes),
                        (head_name, head),
                    ) if bone is None
                ]
                raise RuntimeError(
                    "Nach Join fehlen erforderliche Bones: " + ", ".join(missing)
                )
            root.parent = head
            root.use_connect = False

            # Die zentrale Augen-Steuerung wird ebenfalls direkt an den
            # Mixamo-Kopf gehängt, damit sie dessen Kopfbewegung mitführt.
            eyes.parent = head
            eyes.use_connect = False
            bpy.ops.object.mode_set(mode="OBJECT")
        except Exception as exc:
            if target_rig.mode != "OBJECT":
                bpy.ops.object.mode_set(mode="OBJECT")
            self.report({"ERROR"}, f"Verbinden/Parenting fehlgeschlagen: {exc}")
            return {"CANCELLED"}

        self.report(
            {"INFO"},
            f"Face-Rig verbunden. Pose-zu-Rest-Offset angewendet; "
            f"{root_name} und eyes sind Kinder von {head_name}."
        )
        return {"FINISHED"}


class RMT_OT_transfer_face_weights(bpy.types.Operator):
    bl_idname = "rmt.transfer_face_weights"
    bl_label = "Face-Weights übertragen"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s, source_rig, target_rig, face_copy = _get_settings_objects(context)
        src = bpy.data.objects.get(s.source_mesh)
        dst = bpy.data.objects.get(s.target_mesh)

        if source_rig is None or source_rig.type != "ARMATURE":
            self.report({"ERROR"}, f"Source-Rig '{s.source_rig}' nicht gefunden.")
            return {"CANCELLED"}
        if src is None or dst is None or src.type != "MESH" or dst.type != "MESH":
            self.report({"ERROR"}, "Source-/Target-Mesh nicht gefunden oder kein Mesh.")
            return {"CANCELLED"}
        if src == dst:
            self.report({"ERROR"}, "Source- und Target-Mesh sind identisch.")
            return {"CANCELLED"}

        same, reason = _topology_matches(src, dst)
        if not same:
            self.report({"ERROR"}, f"Mesh-Topologie stimmt nicht überein: {reason}")
            return {"CANCELLED"}

        try:
            keep_names, _details = discover_face_bones(source_rig, s.face_root)
        except Exception as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}

        deform_names = sorted(
            name for name in keep_names
            if source_rig.data.bones.get(name)
            and source_rig.data.bones[name].use_deform
            and src.vertex_groups.get(name) is not None
        )
        if not deform_names:
            self.report({"ERROR"}, "Keine passenden Face-Deform-Bones mit Vertex Groups im Source-Mesh gefunden.")
            return {"CANCELLED"}

        wm = context.window_manager
        wm.progress_begin(0, len(deform_names))
        transferred = 0
        skipped_empty = []
        try:
            source_group_indices = {g.name: g.index for g in src.vertex_groups}
            for step, group_name in enumerate(deform_names, start=1):
                source_group = src.vertex_groups[group_name]
                source_index = source_group.index
                entries = []
                for vertex in src.data.vertices:
                    for assignment in vertex.groups:
                        if assignment.group == source_index and assignment.weight > 0.0:
                            entries.append((vertex.index, assignment.weight))
                            break

                if not entries:
                    skipped_empty.append(group_name)
                    wm.progress_update(step)
                    continue

                target_group = dst.vertex_groups.get(group_name)
                if target_group is not None:
                    dst.vertex_groups.remove(target_group)
                target_group = dst.vertex_groups.new(name=group_name)
                for vertex_index, weight in entries:
                    target_group.add([vertex_index], weight, "REPLACE")

                transferred += 1
                wm.progress_update(step)
        except Exception as exc:
            self.report({"ERROR"}, f"Face-Weight-Transfer fehlgeschlagen: {exc}")
            return {"CANCELLED"}
        finally:
            wm.progress_end()

        self.report(
            {"INFO"},
            f"{transferred} Face-Vertex-Groups übertragen; "
            f"{len(skipped_empty)} leer."
        )
        print("Face-Weights übertragen:", transferred)
        print("Leere Face-Gruppen:", skipped_empty)
        print("Vertex-Topologie geprüft; Gewichte per identischem Vertex-Index übertragen.")
        return {"FINISHED"}


_CLASSES = (
    RMT_OT_create_face_rig_copy,
    RMT_OT_join_face_rig_to_mixamo,
    RMT_OT_transfer_face_weights,
)


def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
