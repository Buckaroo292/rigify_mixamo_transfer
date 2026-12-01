# Rigify-Mixamo-Transfer v0.2.4

Blender 5.3 Add-on zur Übertragung von Shape Keys, Face-Rig-Daten und Face-Weights.

## Änderung in 0.2.4 – Pose-/Rest-Offset beim Join

Die manuelle Face-Ausrichtung erfolgt am aktuell geformten Mixamo-Mesh. Beim Join
wird deshalb die Differenz zwischen der ausgewerteten Pose-Position des
`mixamorig:Head` und seiner Restposition berechnet.

Diese Translation wird vor dem Join auf `face-rig-copy` angewendet. Das bildet
den manuellen Empty-Ablauf nach:
- Empty 1 sitzt am Face-Root.
- Empty 2 sitzt zunächst am posed Head.
- Empty 1 wird mit Keep Offset an Empty 2 geparentet.
- Empty 2 wird zur Restposition des Head verschoben.
- Die daraus resultierende Verschiebung wird auf das Face-Rig übertragen.

Danach wird `face-rig-copy` als Slave zuerst und das Mixamo-Rig als aktiver
Master zuletzt selektiert und mit Ctrl+J verbunden. Abschließend wird
`ORG-face` im Edit Mode an `mixamorig:Head` geparentet.

Es wird ausschließlich die Pose-zu-Rest-Translation übertragen; keine
automatische Neuausrichtung der Face-Bones oder der Augen-Steuerung.


## Änderung in 0.2.5 – Eyes-Bone Parent

Zusätzlich zu `ORG-face` wird der Bone `eyes` nach dem Join direkt an
`mixamorig:Head` geparentet. Beide Parent-Verbindungen werden im Edit Mode
gesetzt und behalten ihre nicht-verbundene Bone-Verbindung (`use_connect=False`).
Der Pose-zu-Rest-Offset und die Join-Reihenfolge aus v0.2.4 bleiben unverändert.
