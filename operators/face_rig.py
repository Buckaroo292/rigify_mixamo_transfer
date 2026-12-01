import bpy
from ..core.rig_dependencies import discover_face_bones


class RMT_OT_create_face_rig_copy(bpy.types.Operator):
    bl_idname = "rmt.create_face_rig_copy"
    bl_label = "Create Face Rig Copy"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        settings = context.scene.rmt_settings
        source = bpy.data.objects.get(settings.source_rig)

        if source is None or source.type != "ARMATURE":
            self.report({"ERROR"}, f"Armature '{settings.source_rig}' not found.")
            return {"CANCELLED"}
        if source.mode != "OBJECT":
            self.report({"ERROR"}, "Source rig must be in Object Mode.")
            return {"CANCELLED"}

        try:
            keep = discover_face_bones(source, settings.face_root)
        except Exception as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}

        # Build and prune a temporary copy first. Existing output is untouched
        # unless the new copy has been created successfully.
        wm = context.window_manager
        wm.progress_begin(0, 3)
        temp_name = settings.face_copy + "__TEMP"
        old_temp = bpy.data.objects.get(temp_name)
        if old_temp:
            bpy.data.objects.remove(old_temp, do_unlink=True)

        try:
            wm.progress_update(1)
            copy_obj = source.copy()
            copy_obj.data = source.data.copy()
            copy_obj.name = temp_name
            copy_obj.data.name = temp_name
            for collection in source.users_collection:
                collection.objects.link(copy_obj)

            for pose_bone in copy_obj.pose.bones:
                for constraint in pose_bone.constraints:
                    if getattr(constraint, "target", None) == source:
                        constraint.target = copy_obj
                    if getattr(constraint, "pole_target", None) == source:
                        constraint.pole_target = copy_obj

            for owner in (copy_obj, copy_obj.data):
                animation_data = owner.animation_data
                if not animation_data:
                    continue
                for fcurve in animation_data.drivers:
                    for variable in fcurve.driver.variables:
                        for target in variable.targets:
                            if target.id == source:
                                target.id = copy_obj
                            elif target.id == source.data:
                                target.id = copy_obj.data

            wm.progress_update(2)
            remove_names = {bone.name for bone in copy_obj.data.bones if bone.name not in keep}
            bpy.ops.object.select_all(action="DESELECT")
            copy_obj.select_set(True)
            context.view_layer.objects.active = copy_obj
            bpy.ops.object.mode_set(mode="EDIT")
            for name in remove_names:
                edit_bone = copy_obj.data.edit_bones.get(name)
                if edit_bone:
                    copy_obj.data.edit_bones.remove(edit_bone)
            bpy.ops.object.mode_set(mode="OBJECT")

            # Replace only the explicitly configured output object, after the
            # temporary result has been built and pruned successfully.
            previous = bpy.data.objects.get(settings.face_copy)
            if previous:
                bpy.data.objects.remove(previous, do_unlink=True)
            copy_obj.name = settings.face_copy
            copy_obj.data.name = settings.face_copy
            wm.progress_update(3)

            deform_count = sum(
                1 for name in keep
                if source.data.bones.get(name) and source.data.bones[name].use_deform
            )
            self.report(
                {"INFO"},
                f"Created {copy_obj.name}: {len(keep)} bones "
                f"({deform_count} deform); removed {len(remove_names)}."
            )
            print(
                f"Rigify-Mixamo-Transfer: {copy_obj.name}; "
                f"kept={len(keep)}; removed={len(remove_names)}"
            )
            return {"FINISHED"}

        except Exception as exc:
            temp_obj = bpy.data.objects.get(temp_name)
            if temp_obj:
                bpy.data.objects.remove(temp_obj, do_unlink=True)
            self.report({"ERROR"}, f"Face rig copy failed: {exc}")
            return {"CANCELLED"}
        finally:
            wm.progress_end()


def register():
    bpy.utils.register_class(RMT_OT_create_face_rig_copy)


def unregister():
    bpy.utils.unregister_class(RMT_OT_create_face_rig_copy)
