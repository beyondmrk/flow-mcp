"""STATIC fake of Flow's new "agent bar" UI (as seen on a new-UI account):
the bar opens in agent mode (button.agent-settings-button); typing "/" lists .direct-command-option items;
/animate shows the 'Remove command' chip, the Settings trigger and the Start chip; the settings panel is a
.cdk-overlay-pane that quotes "will use N credits"; a picker-row click puts the image straight into the Start
slot and closes the picker. Never loads flow.google.com."""
import pytest

MODELS = {"Omni 1.2 Flash": 24, "Veo 3.1 - Lite": 5, "Omni 1.1 Flash": 12}


def new_flow(editor_text="", animate=True, assets=("start_a", "start_b"), price=None, shield=None,
             fire=True, row_mode="direct"):
    """shield: None | "close" (one Close button) | "none" (no control) | "two" (Close + Skip).
    row_mode: "direct" = a row click fills the Start slot and closes the picker (seen live)."""
    prices = dict(MODELS, **(price or {}))
    toggles = "".join(
        f'<button class="mat-button-toggle-button" data-g="{g}" aria-checked="{str(on).lower()}">{t}</button>'
        for g, t, on in (("aspect", "crop_16_9 16:9", True), ("aspect", "crop_9_16 9:16", False),
                         ("count", "x1", False), ("count", "x2", True),
                         ("dur", "4s", True), ("dur", "8s", False),
                         ("res", "360p", True), ("res", "720p", False)))
    models = "".join(f'<button role="menuitem" class="model-opt" data-label="{m}">volume_up{m}</button>' for m in prices)
    cmds = "".join(f'<div class="direct-command-option" data-c="{c}">{c} Direct generation · skips agent</div>'
                   for c in ("/image", "/video") + (("/animate",) if animate else ()))
    rows = "".join(f'<button role="option" class="asset-item">image<br>{a}.png<br>Image</button>' for a in assets)
    shield_html = {None: "",
                   "close": '<div class="walkthrough-click-shield" style="position:fixed;inset:0;z-index:9"></div>'
                            '<button aria-label="Close" id="wclose" style="position:fixed;z-index:10;top:0">x</button>',
                   "none": '<div class="walkthrough-click-shield" style="position:fixed;inset:0;z-index:9"></div>'
                           '<button id="wnext" style="position:fixed;z-index:10;top:0">Next</button>',
                   "two": '<div class="walkthrough-click-shield" style="position:fixed;inset:0;z-index:9"></div>'
                          '<button aria-label="Close" style="position:fixed;z-index:10;top:0">x</button>'
                          '<button style="position:fixed;z-index:10;top:40px">Skip</button>'}[shield]
    return f"""<!doctype html><html><body>
<div aria-label="Account details">acct</div>
<div class="cdk-overlay-container">{shield_html}
<div class="cdk-overlay-pane" id="panel" style="display:none">{toggles}
<button aria-label="Select model family" id="model" data-label="Veo 3.1 - Lite">🎬 Veo 3.1 - Lite<span>arrow_drop_down</span></button>
<div id="quote"></div></div>
<div role="menu" id="models" style="display:none">{models}</div>
<div id="cmds" style="display:none">{cmds}</div>
<div class="cdk-overlay-pane" id="picker" style="display:none">
<input aria-label="Search assets"><div role="listbox" aria-label="Asset list" id="rows">{rows}</div></div>
</div>
<button class="agent-settings-button" id="agent">spark Agent</button>
<flow-base-prompt-box>
<div class="ProseMirror" contenteditable="true">{editor_text}</div>
<button aria-label="Remove command" id="rm" style="display:none">animate close</button>
<button aria-label="Settings trigger" id="chip" style="display:none"></button>
<span id="slot"><button class="empty-chip" id="start" style="display:none">Start</button></span>
{'<button aria-label="Start generation">arrow_forward</button>' if fire else ''}
</flow-base-prompt-box>
<script>
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const PRICES = {repr(prices)};
const on = g => $(`[data-g="${{g}}"][aria-checked="true"]`).textContent;
function chip() {{ $('#chip').textContent = 'Video · ' + on('res') + ' · ' + on('dur') + ' ' + on('aspect').split(' ')[0] + ' ' + on('count');
  $('#quote').textContent = 'This generation will use ' + PRICES[$('#model').dataset.label] + ' credits'; }}
chip();
$('#chip').onclick = () => {{ const p = $('#panel'); p.style.display = p.style.display === 'none' ? 'block' : 'none'; }};
$$('.mat-button-toggle-button').forEach(b => b.onclick = () => {{
  $$(`[data-g="${{b.dataset.g}}"]`).forEach(x => x.setAttribute('aria-checked', 'false'));
  b.setAttribute('aria-checked', 'true'); chip(); }});
$('#model').onclick = () => $('#models').style.display = 'block';
$$('.model-opt').forEach(o => o.onclick = () => {{ $('#model').dataset.label = o.dataset.label;
  $('#model').innerHTML = '🎬 ' + o.dataset.label + '<span>arrow_drop_down</span>'; $('#models').style.display = 'none'; chip(); }});
const ed = $('.ProseMirror');
ed.addEventListener('input', () => {{ window.typed = ed.textContent;
  if (ed.textContent.endsWith('/')) $('#cmds').style.display = 'block'; }});
$$('.direct-command-option').forEach(o => o.onclick = () => {{ window.cmd = o.dataset.c;
  ed.textContent = ''; $('#cmds').style.display = 'none';
  if (o.dataset.c === '/animate') {{ $('#agent').style.display = 'none';
    ['#rm', '#chip', '#start'].forEach(s => $(s).style.display = ''); }} }});
$('#start').onclick = () => $('#picker').style.display = 'block';
$('[aria-label="Search assets"]').oninput = e => $$('.asset-item').forEach(r =>
  r.style.display = r.textContent.includes(e.target.value) ? '' : 'none');
$$('.asset-item').forEach(r => r.onclick = () => {{ window.rowClicks = (window.rowClicks || 0) + 1;
  if ('{row_mode}' !== 'direct') return;
  $('#slot').innerHTML = '<button aria-label="Image ingredient"><img class="chip-image" src="data:,"></button>';
  $('#picker').remove(); }});
document.addEventListener('keydown', e => {{ if (e.key === 'Escape') {{
  if ($('#models').style.display !== 'none') $('#models').style.display = 'none';
  else if ($('#panel').style.display !== 'none') $('#panel').style.display = 'none';
  else $('#picker').style.display = 'none'; }} }});
const w = $('#wclose'); if (w) w.onclick = () => {{ window.shieldClosed = 1; $('.walkthrough-click-shield').remove(); w.remove(); }};
const f = $('[aria-label="Start generation"]');
if (f) f.onclick = () => {{ window.fired = (window.fired || 0) + 1; ed.textContent = ''; }};
</script></body></html>"""


class FakeBrowser:
    def __init__(self, page): self._p = page
    def page(self): return self._p


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="msedge", headless=True)
        yield b
        b.close()


def make_page(browser, pages, cls, **kw):
    pg = browser.new_page(); pages.append(pg)
    pg.set_content(new_flow(**kw))
    fp = cls(FakeBrowser(pg)); fp.ui_timeout_ms = 3000
    return fp, pg
