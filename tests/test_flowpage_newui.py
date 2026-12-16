"""FlowPage on the new agent-bar UI (fake_newui), in a throwaway headless Edge. Offline: no Flow, no CDP port."""
import pytest

from flow_mcp import flowpage
from flow_mcp.flowpage import FlowPage
from flow_mcp.guards import FlowError

from .fake_newui import browser, make_page  # noqa: F401  (browser is a fixture)

pytestmark = pytest.mark.browser
CLIP = dict(mode="video", model="omni_flash_12", count=1, duration=8, video_mode="frames", aspect="9:16")


@pytest.fixture
def make(browser):  # noqa: F811
    pages = []
    yield lambda **kw: make_page(browser, pages, FlowPage, **kw)
    for p in pages:
        p.close()


@pytest.fixture
def quick_detect(monkeypatch):
    monkeypatch.setattr(flowpage, "DIRECT_DETECT_S", 1)


def test_default_ui_timeout_is_45s():
    assert FlowPage(object()).ui_timeout_ms == 45000


def test_video_settings_enter_animate_and_check_price_and_chip(make):
    fp, pg = make()
    fp.set_settings(**CLIP)
    assert pg.evaluate("window.cmd") == "/animate"
    assert not pg.locator(flowpage.AGENT_BAR).first.is_visible()
    chip = pg.locator(flowpage.SETTINGS_CHIP).first.inner_text()
    assert "x1" in chip and "9_16" in chip and "8s" in chip and "720p" in chip
    assert fp.mode == "frames" and fp._direct_on is True
    assert not pg.locator("#panel").is_visible()


def test_veo_lite_is_priced_5(make):
    fp, pg = make()
    fp.set_settings(**dict(CLIP, model="veo_lite"))
    assert "Veo 3.1 - Lite" in pg.locator("#model").inner_text()


def test_direct_is_idempotent_once_in_animate(make):
    fp, pg = make()
    p = fp._p()
    assert fp._direct(p) is True
    pg.evaluate("window.typed = 'untouched'")
    assert fp._direct(p) is True
    assert pg.evaluate("window.typed") == "untouched"  # no second "/" typed


def test_stills_on_the_agent_bar_are_refused_without_touching_it(make):
    fp, pg = make()
    with pytest.raises(FlowError) as e:
        fp.set_settings(mode="image", model="nano_banana_2", count=1)
    assert e.value.code == "UI_CHANGED" and "stills" in str(e.value)
    assert pg.evaluate("window.typed") is None and pg.locator(flowpage.AGENT_BAR).first.is_visible()


@pytest.mark.parametrize("over", [dict(count=2), dict(model="omni_flash"), dict(video_mode="ingredients")])
def test_only_one_priced_frames_clip(make, over):
    fp, pg = make()
    with pytest.raises(FlowError) as e:
        fp.set_settings(**dict(CLIP, **over))
    assert e.value.code == "SETTINGS_MISMATCH"


def test_a_wrong_price_quote_is_refused(make):
    fp, pg = make(price={"Omni 1.2 Flash": 48})
    with pytest.raises(FlowError) as e:
        fp.set_settings(**CLIP)
    assert e.value.code == "SETTINGS_MISMATCH" and "quotes 48" in str(e.value)


def test_agent_bar_with_text_is_not_touched(make):
    fp, pg = make(editor_text="make me a video")
    with pytest.raises(FlowError) as e:
        fp.set_settings(**CLIP)
    assert e.value.code == "UI_CHANGED" and pg.evaluate("window.typed") is None


def test_no_animate_command_is_ui_changed(make):
    fp, pg = make(animate=False)
    with pytest.raises(FlowError) as e:
        fp.set_settings(**CLIP)
    assert e.value.code == "UI_CHANGED" and "/animate" in str(e.value)


def test_fire_without_a_start_image_never_clicks(make):
    fp, pg = make()
    fp.set_settings(**CLIP)
    with pytest.raises(FlowError) as e:
        fp.fire()
    assert e.value.code == "UI_CHANGED" and pg.evaluate("window.fired") is None


def test_fire_on_the_agent_bar_never_clicks(make):
    fp, pg = make()
    with pytest.raises(FlowError) as e:
        fp.fire()
    assert e.value.code == "UI_CHANGED" and pg.evaluate("window.fired") is None


def test_prompt_box_wait_enters_animate_after_a_reload(make):
    fp, pg = make()
    fp.mode = "frames"
    fp._wait_prompt_box(fp._p())
    assert pg.evaluate("window.cmd") == "/animate"


def test_image_mode_prompt_box_wait_leaves_the_agent_bar_alone(make, quick_detect):
    fp, pg = make()
    fp.mode = "image"
    with pytest.raises(FlowError):
        fp._wait_prompt_box(fp._p())  # no Add-ingredients on the agent bar: fails closed
    assert pg.evaluate("window.typed") is None


def test_walkthrough_shield_with_one_close_control_is_dismissed(make):
    fp, pg = make(shield="close")
    fp.set_settings(**CLIP)
    assert pg.evaluate("window.shieldClosed") == 1


@pytest.mark.parametrize("shield", ["none", "two"])
def test_walkthrough_shield_without_one_clear_control_fails_closed(make, shield):
    fp, pg = make(shield=shield)
    with pytest.raises(FlowError) as e:
        fp.set_settings(**CLIP)
    assert e.value.code == "UI_CHANGED" and "walkthrough" in str(e.value)
    assert pg.evaluate("window.typed") is None and pg.locator(flowpage.WALKTHROUGH_SHIELD).count() == 1


def test_walkthrough_shield_blocks_fire(make):
    fp, pg = make()
    fp.set_settings(**CLIP)
    fp.attach("start_a")
    fp.type_prompt("she smiles")
    pg.evaluate("""document.querySelector('.cdk-overlay-container').insertAdjacentHTML('afterbegin',
        '<div class="walkthrough-click-shield" style="position:fixed;inset:0;z-index:9"></div>')""")
    with pytest.raises(FlowError) as e:
        fp.fire()
    assert e.value.code == "UI_CHANGED" and "walkthrough" in str(e.value) and pg.evaluate("window.fired") is None


def test_a_shield_that_clears_by_itself_is_waited_out(make):
    fp, pg = make()
    pg.evaluate("""document.querySelector('.cdk-overlay-container').insertAdjacentHTML('afterbegin',
        '<div class="walkthrough-click-shield" style="position:fixed;inset:0;z-index:9"></div>');
        setTimeout(() => document.querySelector('.walkthrough-click-shield').remove(), 800)""")
    fp.set_settings(**CLIP)
    assert pg.evaluate("window.cmd") == "/animate"


def test_a_still_after_animate_is_refused(make):
    fp, pg = make()
    fp.set_settings(**CLIP)
    with pytest.raises(FlowError) as e:
        fp.set_settings(mode="image", model="nano_banana_2", count=1)
    assert e.value.code == "UI_CHANGED" and "stills" in str(e.value)


def test_full_clip_on_the_agent_bar_fires_once(make):
    fp, pg = make()
    fp.set_settings(**CLIP)
    fp.attach("start_a")
    assert pg.locator(flowpage.PROMPT_BOX_IMG).count() == 1 and pg.evaluate("window.rowClicks") == 1
    fp.type_prompt("she smiles at the camera")
    fp.fire_ready()
    fp.fire()
    assert pg.evaluate("window.fired") == 1


def test_attach_on_the_agent_bar_with_no_slot_fill_is_ref_not_attached(make):
    fp, pg = make(row_mode="preview")
    fp.set_settings(**CLIP)
    fp.ui_timeout_ms = 800
    with pytest.raises(FlowError) as e:
        fp.attach("start_a")
    assert e.value.code == "REF_NOT_ATTACHED"
