"""Face-rig selection and collection cleanup."""
STRETCH_SOURCE_BONES = ("DEF-nose.004", "DEF-chin.001")
FACE_CONTROL_COLLECTIONS = {
    "Face",
    "Face (Primary)",
    "Face (Secondary)",
}
KEEP_COLLECTIONS = FACE_CONTROL_COLLECTIONS | {"ORG", "DEF", "MCH"}


def discover_face_bones(armature, root_name):
    if armature is None or armature.type != "ARMATURE":
        raise TypeError("Quell-Rig ist keine Armature.")
    if armature.data.bones.get(root_name) is None:
        raise ValueError(f"Bone '{root_name}' fehlt in '{armature.name}'.")

    # Proven original method: ORG-face plus all descendants.
    keep_names = {root_name}
    changed = True
    while changed:
        changed = False
        for bone in armature.data.bones:
            if bone.parent and bone.parent.name in keep_names:
                if bone.name not in keep_names:
                    keep_names.add(bone.name)
                    changed = True

    # Explicitly include every bone in the three face control collections.
    for bone in armature.data.bones:
        collection_names = {c.name for c in getattr(bone, "collections", ())}
        if collection_names & FACE_CONTROL_COLLECTIONS:
            keep_names.add(bone.name)

    # Explicitly keep the two facial DEF bones and their Stretch To targets.
    details = {}
    for source_name in STRETCH_SOURCE_BONES:
        source_bone = armature.data.bones.get(source_name)
        pose_bone = armature.pose.bones.get(source_name)
        if source_bone is None or pose_bone is None:
            details[source_name] = {"exists": False, "targets": [], "constraints": []}
            continue

        keep_names.add(source_name)
        target_names = []
        constraint_details = []
        for constraint in pose_bone.constraints:
            if constraint.type != "STRETCH_TO":
                continue
            target_obj = constraint.target
            subtarget = getattr(constraint, "subtarget", "")
            constraint_details.append({
                "name": constraint.name,
                "target_object": target_obj.name if target_obj else None,
                "target_bone": subtarget or None,
                "same_armature": target_obj == armature,
            })
            if target_obj == armature and subtarget and armature.data.bones.get(subtarget):
                keep_names.add(subtarget)
                target_names.append(subtarget)

        details[source_name] = {
            "exists": True,
            "targets": sorted(set(target_names)),
            "constraints": constraint_details,
        }

    return keep_names, details


def remove_unwanted_collections(armature):
    removed = []
    for collection in list(armature.data.collections):
        if collection.name not in KEEP_COLLECTIONS:
            removed.append(collection.name)
            armature.data.collections.remove(collection)
    return removed
