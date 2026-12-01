import bpy
from ..core.rig_dependencies import discover_face_bones
class RMT_OT_create_face_rig_copy(bpy.types.Operator):
    bl_idname="rmt.create_face_rig_copy"; bl_label="Create Face Rig Copy"
    bl_options={"REGISTER","UNDO"}
    def execute(self,context):
        s=context.scene.rmt_settings; src=bpy.data.objects.get(s.source_rig)
        if src is None or src.type!="ARMATURE":
            self.report({"ERROR"},f"Armature '{s.source_rig}' not found."); return {"CANCELLED"}
        if src.mode!="OBJECT":
            self.report({"ERROR"},"Source rig must be in Object Mode."); return {"CANCELLED"}
        if bpy.data.objects.get(s.face_copy):
            self.report({"ERROR"},f"'{s.face_copy}' already exists; refusing to overwrite."); return {"CANCELLED"}
        try: keep=discover_face_bones(src,s.face_root)
        except Exception as exc:
            self.report({"ERROR"},str(exc)); return {"CANCELLED"}
        cp=src.copy(); cp.data=src.data.copy(); cp.name=s.face_copy; cp.data.name=s.face_copy
        for col in src.users_collection: col.objects.link(cp)
        for pb in cp.pose.bones:
            for c in pb.constraints:
                if getattr(c,"target",None)==src: c.target=cp
                if getattr(c,"pole_target",None)==src: c.pole_target=cp
        for owner in (cp,cp.data):
            ad=owner.animation_data
            if not ad: continue
            for fc in ad.drivers:
                for var in fc.driver.variables:
                    for t in var.targets:
                        if t.id==src: t.id=cp
                        elif t.id==src.data: t.id=cp.data
        remove={b.name for b in cp.data.bones if b.name not in keep}
        bpy.ops.object.select_all(action="DESELECT")
        cp.select_set(True); context.view_layer.objects.active=cp
        bpy.ops.object.mode_set(mode="EDIT")
        for name in remove:
            b=cp.data.edit_bones.get(name)
            if b: cp.data.edit_bones.remove(b)
        bpy.ops.object.mode_set(mode="OBJECT")
        deform=sum(1 for n in keep if src.data.bones[n].use_deform)
        self.report({"INFO"},f"Created {cp.name}: {len(keep)} bones ({deform} deform).")
        print(f"RMT: {cp.name}; kept={len(keep)}; removed={len(remove)}")
        return {"FINISHED"}
def register(): bpy.utils.register_class(RMT_OT_create_face_rig_copy)
def unregister(): bpy.utils.unregister_class(RMT_OT_create_face_rig_copy)
