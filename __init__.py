bl_info = {"name":"Rigify-Mixamo-Transfer","author":"OpenAI","version": (0, 2, 5),
"blender":(5,3,0),"location":"View3D > Sidebar > Rigify-Mixamo",
"description":"Transfer CharMorph/Rigify data to Mixamo rigs","category":"Rigging"}
from . import properties
from .operators import shape_keys, face_rig
from .ui import panel
_modules=(properties,shape_keys,face_rig,panel)
def register():
    for m in _modules:
        if hasattr(m,"register"): m.register()
def unregister():
    for m in reversed(_modules):
        if hasattr(m,"unregister"): m.unregister()
