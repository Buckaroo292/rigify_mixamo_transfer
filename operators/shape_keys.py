"""Port of the supplied ShapeKeyCopy.py; transfer logic retained."""
import bpy
class RMT_OT_transfer_shape_keys(bpy.types.Operator):
    bl_idname="rmt.transfer_shape_keys"; bl_label="Transfer Shape Keys"
    bl_options={"REGISTER","UNDO"}
    def execute(self,context):
        s=context.scene.rmt_settings
        src=bpy.data.objects.get(s.source_mesh); dst=bpy.data.objects.get(s.target_mesh)
        if src is None or dst is None or src.type!="MESH" or dst.type!="MESH":
            self.report({"ERROR"},"Source/target mesh missing or not a mesh."); return {"CANCELLED"}
        if src.data.shape_keys is None or dst.data.shape_keys is not None:
            self.report({"ERROR"},"Source needs shape keys; target must have none."); return {"CANCELLED"}
        if not src.data.shape_keys.use_relative:
            self.report({"ERROR"},"Only relative shape keys are supported."); return {"CANCELLED"}
        if len(src.data.vertices)!=len(dst.data.vertices) or len(src.data.polygons)!=len(dst.data.polygons):
            self.report({"ERROR"},"Different mesh topology."); return {"CANCELLED"}
        for a,b in zip(src.data.polygons,dst.data.polygons):
            if tuple(a.vertices)!=tuple(b.vertices):
                self.report({"ERROR"},"Different polygon topology/order."); return {"CANCELLED"}
        try:
            transform=(dst.matrix_world.inverted_safe() @ src.matrix_world).to_3x3()
            dst.shape_key_add(name="Basis",from_mix=False)
            sk=src.data.shape_keys.key_blocks; tk=dst.data.shape_keys.key_blocks
            for k in sk[1:]:
                n=dst.shape_key_add(name=k.name,from_mix=False)
                n.slider_min=k.slider_min; n.slider_max=k.slider_max
                n.value=k.value; n.mute=k.mute
                n.interpolation=k.interpolation; n.vertex_group=k.vertex_group
            for k in sk[1:]:
                out=tk[k.name]; out.relative_key=tk[k.relative_key.name]
                for i in range(len(k.data)):
                    delta=k.data[i].co-k.relative_key.data[i].co
                    out.data[i].co=out.relative_key.data[i].co+transform @ delta
        except Exception as exc:
            self.report({"ERROR"},f"Shape-key transfer failed: {exc}"); return {"CANCELLED"}
        self.report({"INFO"},f"Transferred {len(src.data.shape_keys.key_blocks)-1} shape keys.")
        return {"FINISHED"}
def register(): bpy.utils.register_class(RMT_OT_transfer_shape_keys)
def unregister(): bpy.utils.unregister_class(RMT_OT_transfer_shape_keys)
