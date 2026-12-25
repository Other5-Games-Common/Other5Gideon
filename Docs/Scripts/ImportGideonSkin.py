# Brings one of Gideon's Paragon skins into Other5Gideon as a package of its own (proof of concept, Dec 2026).
#
# Before running: copy the skin's folder from the Fab pack (ParagonGideon/Characters/Heroes/Gideon/Skins/<Skin>) and the
# pack files it needs that Other5Gideon doesn't have yet into Plugins/Other5Gideon/Content, at the same relative paths.
# Then run headless with a redirect from the pack's mount point, so every reference resolves to Other5Gideon:
#   UnrealEditor-Cmd.exe Other5.uproject -run=pythonscript -script="<this file>" -Other5Skin=Mephisto
#     -ini:Engine:[CoreRedirects]:+PackageRedirects=(OldName="/Game/ParagonGideon/",NewName="/Other5Gideon/",MatchSubstring=true)
# (on the command line only: never in DefaultEngine.ini, see CLAUDE.md).
#
# What it does:
#  1. Loads and resaves every package it was given, which writes the Other5Gideon paths into them.
#  2. Moves the pack files the skin needs (outside its folder) into Skins/<Skin>/Deps, so the skin's folder holds
#     everything its own pak needs and nothing of the base character.
#  3. Makes PAL_Gideon_<Skin> in the skin's folder: its own chunk, a higher priority than PAL_Gideon, so the skin
#     cooks into a pak of its own.
import re
import sys

import unreal

PLUGIN = "/Other5Gideon"
CHUNKS = {"Mephisto": 1103, "Inquisitor": 1104, "Tough": 1105, "Undertow": 1106}


def arg(name, default=None):
    m = re.search(r"-%s=(\S+)" % name, " ".join(sys.argv) + " " + unreal.SystemLibrary.get_command_line())
    return m.group(1) if m else default


SKIN = arg("Other5Skin", "Mephisto")
SKIN_DIR = "%s/Characters/Heroes/Gideon/Skins/%s" % (PLUGIN, SKIN)
DEPS_DIR = SKIN_DIR + "/Deps"
registry = unreal.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous([PLUGIN], True)


def packages_under(path):
    return sorted({str(a.package_name) for a in registry.get_assets_by_path(path, recursive=True)})


# 1. Resave what was copied in: the skin's folder, and every package under the plugin that isn't saved with
#    Other5Gideon paths yet (the pack files copied next to the base character).
copied = arg("Other5SkinDeps", "")
deps = [d for d in copied.split(",") if d]
to_save = packages_under(SKIN_DIR) + ["%s/%s" % (PLUGIN, d) for d in deps]
saved = 0
for pkg in to_save:
    asset = unreal.EditorAssetLibrary.load_asset(pkg)
    if asset is None:
        unreal.log_warning("ImportGideonSkin: couldn't load %s" % pkg)
        continue
    unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False)
    saved += 1
unreal.log_warning("ImportGideonSkin: resaved %d of %d packages" % (saved, len(to_save)))

# 2. The pack files it needs go into the skin's folder.
tools = unreal.AssetToolsHelpers.get_asset_tools()
moves = []
for d in deps:
    asset = unreal.EditorAssetLibrary.load_asset("%s/%s" % (PLUGIN, d))
    if asset is None:
        continue
    folder, name = d.rsplit("/", 1)
    rel = folder.split("Characters/", 1)[-1]
    moves.append(unreal.AssetRenameData(asset, "%s/%s" % (DEPS_DIR, rel), name))
if moves:
    tools.rename_assets(moves)
    unreal.EditorAssetLibrary.save_directory(SKIN_DIR, only_if_is_dirty=True, recursive=True)
unreal.log_warning("ImportGideonSkin: moved %d pack files into %s" % (len(moves), DEPS_DIR))

# 3. Its own chunk.
label_path = "%s/PAL_Gideon_%s" % (SKIN_DIR, SKIN)
label = unreal.load_asset(label_path)
if label is None:
    base = unreal.load_asset(PLUGIN + "/PAL_Gideon")
    label = unreal.EditorAssetLibrary.duplicate_asset(PLUGIN + "/PAL_Gideon", label_path)
rules = label.get_editor_property("rules")
rules.set_editor_property("chunk_id", CHUNKS.get(SKIN, 1199))
rules.set_editor_property("priority", 10)
# Only what's in the skin's folder: recursively the label would also claim what the skin points at in the base character
# (its skeleton's preview mesh, the eye materials...), and the whole base character would be copied into the skin's pak.
rules.set_editor_property("apply_recursively", False)
label.set_editor_property("rules", rules)
label.set_editor_property("label_assets_in_my_directory", True)
label.set_editor_property("explicit_assets", [])
unreal.EditorAssetLibrary.save_loaded_asset(label, only_if_is_dirty=False)

base = unreal.load_asset(PLUGIN + "/PAL_Gideon")
brules = base.get_editor_property("rules")
unreal.log_warning("ImportGideonSkin: PAL_Gideon chunk %d priority %d in-my-directory %s; PAL_Gideon_%s chunk %d priority %d"
                   % (brules.get_editor_property("chunk_id"), brules.get_editor_property("priority"),
                      base.get_editor_property("label_assets_in_my_directory"), SKIN,
                      rules.get_editor_property("chunk_id"), rules.get_editor_property("priority")))

# 4. Matt's rule: a skin over 100 MB gets smaller textures. -Other5SkinMaxTexture=2048 caps every texture in the skin's
#    folder at that size (Maximum Texture Size; the source stays as it is). Check the cooked pak's size afterwards.
cap = int(arg("Other5SkinMaxTexture", "0"))
if cap:
    capped = 0
    for pkg in packages_under(SKIN_DIR):
        tex = unreal.EditorAssetLibrary.load_asset(pkg)
        if isinstance(tex, unreal.Texture2D):
            w, h = tex.blueprint_get_size_x(), tex.blueprint_get_size_y()
            if max(w, h) > cap:
                tex.set_editor_property("max_texture_size", cap)
                unreal.EditorAssetLibrary.save_loaded_asset(tex, only_if_is_dirty=False)
                capped += 1
                unreal.log_warning("ImportGideonSkin: %s %dx%d capped at %d" % (tex.get_name(), w, h, cap))
    unreal.log_warning("ImportGideonSkin: capped %d textures at %d" % (capped, cap))

mesh = unreal.load_asset("%s/Meshes/Gideon_%s" % (SKIN_DIR, SKIN))
if mesh:
    unreal.log_warning("ImportGideonSkin: mesh %s skeleton %s" % (mesh.get_path_name(), mesh.get_editor_property("skeleton").get_path_name()))
    for m in mesh.get_editor_property("materials"):
        mi = m.get_editor_property("material_interface")
        unreal.log_warning("ImportGideonSkin:   slot %s -> %s" % (m.get_editor_property("material_slot_name"), mi.get_path_name() if mi else "NONE"))
