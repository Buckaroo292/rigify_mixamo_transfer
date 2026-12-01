"""Face subtree plus referenced constraint/driver bones."""
import re
PATTERN = re.compile(r"pose\\.bones\\[\\\"((?:\\\\.|[^\\\"\\\\])*)\\\"\\]")
def names_in_path(path):
    return {m.group(1).replace(r'\\\"','"').replace(r'\\\\','\\\\')
            for m in PATTERN.finditer(path or "")}
def add_ancestors(arm,name,keep):
    b=arm.data.bones.get(name)
    while b:
        keep.add(b.name); b=b.parent
def driver_bone_targets(owner,arm):
    out=set(); ad=getattr(owner,"animation_data",None)
    if not ad: return out
    for fc in ad.drivers:
        for var in fc.driver.variables:
            for t in var.targets:
                if t.id in (arm,arm.data): out.update(names_in_path(t.data_path))
    return out
def discover_face_bones(arm,root_name):
    if arm.type!="ARMATURE": raise TypeError("Source must be an Armature.")
    if not arm.data.bones.get(root_name): raise ValueError(f"Face root '{root_name}' not found.")
    keep={root_name}; changed=True
    while changed:
        changed=False
        for b in arm.data.bones:
            if b.parent and b.parent.name in keep and b.name not in keep:
                keep.add(b.name); changed=True
    # Add constraint targets and driver references, including their ancestors.
    changed=True
    while changed:
        before=len(keep)
        for name in tuple(keep):
            pb=arm.pose.bones.get(name)
            if not pb: continue
            for c in pb.constraints:
                for sub_attr,obj_attr in (("subtarget","target"),("pole_subtarget","pole_target")):
                    sub=getattr(c,sub_attr,"")
                    if getattr(c,obj_attr,None)==arm and sub: add_ancestors(arm,sub,keep)
        for owner in (arm,arm.data):
            for name in driver_bone_targets(owner,arm):
                if arm.data.bones.get(name): add_ancestors(arm,name,keep)
        changed=len(keep)!=before
    return keep
