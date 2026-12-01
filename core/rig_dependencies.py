"""Discover the minimal face-rig bone set from Rigify bone collections and dependencies.

The source armature is never modified. The copy keeps the three face control
collections plus only ORG/DEF/MCH bones connected to that face system.
"""
import re

BONE_PATH_PATTERN = re.compile(r'pose\\.bones\\["((?:\\\\.|[^"\\\\])*)"\\]')

FACE_COLLECTIONS = {
    "Face",
    "Face (Primary)",
    "Face (Secondary)",
}
RIGIFY_INTERNAL_COLLECTIONS = {"ORG", "DEF", "MCH"}
SPECIAL_STRETCH_BONES = {"DEF-node.004", "DEF-nose.004", "DEF-chin.001"}


def _bone_names_in_path(path):
    names = set()
    for match in BONE_PATH_PATTERN.finditer(path or ""):
        value = match.group(1)
        value = value.replace(r'\\"', '"').replace(r"\\\\", "\\")
        names.add(value)
    return names


def _bone_collections(bone):
    # Blender 4.x/5.x exposes Bone.collections as a collection of BoneCollection refs.
    return {collection.name for collection in getattr(bone, "collections", ())}


def _add_ancestors(armature, bone_name, keep, stop_at=None):
    bone = armature.data.bones.get(bone_name)
    while bone:
        if stop_at and bone.name == stop_at:
            break
        keep.add(bone.name)
        bone = bone.parent


def _driver_references(owner, armature):
    refs = set()
    animation_data = getattr(owner, "animation_data", None)
    if not animation_data:
        return refs
    for fcurve in animation_data.drivers:
        for variable in fcurve.driver.variables:
            for target in variable.targets:
                if target.id in (armature, armature.data):
                    refs.update(_bone_names_in_path(target.data_path))
    return refs


def _constraint_bone_refs(pose_bone, armature):
    """Return same-armature constraint target bone names."""
    refs = set()
    for constraint in pose_bone.constraints:
        for sub_attr, target_attr in (
            ("subtarget", "target"),
            ("pole_subtarget", "pole_target"),
        ):
            target = getattr(constraint, target_attr, None)
            subtarget = getattr(constraint, sub_attr, "")
            if target == armature and subtarget and armature.data.bones.get(subtarget):
                refs.add(subtarget)
    return refs


def discover_face_bones(armature, root_name):
    if armature.type != "ARMATURE":
        raise TypeError("Source must be an Armature.")
    if not armature.data.bones.get(root_name):
        raise ValueError(f"Face root '{root_name}' not found.")

    bones = armature.data.bones
    keep = {root_name}

    # The face control collections are the authoritative starting point.
    for bone in bones:
        if _bone_collections(bone) & FACE_COLLECTIONS:
            keep.add(bone.name)

    # Include the ORG face branch, but do not blindly keep all rig descendants.
    # Only bones in Rigify's internal collections are eligible in later closure.
    changed = True
    while changed:
        before = len(keep)

        # Keep child mechanics only when they belong to the face branch and
        # are explicitly in one of the Rigify internal collections.
        for bone in bones:
            if bone.parent and bone.parent.name in keep:
                cols = _bone_collections(bone)
                if cols & (FACE_COLLECTIONS | RIGIFY_INTERNAL_COLLECTIONS):
                    keep.add(bone.name)

        # Face controls can reference ORG/DEF/MCH helpers through constraints.
        # Include those helpers and recursively follow their constraint targets.
        for name in tuple(keep):
            pose_bone = armature.pose.bones.get(name)
            if not pose_bone:
                continue
            for target_name in _constraint_bone_refs(pose_bone, armature):
                target_bone = bones.get(target_name)
                if target_bone and (
                    _bone_collections(target_bone) & RIGIFY_INTERNAL_COLLECTIONS
                    or target_name in SPECIAL_STRETCH_BONES
                ):
                    keep.add(target_name)

        # Include DEF bones that are themselves controlled by/connected to the
        # face system. This catches facial deformers whose parent is outside the
        # retained control hierarchy but whose constraints point into it.
        for bone in bones:
            if not bone.name.startswith("DEF-") or bone.name in keep:
                continue
            pose_bone = armature.pose.bones.get(bone.name)
            if not pose_bone:
                continue
            refs = _constraint_bone_refs(pose_bone, armature)
            if refs & keep:
                keep.add(bone.name)
                keep.update(refs)

        # Explicitly retain the two known facial Stretch To deformers and their
        # target bones. Do not retain unrelated DEF bones from the DEF collection.
        for name in SPECIAL_STRETCH_BONES:
            if bones.get(name):
                pose_bone = armature.pose.bones.get(name)
                refs = _constraint_bone_refs(pose_bone, armature) if pose_bone else set()
                if refs:
                    keep.add(name)
                    keep.update(refs)

        # Driver paths can reference facial helper/control bones by name.
        for owner in (armature, armature.data):
            for ref_name in _driver_references(owner, armature):
                if bones.get(ref_name):
                    bone = bones[ref_name]
                    if (
                        _bone_collections(bone) & (FACE_COLLECTIONS | RIGIFY_INTERNAL_COLLECTIONS)
                        and (ref_name in keep or ref_name.startswith(("ORG-", "DEF-", "MCH-")))
                    ):
                        keep.add(ref_name)

        changed = len(keep) != before

    # Final safety filter: never keep non-face DEF bones solely because they
    # share the global DEF collection. A DEF bone must be connected by parent,
    # constraint, driver, or be one of the known facial Stretch To bones.
    face_def = set()
    for name in keep:
        bone = bones.get(name)
        if bone and bone.name.startswith("DEF-"):
            face_def.add(name)

    connected_def = set()
    for name in face_def:
        bone = bones[name]
        parent = bone.parent
        parent_connected = False
        while parent:
            if parent.name in keep and (
                _bone_collections(parent) & FACE_COLLECTIONS
                or parent.name == root_name
                or parent.name.startswith(("ORG-", "MCH-"))
            ):
                parent_connected = True
                break
            parent = parent.parent
        pb = armature.pose.bones.get(name)
        target_connected = bool(pb and (_constraint_bone_refs(pb, armature) & keep))
        if parent_connected or target_connected or name in SPECIAL_STRETCH_BONES:
            connected_def.add(name)

    keep.difference_update(face_def - connected_def)

    # Validate that the requested face collections were actually found.
    found_face_collections = {
        collection.name
        for collection in armature.data.collections
        if collection.name in FACE_COLLECTIONS
    }
    if not found_face_collections:
        raise ValueError(
            "No Face / Face (Primary) / Face (Secondary) bone collections found. "
            "Cannot safely classify the face rig."
        )

    return keep


def face_collection_names():
    return FACE_COLLECTIONS | RIGIFY_INTERNAL_COLLECTIONS
