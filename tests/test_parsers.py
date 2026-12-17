import pytest
from builders import build_bsp, build_mdl, build_spr, build_wav

from goldsrc_inspector.bsp import parse_bsp
from goldsrc_inspector.budget import Budget
from goldsrc_inspector.cli import main
from goldsrc_inspector.errors import FormatError
from goldsrc_inspector.mdl import parse_mdl
from goldsrc_inspector.sma import scan_sma
from goldsrc_inspector.spr import parse_spr
from goldsrc_inspector.wav import parse_wav


def test_mdl_roundtrip():
    data = build_mdl(
        textures=(("a.bmp", 128, 64), ("b.bmp", 32, 32)),
        seqs=(("idle", 30.0, 1, 60, ()), ("attack", 20.0, 0, 20, [(3, 5004, "zombie/hit.wav 1")])),
    )
    m = parse_mdl(data)
    assert [t.name for t in m.textures] == ["a.bmp", "b.bmp"]
    assert m.max_texture_side == 128
    assert m.sequences[0].looping and m.sequences[0].duration == 2.0
    assert not m.sequences[1].looping and m.sequences[1].duration == 1.0
    assert m.sounds == ["zombie/hit.wav"]
    assert not m.needs_t_file


def test_mdl_without_textures_needs_t_file():
    assert parse_mdl(build_mdl(textures=())).needs_t_file


@pytest.mark.parametrize("data", [b"", b"IDST" + b"\0" * 300, b"IDSQ" + b"\0" * 300, b"XXXX" * 100])
def test_mdl_rejects_garbage(data):
    with pytest.raises(FormatError):
        parse_mdl(data)


def test_mdl_truncated_table_rejected():
    with pytest.raises(FormatError):
        parse_mdl(build_mdl()[:260])


def test_spr():
    s = parse_spr(build_spr(32, 16, 4))
    assert (s.width, s.height, s.frames) == (32, 16, 4)
    with pytest.raises(FormatError):
        parse_spr(b"IDSP" + b"\0" * 60)


def test_wav_warnings():
    ok = parse_wav(build_wav(22050, 16, 1, 0.5))
    assert ok.duration == pytest.approx(0.5) and not ok.warnings
    bad = parse_wav(build_wav(48000, 24, 2, 0.1))
    assert len(bad.warnings) == 2
    with pytest.raises(FormatError):
        parse_wav(b"RIFFxxxxWAVE")


def test_bsp_entities_and_models():
    ents = ('{ "classname" "worldspawn" }\n'
            '{ "classname" "ambient_generic" "message" "ambience\\wind.wav" }\n'
            '{ "classname" "cycler" "model" "models/props/box.mdl" }')
    b = parse_bsp(build_bsp(ents, brush_models=4))
    assert b.entity_count == 3 and b.brush_models == 4 and b.textures == 5
    assert b.assets(".wav") == ["ambience/wind.wav"]
    assert b.assets(".mdl") == ["models/props/box.mdl"]
    with pytest.raises(FormatError):
        parse_bsp(b"\x1d\0\0\0" + b"\0" * 200)


def test_sma_scan_ignores_comments():
    src = '''
    // precache_sound("commented.wav")
    /* precache_model("block.mdl") */
    public plugin_precache() {
        precache_sound("zp/a.wav");
        precache_model("models/zp/b.mdl");
        precache_generic("sound/zp/c.mp3");
    }
    new g[] = "sprites/x.spr";
    '''
    a = scan_sma(src)
    assert a.sounds == {"zp/a.wav"} and a.models == {"models/zp/b.mdl"}
    assert a.generic == {"sound/zp/c.mp3"} and "sprites/x.spr" in a.literals


def test_budget_over_limit():
    b = Budget()
    b.sounds = {f"s{i}.wav" for i in range(513)}
    assert b.over() == ["sounds"]
    b2 = Budget()
    b2.models = {"a.mdl"}
    b2.brush_models = 10
    assert b2.usage()["models"][0] == 12 and not b2.over()


def test_cli_end_to_end(tmp_path, capsys):
    (tmp_path / "m.mdl").write_bytes(build_mdl())
    (tmp_path / "p.sma").write_text('public plugin_precache() { precache_sound("a.wav"); }')
    assert main(["mdl", str(tmp_path / "m.mdl")]) == 0
    assert "idle" in capsys.readouterr().out
    assert main(["budget", "--sma", str(tmp_path), "--json"]) == 0
    assert '"sounds"' in capsys.readouterr().out
    assert main(["mdl", str(tmp_path / "p.sma")]) == 2
