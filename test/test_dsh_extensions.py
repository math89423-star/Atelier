import importlib.util
import io
import json
import os
import tempfile
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SPEC = importlib.util.spec_from_file_location(
    "_atelier_dsh_extensions_test",
    os.path.join(REPO, "backend", "app", "services", "dsh_extensions.py"),
)
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
DshExtensions = _MOD.DshExtensions
ExtensionError = _MOD.ExtensionError


def _write_skill(root, domain, name, description="test skill"):
    d = root / domain / name
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(
        "---\nname: %s\ndescription: %s\n---\n\n# %s\n" % (name, description, name),
        encoding="utf-8",
    )
    return d


def _zip_skill(name, description="imported skill"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "%s/SKILL.md" % name,
            "---\nname: %s\ndescription: %s\n---\n\n# %s\n" % (name, description, name),
        )
    return buf.getvalue()


def test_overlay_and_toggle(tmp_path):
    skills = tmp_path / "skills"
    _write_skill(skills, "story", "story-one")
    _write_skill(skills, "image", "image-one")
    home = tmp_path / "dsh-home"
    ext = DshExtensions(dsh_home=home, skills_root=skills)

    data = ext.list_skills()
    assert data["count"] == 2
    assert all(x["enabled"] for x in data["skills"] if x["name"] in {"story-one", "image-one"})
    assert (home / "dsh-skills.patch.yml").is_file()
    patch = (home / "dsh-skills.patch.yml").read_text(encoding="utf-8")
    assert "includeDefaultRoots: false" in patch
    assert "skills-enabled/story" in patch
    assert (home / "skills-enabled" / "story" / "story-one").is_symlink()

    ext.set_skill_enabled("story-one", False)
    data = ext.list_skills()
    row = next(x for x in data["skills"] if x["name"] == "story-one")
    assert row["enabled"] is False
    assert not (home / "skills-enabled" / "story" / "story-one").exists()
    state = json.loads((home / "atelier-extensions.json").read_text(encoding="utf-8"))
    assert "story-one" in state["disabled_skills"]

    ext.set_skill_enabled("story-one", True)
    assert (home / "skills-enabled" / "story" / "story-one").is_symlink()


def test_import_and_remove(tmp_path):
    skills = tmp_path / "skills"
    _write_skill(skills, "story", "builtin-one")
    home = tmp_path / "dsh-home"
    ext = DshExtensions(dsh_home=home, skills_root=skills)

    item = ext.install_skill_zip(_zip_skill("ui-imported"))
    assert item["name"] == "ui-imported"
    assert item["source"] == "imported"
    assert (home / "skills-imported" / "imported" / "ui-imported" / "SKILL.md").is_file()
    assert (home / "skills-enabled" / "imported" / "ui-imported").is_symlink()
    assert ext.list_skills()["count"] == 2

    ext.remove_skill("ui-imported")
    assert ext.list_skills()["count"] == 1
    assert not (home / "skills-imported" / "imported" / "ui-imported").exists()
    assert not (home / "skills-enabled" / "imported" / "ui-imported").exists()


def test_import_guards(tmp_path):
    skills = tmp_path / "skills"
    _write_skill(skills, "story", "builtin-one")
    home = tmp_path / "dsh-home"
    ext = DshExtensions(dsh_home=home, skills_root=skills)

    try:
        ext.remove_skill("builtin-one")
    except ExtensionError as e:
        assert e.code == "builtin"
    else:
        raise AssertionError("builtin removal must be refused")

    try:
        ext.install_skill_zip(_zip_skill("builtin-one"))
    except ExtensionError as e:
        assert e.code == "exists-builtin"
    else:
        raise AssertionError("duplicate builtin import must be refused")

    bad = io.BytesIO()
    with zipfile.ZipFile(bad, "w") as zf:
        zf.writestr("../escape/SKILL.md", "---\nname: escape\ndescription: x\n---\n")
    try:
        ext.install_skill_zip(bad.getvalue())
    except ExtensionError as e:
        assert e.code == "unsafe-zip"
    else:
        raise AssertionError("path traversal must be refused")
