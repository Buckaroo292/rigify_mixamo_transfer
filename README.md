# Rigify-Mixamo-Transfer v0.1.0

Blender 5.3 modular add-on scaffold.

Install the ZIP via Edit > Preferences > Add-ons > Install from Disk, enable it,
then open View3D > Sidebar > Rigify-Mixamo.

Included:
- Shape-key operator ported from the supplied ShapeKeyCopy.py.
- Face copy operator: retains the ORG-face descendant subtree and constraint/
  driver-referenced bones with their ancestors.
- Refuses to overwrite an existing face-rig-copy.
- Does not join, move, or parent rigs.

Validation:
Not executed inside Blender 5.3 here. Dependency discovery is an initial
implementation and is not yet certified as complete Rigify dependency closure.
Test in a saved project copy before production use.
