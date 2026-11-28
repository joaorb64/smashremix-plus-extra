"""Preserve and statically inventory the supplied Godzilla/Dragonite/Trex archives.

This does not import, fit, export or qualify either model for the native game.
Use the separate shared heavy-resource workflow for Blender and build work.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import struct
import xml.etree.ElementTree as ET
from zipfile import ZipFile


NS = {"c": "http://www.collada.org/2005/11/COLLADASchema"}
SOURCE_INFO = {
    "Trex": {
        "archive_prefix": "2-",
        "game_from_user_filename": "Avatar Marketplace",
        "platform_from_user_filename": "Xbox 360",
        "kind_from_user_filename": "Mech Alpha T-Rex Rideable Prop",
    },
    "Godzilla": {
        "archive_prefix": "3-",
        "game_from_user_filename": "Godzilla Unleashed: Double Smash",
        "platform_from_user_filename": "DS / DSi",
        "kind_from_user_filename": "Playable Characters",
    },
    "Dragonite": {
        "archive_prefix": "4-",
        "game_from_user_filename": "Super Smash Bros. for Wii U",
        "platform_from_user_filename": "Wii U",
        "kind_from_user_filename": "Stage Elements",
    },
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tag(element: ET.Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def tokens(element: ET.Element | None) -> list[str]:
    return [] if element is None else (element.text or "").split()


def collada(path: Path) -> dict:
    root = ET.parse(path).getroot()
    asset = root.find("c:asset", NS)
    geometries = []
    for geometry in root.findall("c:library_geometries/c:geometry", NS):
        mesh = geometry.find("c:mesh", NS)
        sources = {}
        if mesh is None:
            continue
        for source in mesh.findall("c:source", NS):
            accessor = source.find("c:technique_common/c:accessor", NS)
            sources[source.get("id")] = {
                "count": int(accessor.get("count", "0")) if accessor is not None else None,
                "stride": int(accessor.get("stride", "1")) if accessor is not None else None,
                "params": [] if accessor is None else [p.attrib for p in accessor],
            }
        position_ids = [inp.get("source", "").lstrip("#")
                        for inp in mesh.findall("c:vertices/c:input", NS)
                        if inp.get("semantic") == "POSITION"]
        primitives = []
        for primitive in mesh:
            kind = tag(primitive)
            if kind not in {"triangles", "polylist", "polygons", "trifans", "tristrips", "lines", "linestrips"}:
                continue
            inputs = [inp.attrib for inp in primitive.findall("c:input", NS)]
            width = max((int(inp.get("offset", "0")) for inp in inputs), default=-1) + 1
            indices = [tokens(p) for p in primitive.findall("c:p", NS)]
            vcounts = [int(v) for v in tokens(primitive.find("c:vcount", NS))]
            if kind == "triangles":
                triangles = sum(len(p) // width // 3 for p in indices) if width else 0
            elif kind == "polylist":
                triangles = sum(max(0, v - 2) for v in vcounts)
            elif kind in {"polygons", "trifans", "tristrips"}:
                triangles = sum(max(0, len(p) // width - 2) for p in indices) if width else 0
            else:
                triangles = None
            primitives.append({"kind": kind, "declared_count": int(primitive.get("count", "0")),
                               "material": primitive.get("material"), "inputs": inputs,
                               "index_counts": [len(p) for p in indices], "vcounts": vcounts,
                               "fan_triangle_count": triangles})
        geometries.append({"id": geometry.get("id"), "name": geometry.get("name"),
                           "position_sources": {key: sources.get(key) for key in position_ids},
                           "sources": sources, "primitives": primitives,
                           "fan_triangle_count": sum(p["fan_triangle_count"] or 0 for p in primitives)})
    controllers = []
    for controller in root.findall("c:library_controllers/c:controller", NS):
        skin = controller.find("c:skin", NS)
        if skin is None:
            controllers.append({"id": controller.get("id"), "type": "non-skin"})
            continue
        arrays = {source.get("id"): {
            "names": tokens(source.find("c:Name_array", NS)) or tokens(source.find("c:IDREF_array", NS)),
            "floats": tokens(source.find("c:float_array", NS)),
        } for source in skin.findall("c:source", NS)}
        joints = skin.find("c:joints", NS)
        joint_input = None if joints is None else next((i for i in joints if i.get("semantic") == "JOINT"), None)
        names = [] if joint_input is None else arrays[joint_input.get("source", "").lstrip("#")]["names"]
        vertex_weights = skin.find("c:vertex_weights", NS)
        vcount = [] if vertex_weights is None else [int(x) for x in tokens(vertex_weights.find("c:vcount", NS))]
        controllers.append({"id": controller.get("id"), "type": "skin", "geometry": skin.get("source"),
                            "joint_names": names, "joint_count": len(names),
                            "vertex_weights_declared": None if vertex_weights is None else int(vertex_weights.get("count", "0")),
                            "actual_vertex_weight_rows": len(vcount),
                            "influence_count_histogram": dict(sorted(Counter(vcount).items())),
                            "weight_inputs": [] if vertex_weights is None else [i.attrib for i in vertex_weights.findall("c:input", NS)]})
    hierarchy = []

    def visit(node: ET.Element, parent: str | None):
        name = node.get("id") or node.get("sid") or node.get("name")
        hierarchy.append({"id": node.get("id"), "name": node.get("name"), "sid": node.get("sid"),
                          "type": node.get("type", "NODE"), "parent": parent,
                          "transforms": [{"kind": tag(t), "sid": t.get("sid"), "values": tokens(t)}
                                         for t in node if tag(t) in {"matrix", "translate", "rotate", "scale"}]})
        for child in node.findall("c:node", NS):
            visit(child, name)

    for scene in root.findall("c:library_visual_scenes/c:visual_scene", NS):
        for node in scene.findall("c:node", NS):
            visit(node, None)
    animations = []
    for animation in root.findall(".//c:animation", NS):
        channels = [c.attrib for c in animation.findall("c:channel", NS)]
        if not channels:
            continue
        time_sources = []
        sources = {s.get("id"): s for s in animation.findall("c:source", NS)}
        for inp in animation.findall("c:sampler/c:input", NS):
            if inp.get("semantic") == "INPUT":
                s = sources.get(inp.get("source", "").lstrip("#"))
                values = [] if s is None else [float(x) for x in tokens(s.find("c:float_array", NS))]
                time_sources.append({"count": len(values), "min": min(values) if values else None,
                                     "max": max(values) if values else None, "unique_count": len(set(values))})
        animations.append({"id": animation.get("id"), "channels": channels, "time_sources": time_sources})
    images = [{"id": i.get("id"), "path": i.findtext("c:init_from", default="", namespaces=NS)}
              for i in root.findall("c:library_images/c:image", NS)]
    for image in images:
        image["relative_file_exists"] = (path.parent / image["path"]).is_file()
    unit = None if asset is None else asset.find("c:unit", NS)
    return {"collada_version": root.get("version"),
            "asset": {"up_axis": None if asset is None else asset.findtext("c:up_axis", namespaces=NS),
                      "unit": None if unit is None else unit.attrib,
                      "authors": [] if asset is None else [a.text or "" for a in asset.findall("c:contributor/c:author", NS)],
                      "authoring_tools": [] if asset is None else [a.text or "" for a in asset.findall("c:contributor/c:authoring_tool", NS)]},
            "geometries": geometries, "total_fan_triangles": sum(g["fan_triangle_count"] for g in geometries),
            "controllers": controllers, "scene_nodes": hierarchy,
            "scene_joint_node_count": sum(n["type"] == "JOINT" for n in hierarchy),
            "animations": animations, "animation_channel_count": sum(len(a["channels"]) for a in animations),
            "images": images,
            "materials": [{"id": m.get("id"), "name": m.get("name"),
                           "effect": next((e.get("url") for e in m), None)}
                          for m in root.findall("c:library_materials/c:material", NS)],
            "diffuse_texture_bindings": [t.attrib for t in root.findall(".//c:diffuse/c:texture", NS)],
            "scene_instance_urls": [s.get("url") for s in root.findall("c:scene/c:instance_visual_scene", NS)]}


def obj_info(path: Path) -> dict:
    counts = Counter()
    materials, material_libraries = set(), []
    triangles = 0
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        parts = line.split()
        if not parts:
            continue
        kind = parts[0]
        counts[kind] += 1
        if kind == "f":
            triangles += max(0, len(parts) - 3)
        elif kind == "usemtl":
            materials.add(" ".join(parts[1:]))
        elif kind == "mtllib":
            material_libraries.append(" ".join(parts[1:]))
    return {"counts": dict(counts), "fan_triangles": triangles,
            "materials": sorted(materials), "material_libraries": material_libraries}


def smd_info(path: Path) -> dict:
    section = None
    nodes, times, material_names = [], [], set()
    triangle_lines = 0
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line in {"nodes", "skeleton", "triangles"}:
            section = line
        elif line == "end":
            section = None
        elif section == "nodes":
            m = re.fullmatch(r'(\d+)\s+"(.*)"\s+(-?\d+)', line)
            if m:
                nodes.append({"id": int(m[1]), "name": m[2], "parent": int(m[3])})
        elif section == "skeleton" and line.startswith("time "):
            times.append(int(line.split()[1]))
        elif section == "triangles" and line:
            if triangle_lines % 4 == 0:
                material_names.add(line)
            triangle_lines += 1
    return {"nodes": nodes, "node_count": len(nodes), "time_samples": times,
            "triangle_count": triangle_lines // 4, "materials": sorted(material_names)}


def preserve(path: Path, data: bytes):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Refusing to overwrite different evidence: {path}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def inspect(source_dir: Path, output_root: Path, character: str) -> dict:
    info = SOURCE_INFO[character]
    matches = list(source_dir.glob(info["archive_prefix"] + "*.zip"))
    if len(matches) != 1:
        raise ValueError(f"Expected one supplied {character} archive, found {len(matches)}")
    source = matches[0]
    data = source.read_bytes()
    out = output_root / character
    preserve(out / "original" / source.name, data)
    members = []
    with ZipFile(source) as archive:
        # Preserve every member first so relative texture checks are meaningful
        # even when the archive lists its DAE ahead of its images.
        for member in archive.infolist():
            relative = PurePosixPath(member.filename.replace("\\", "/"))
            if relative.is_absolute() or ".." in relative.parts or any(":" in p for p in relative.parts):
                raise ValueError(f"Unsafe member path: {member.filename}")
            if member.is_dir():
                continue
            contents = archive.read(member)
            target = out / "extracted" / Path(*relative.parts)
            preserve(target, contents)
        for member in archive.infolist():
            if member.is_dir():
                continue
            contents = archive.read(member)
            relative = PurePosixPath(member.filename.replace("\\", "/"))
            target = out / "extracted" / Path(*relative.parts)
            record = {"path": member.filename, "bytes": len(contents), "sha256": sha(contents)}
            suffix = target.suffix.lower()
            if suffix == ".dae":
                record["collada"] = collada(target)
            elif suffix == ".obj":
                record["obj"] = obj_info(target)
            elif suffix == ".smd":
                record["smd"] = smd_info(target)
            elif suffix == ".png":
                if contents[:8] != b"\x89PNG\r\n\x1a\n":
                    raise ValueError(f"Not a PNG: {target}")
                record["image"] = {"format": "PNG", "size": list(struct.unpack(">II", contents[16:24])),
                                   "bit_depth": contents[24], "color_type": contents[25]}
            elif suffix in {".txt", ".mtl"}:
                record["text"] = contents.decode("utf-8-sig")
            members.append(record)
    result = {"character": character, "provenance": info,
              "source": str(source.resolve()), "archive_name": source.name,
              "archive_bytes": len(data), "archive_sha256": sha(data),
              "ripper_or_uploader": None,
              "credit_status": "No credit/readme file supplied; do not infer a ripper from model authoring-tool metadata.",
              "inspection": "Static file inventory only; no Blender import/native fit/build/live result.",
              "helper_sha256": sha(Path(__file__).read_bytes()), "members": members}
    out.mkdir(parents=True, exist_ok=True)
    (out / "inventory.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    return result


def godzilla_preview(output_root: Path) -> dict:
    """Bake the exact supplied static DAE scene to an OBJ for source viewing.

    No pose is invented. The file's joint matrices, inverse bind matrices,
    weights and bind-shape matrix are evaluated, retaining source UV corners.
    This narrow converter refuses any unexpected hierarchy/skin contract.
    """
    import numpy as np

    source = output_root / "Godzilla/extracted/Godzilla/Godzilla.dae"
    source_hash = sha(source.read_bytes())
    if source_hash != "8e42dd6db213df294277944054cf264b0f4e0fd68b8418a31831793fff46ae8a":
        raise ValueError("Preview converter accepts only the exact supplied Godzilla DAE")
    root = ET.parse(source).getroot()
    geometries = root.findall("c:library_geometries/c:geometry", NS)
    skins = root.findall("c:library_controllers/c:controller/c:skin", NS)
    if len(geometries) != 1 or len(skins) != 1:
        raise ValueError("This preview requires exactly the supplied Godzilla single geometry and skin")
    geometry, skin = geometries[0], skins[0]
    if skin.get("source") != "#" + geometry.get("id", ""):
        raise ValueError("Skin/geometry mismatch")
    mesh = geometry.find("c:mesh", NS)
    if mesh is None:
        raise ValueError("Missing actual source mesh")

    def source_arrays(parent):
        values = {}
        for s in parent.findall("c:source", NS):
            acc = s.find("c:technique_common/c:accessor", NS)
            stride = int(acc.get("stride", "1"))
            floats = s.find("c:float_array", NS)
            values[s.get("id")] = (np.array([float(v) for v in tokens(floats)]).reshape((-1, stride))
                                        if floats is not None else tokens(s.find("c:Name_array", NS)))
        return values

    mesh_arrays, skin_arrays = source_arrays(mesh), source_arrays(skin)
    world_by_sid, scene_nodes, controller_nodes = {}, [], []
    visual_scenes = root.findall("c:library_visual_scenes/c:visual_scene", NS)
    reference = root.find("c:scene/c:instance_visual_scene", NS)
    selected = [s for s in visual_scenes if reference is not None and "#" + s.get("id", "") == reference.get("url")]
    if len(selected) != 1:
        raise ValueError("Unambiguous actual visual scene is required")

    def visit(node, parent_world):
        transform = np.eye(4)
        for child in node:
            if tag(child) in {"translate", "rotate", "scale", "lookat", "skew"}:
                raise ValueError("Unexpected transform type; no inferred transform conversion")
            if tag(child) == "matrix":
                # The supplied file writes translation in elements 3/7/11;
                # source inverse-bind multiplication is verified below.
                transform = transform @ np.array([float(v) for v in tokens(child)]).reshape((4, 4))
        world = parent_world @ transform
        name = node.get("sid") or node.get("name") or node.get("id")
        if name in world_by_sid:
            raise ValueError("Duplicate source node identifier")
        world_by_sid[name] = world
        scene_nodes.append({"id": node.get("id"), "name": node.get("name"), "sid": node.get("sid"),
                            "local_matrix": transform.tolist(), "world_matrix": world.tolist()})
        for instance in node.findall("c:instance_controller", NS):
            controller_nodes.append((instance, world))
        for child in node.findall("c:node", NS):
            visit(child, world)

    for node in selected[0].findall("c:node", NS):
        visit(node, np.eye(4))
    if len(controller_nodes) != 1 or not np.allclose(controller_nodes[0][1], np.eye(4), atol=1e-12):
        raise ValueError("Converter is scoped to this source's identity controller instance")
    joints = skin.find("c:joints", NS)
    sources = {inp.get("semantic"): inp.get("source", "").lstrip("#") for inp in joints}
    joint_names = skin_arrays[sources["JOINT"]]
    inverse_bind = skin_arrays[sources["INV_BIND_MATRIX"]].reshape((-1, 4, 4))
    bind_shape = np.array([float(v) for v in tokens(skin.find("c:bind_shape_matrix", NS))]).reshape((4, 4))
    joint_world = np.array([world_by_sid[name] for name in joint_names])
    joint_transforms = joint_world @ inverse_bind @ bind_shape
    identity_residual = float(np.max(np.abs(joint_world @ inverse_bind - np.eye(4))))
    if identity_residual > 0.001:
        raise ValueError(f"Source bind consistency is not established: {identity_residual}")
    vw = skin.find("c:vertex_weights", NS)
    inputs = {i.get("semantic"): i for i in vw.findall("c:input", NS)}
    width = max(int(i.get("offset", "0")) for i in inputs.values()) + 1
    vcounts = [int(v) for v in tokens(vw.find("c:vcount", NS))]
    values = np.array([int(v) for v in tokens(vw.find("c:v", NS))]).reshape((-1, width))
    if set(vcounts) != {1}:
        raise ValueError("This source must retain its actual single joint influence per vertex")
    weights = skin_arrays[inputs["WEIGHT"].get("source", "").lstrip("#")].ravel()
    joint_indices = values[:, int(inputs["JOINT"].get("offset", "0"))]
    weight_values = weights[values[:, int(inputs["WEIGHT"].get("offset", "0"))]]
    if not np.array_equal(weight_values, np.ones(len(vcounts))):
        raise ValueError("Expected actual source unit skin weights")
    transforms = joint_transforms[joint_indices]
    vertex_source = next(i.get("source", "").lstrip("#")
                         for i in mesh.findall("c:vertices/c:input", NS) if i.get("semantic") == "POSITION")
    positions = mesh_arrays[vertex_source]
    if len(positions) != len(vcounts):
        raise ValueError("Vertex/skin row count mismatch")
    points = np.column_stack((positions, np.ones(len(positions))))
    posed = np.einsum("nij,nj->ni", transforms, points)[:, :3]
    primitives = [p for p in mesh if tag(p) in {"triangles", "polylist", "polygons"}]
    if len(primitives) != 1 or tag(primitives[0]) != "triangles":
        raise ValueError("Expected exact supplied triangle topology")
    primitive = primitives[0]
    primitive_inputs = {i.get("semantic"): i for i in primitive.findall("c:input", NS)}
    corner_width = max(int(i.get("offset", "0")) for i in primitive_inputs.values()) + 1
    corners = np.array([int(v) for v in tokens(primitive.find("c:p", NS))]).reshape((-1, corner_width))
    vi = corners[:, int(primitive_inputs["VERTEX"].get("offset", "0"))]
    ti = corners[:, int(primitive_inputs["TEXCOORD"].get("offset", "0"))]
    ni = corners[:, int(primitive_inputs["NORMAL"].get("offset", "0"))]
    uvs = mesh_arrays[primitive_inputs["TEXCOORD"].get("source", "").lstrip("#")]
    normals = mesh_arrays[primitive_inputs["NORMAL"].get("source", "").lstrip("#")][ni]
    normal_transforms = np.linalg.inv(transforms[vi, :3, :3]).transpose((0, 2, 1))
    posed_normals = np.einsum("nij,nj->ni", normal_transforms, normals)
    posed_normals /= np.linalg.norm(posed_normals, axis=1)[:, None]
    colors = None
    if "COLOR" in primitive_inputs:
        colors = mesh_arrays[primitive_inputs["COLOR"].get("source", "").lstrip("#")]
        if not np.array_equal(colors, np.ones_like(colors)):
            raise ValueError("Nonwhite source colors require explicit preservation")
    out = output_root / "Godzilla/static-source-preview"
    out.mkdir(exist_ok=True)
    lines = ["# Actual supplied Godzilla static scene; source Z_UP, no fit or rescale", "mtllib Godzilla.mtl", "o Godzilla"]
    lines += ["v " + " ".join(format(v, ".17g") for v in p) for p in posed]
    lines += ["vt " + " ".join(format(v, ".17g") for v in uv[:2]) for uv in uvs]
    lines += ["vn " + " ".join(format(v, ".17g") for v in n) for n in posed_normals]
    lines += ["usemtl GodzillaSourceTexture"]
    for first in range(0, len(corners), 3):
        lines.append("f " + " ".join(f"{vi[c] + 1}/{ti[c] + 1}/{c + 1}" for c in range(first, first + 3)))
    preserve(out / "Godzilla.obj", ("\n".join(lines) + "\n").encode("utf-8"))
    preserve(out / "Godzilla.mtl", b"newmtl GodzillaSourceTexture\nKd 1 1 1\nKa 0 0 0\nKs 0 0 0\nd 1\nillum 1\nmap_Kd ../extracted/Godzilla/godzilla_64.png\n")
    record = {"source_sha256": source_hash, "helper_sha256": sha(Path(__file__).read_bytes()),
              "purpose": "Actual static source-scene view only; no native rig, fit, scale, or animation claims.",
              "formula": "world_joint @ inverse_bind @ bind_shape @ source_position; weights are all one, controller world is identity",
              "matrix_text_layout": "4 rows, translation in text elements 3/7/11; verified against source inverse binds",
              "joint_world_inverse_bind_max_identity_residual": identity_residual,
              "max_saved_skin_position_delta_from_raw_source": float(np.max(np.abs(posed - positions))),
              "bind_shape_matrix": bind_shape.tolist(), "scene_nodes": scene_nodes,
              "joint_names": joint_names, "inverse_bind_matrices": inverse_bind.tolist(),
              "joint_skin_matrices": joint_transforms.tolist(), "controller_world_matrix": controller_nodes[0][1].tolist(),
              "unit": root.find("c:asset/c:unit", NS).attrib,
              "up_axis": root.findtext("c:asset/c:up_axis", namespaces=NS),
              "position_count": len(posed), "triangle_count": len(corners) // 3,
              "uv_count": len(uvs), "corner_normal_count": len(posed_normals),
              "source_vertex_colors_all_white": colors is not None,
              "uvs_reindexed_only": True, "original_archive_or_model_modified": False,
              "obj_sha256": sha((out / "Godzilla.obj").read_bytes()),
              "mtl_sha256": sha((out / "Godzilla.mtl").read_bytes())}
    (out / "conversion.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", required=True, type=Path)
    parser.add_argument("--output-root", required=True, type=Path)
    parser.add_argument("--character", choices=tuple(SOURCE_INFO), action="append")
    parser.add_argument("--godzilla-preview", action="store_true")
    args = parser.parse_args()
    for character in args.character or SOURCE_INFO:
        record = inspect(args.source_dir, args.output_root, character)
        print(json.dumps({"character": character, "archive_sha256": record["archive_sha256"],
                          "members": len(record["members"]), "inventory": str(args.output_root / character / "inventory.json")}))
    if args.godzilla_preview:
        result = godzilla_preview(args.output_root)
        print(json.dumps({"godzilla_preview_triangles": result["triangle_count"],
                          "bind_identity_residual": result["joint_world_inverse_bind_max_identity_residual"],
                          "saved_skin_delta": result["max_saved_skin_position_delta_from_raw_source"]}))


if __name__ == "__main__":
    main()
