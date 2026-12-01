import bpy
class RMT_Settings(bpy.types.PropertyGroup):
    source_mesh:bpy.props.StringProperty(name="Source Mesh",default="cm_antonia")
    target_mesh:bpy.props.StringProperty(name="Target Mesh",default="cm_antonia.001")
    source_rig:bpy.props.StringProperty(name="Source Rig",default="cm_antonia_rig")
    target_rig:bpy.props.StringProperty(name="Mixamo Rig",default="Armature")
    face_root:bpy.props.StringProperty(name="Face Root",default="ORG-face")
    face_copy:bpy.props.StringProperty(name="Face Copy",default="face-rig-copy")
def register():
    bpy.utils.register_class(RMT_Settings)
    bpy.types.Scene.rmt_settings=bpy.props.PointerProperty(type=RMT_Settings)
def unregister():
    del bpy.types.Scene.rmt_settings
    bpy.utils.unregister_class(RMT_Settings)
