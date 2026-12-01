# Rigify-Mixamo-Transfer

## v0.2.0

### Aufgabe 2
- Bewährte ORG-face-Nachfahren-Auswahl bleibt bestehen.
- Alle Bones aus Face, Face (Primary), Face (Secondary) werden zusätzlich übernommen.
- DEF-nose.004 / DEF-chin.001 samt Stretch To Zielen bleiben erhalten.
- Nur Face, Face (Primary), Face (Secondary), ORG, DEF, MCH Collections bleiben.

### Aufgabe 3
- Neuer Operator verbindet face-rig-copy mit dem konfigurierten Mixamo-Rig (Default Armature).
- Interne Constraint- und Driver-Verweise werden vor dem Join auf das Mixamo-Rig umgestellt.
- ORG-face wird als Kind von mixamorig:Head gesetzt.

### Aufgabe 4
- Prüft identische Vertex-/Edge-/Polygon-Topologie und Reihenfolge der beiden Meshes.
- Ermittelt die Face-Deform-Bones aus der Face-Rig-Auswahl.
- Überträgt deren Vertex-Group-Gewichte per identischem Vertex-Index auf das Target-Mesh.
- Vorhandene Zielgruppen gleichen Namens werden ersetzt; andere Gruppen bleiben unberührt.

Alle Python-Dateien sind syntaktisch geprüft. Blender-Laufzeittest mit Antonia-Datei steht noch aus.
