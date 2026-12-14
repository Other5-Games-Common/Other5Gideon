# Other5Gideon

The Paragon Gideon as an Other5 character, for any Creation that wants him: his mesh, materials, IK Rig and
retargeter (`Rigs/`) and portrait (`Icons/`). It needs Other5Characters (the mannequin, and the `IK_LyraMannequin` rig
every hero is retargeted from).

## What's real here, and what's a stand-in
Paragon: Gideon is free on Fab, but Epic's licence doesn't let anyone share its source files, so in git his art is
**stand-ins** at the same paths, listed in `StandIns.json`. Other5's own work (the rigs and portrait) is real. To get the
real look, use **Tools > Other5 Setup** in the Other5 Creator: it walks you through adding Paragon: Gideon to your own
Fab library and puts the real art in place.

## Using him
On your player character's **Other5CharacterSkins** component, add a skin with Retargeted Mesh
`Characters/Heroes/Gideon/Meshes/Gideon` and Retargeter `Rigs/RTG_Mannequin_Gideon`. He's the worked example in
[Adding a character](https://other5.xyz/Creators/AddingACharacter). Pak label: `PAL_Gideon`, chunk 1102.
