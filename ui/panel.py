import bpy


class RMT_PT_main(bpy.types.Panel):
    bl_label = "Rigify-Mixamo Transfer"
    bl_idname = "RMT_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Rigify-Mixamo"

    def draw(self, context):
        layout = self.layout
        s = context.scene.rmt_settings

        box = layout.box()
        box.label(text="Meshes")
        box.prop(s, "source_mesh")
        box.prop(s, "target_mesh")
        box.operator("rmt.transfer_shape_keys", icon="SHAPEKEY_DATA")
        box.label(
            text="Hinweis: Der Transfer kann je nach Anzahl der Keys dauern.",
            icon="INFO",
        )

        box = layout.box()
        box.label(text="Face Rig – Aufgabe 2")
        box.prop(s, "source_rig")
        box.prop(s, "face_root")
        box.prop(s, "face_copy")
        box.operator("rmt.create_face_rig_copy", text="Face-Rig kopieren", icon="ARMATURE_DATA")

        box = layout.box()
        box.label(text="Rig verbinden – Aufgabe 3")
        box.prop(s, "target_rig")
        box.label(text="Face-Rig am aktuell geformten Kopf ausrichten.", icon="INFO")
        box.label(text="Pose-zu-Rest-Offset wird beim Verbinden berechnet.")
        box.label(text="Die manuelle Face-Ausrichtung bleibt erhalten.")
        box.label(text="Join-Reihenfolge: Face-Rig (Slave) → Mixamo (Master).")
        box.operator("rmt.join_face_rig_to_mixamo", icon="CONSTRAINT")

        box = layout.box()
        box.label(text="Face-Weights – Aufgabe 4")
        box.operator("rmt.transfer_face_weights", icon="GROUP_VERTEX")


def register():
    bpy.utils.register_class(RMT_PT_main)


def unregister():
    bpy.utils.unregister_class(RMT_PT_main)
