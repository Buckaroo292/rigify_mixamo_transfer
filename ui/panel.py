import bpy
class RMT_PT_main(bpy.types.Panel):
    bl_label="Rigify-Mixamo Transfer"; bl_idname="RMT_PT_main"
    bl_space_type="VIEW_3D"; bl_region_type="UI"; bl_category="Rigify-Mixamo"
    def draw(self,context):
        l=self.layout; s=context.scene.rmt_settings
        b=l.box(); b.label(text="Meshes"); b.prop(s,"source_mesh"); b.prop(s,"target_mesh")
        l.operator("rmt.transfer_shape_keys",icon="SHAPEKEY_DATA")
        l.label(text="Hinweis: Der Transfer kann je nach Anzahl der Keys dauern.", icon="INFO")
        b=l.box(); b.label(text="Face Rig"); b.prop(s,"source_rig")
        b.prop(s,"face_root"); b.prop(s,"face_copy")
        b.operator("rmt.create_face_rig_copy",icon="ARMATURE_DATA")
def register(): bpy.utils.register_class(RMT_PT_main)
def unregister(): bpy.utils.unregister_class(RMT_PT_main)
