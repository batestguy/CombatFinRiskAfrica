"""Build the two offline design studies from the existing payment demo."""
from base64 import b64encode
from pathlib import Path

root = Path(__file__).resolve().parents[1]
folder = root / "prototypes"
source = (root / "payment_review.html").read_text(encoding="utf-8")
style = (folder / "design.css").read_text(encoding="utf-8") + "\n" + (folder / "phase4.css").read_text(encoding="utf-8")
theme_markup = (folder / "themes.html").read_text(encoding="utf-8")
phase4_nav = (folder / "phase4_nav.html").read_text(encoding="utf-8")
phase4_panels = (folder / "phase4_panels.html").read_text(encoding="utf-8")
phase4_js = "<script>\n" + (folder / "phase4.js").read_text(encoding="utf-8") + "\n</script>"
photos = '<div class="photos">'
for city, country, label in [("Lagos", "Nigeria", "Project home"), ("Kampala", "Uganda", "Payment study")]:
    data = b64encode((folder / "assets" / f"{city}_skyline.jpg").read_bytes()).decode()
    photos += f'<figure><img alt="{city} skyline" src="data:image/jpeg;base64,{data}"><figcaption><span>{label}</span><b>{city}, {country}</b></figcaption></figure>'
photos += '</div>'
credits = """<dialog id="about"><div class="row"><h2>One Nigerian project, two research settings</h2><button onclick="this.closest('dialog').close()">Close</button></div>
<p>CombatFinRiskAfrica is a Nigerian project. The lending study uses SuperLender records of likely Nigerian origin. The payment study uses Xente data from Uganda. These fictional cases use Ugandan shillings. The city photographs give context and do not locate any payment.</p>""" + photos + """
<h3>Photograph credits</h3>
<p><a href="https://commons.wikimedia.org/wiki/File:Lagos_skyline.jpg">Lagos skyline</a> · Clara Sanchiz · <a href="https://creativecommons.org/licenses/by-sa/2.0/">CC BY-SA 2.0</a></p>
<p><a href="https://commons.wikimedia.org/wiki/File:Kampala_skyline.jpg">Kampala skyline</a> · Todd Huffman · <a href="https://creativecommons.org/licenses/by/2.0/">CC BY 2.0</a></p>
<small>Wikimedia Commons previews, framed to fit the screen. The Lagos photograph and its framing remain under CC BY-SA 2.0.</small></dialog>"""
logo = """<svg viewBox="0 0 42 36" aria-hidden="true"><path d="M3 29V13m10 16V5m10 24V17m10 12V8" stroke="#86e5ac" stroke-width="5"/><path d="m2 22 10-8 10 7L38 5" stroke="white" stroke-width="2.5" fill="none"/><circle cx="38" cy="5" r="3" fill="#ffc663"/></svg>"""
page = source[:source.index("<svg")] + logo + source[source.index("</svg>")+6:]
page = page.replace("</style>",style+"</style>")
page = page.replace('<!-- architecture button -->', '<button id="architectureOpen" aria-haspopup="dialog" aria-controls="architecture">System architecture</button>')
page = page.replace('<span id="mode">Offline preview</span>',"""<span id="mode">Offline preview</span><button class="ghost" onclick="document.getElementById('about').showModal()">Project &amp; photos</button>""")
# Keep the architecture self-contained for the offline ZIP and the service.
diagram = (root / "docs/system_architecture.html").read_text(encoding="utf-8")
diagram_style = diagram.split("<style>", 1)[1].split("</style>", 1)[0]
diagram_body = diagram.split("<body>", 1)[1].split("</body>", 1)[0]
viewer = (folder / "architecture.html").read_text(encoding="utf-8")
viewer = viewer.replace("MAP_STYLE", diagram_style.replace("body{", ":host{"))
viewer = viewer.replace("MAP_BODY", diagram_body)
page = page.replace("""<footer>""","""<footer><button onclick="document.getElementById('about').showModal()">Photo credits</button>""", 1)
page = page.replace('<dialog id="login">', viewer + credits + '<dialog id="login">')
page = page.replace('<h1>Payment review</h1>', '<div class="kicker">Uganda &nbsp; / &nbsp; Payment fraud study</div><h1>Payment review</h1>')
page = page.replace("Review the evidence and record your decision.", "Fictional payments in Ugandan shillings · Offline preview")
page = page.replace("""'<details><summary>Evidence""","""(d.hits.includes('VELOCITY')?'<p class="reason">The fifth earlier payment triggered a separate review rule. Raising the score threshold alone would still leave this case in the queue.</p>':'')+'<details><summary>Evidence""")
page = page.replace(
    '</div><div class="pad"><div class="row"><h3>\'+(closed(r)?"Decision recorded":"Review decision")',
    '</div><div class="pad decision-pad"><div class="row"><h3>\'+(closed(r)?"Decision recorded":"Review decision")',
    1,
)
page = page.replace('if(location.protocol===', 'if(document.body.dataset.service==="local"&&location.protocol===')
page = page.replace('<div role="status" id="message"></div>', '<div role="status" id="message"></div>\n' + phase4_nav, 1)
page = page.replace('<div class="layout">', '<div id="view-review" role="tabpanel" aria-labelledby="tab-review"><div class="layout">', 1)
page = page.replace('</aside>\n<section id="detail" class="panel" aria-label="Case review"></section></div>', '</aside>\n<section id="detail" class="panel" aria-label="Case review"></section></div></div>\n' + phase4_panels, 1)
page = page.replace(
    'if(!r){$("detail").innerHTML=\'<div class="empty">Select a case from the queue to begin.</div>\';return}',
    'if(!r){$("detail").innerHTML=\'<div class="empty">Select a case from the queue to begin.</div>\';window.p4AfterRender?.(null);return}',
    1,
)
page = page.replace(
    'if($("replay"))$("replay").onclick=()=>run(async()=>{',
    'window.p4AfterRender?.(r);\n if($("replay"))$("replay").onclick=()=>run(async()=>{',
    1,
)
page = page.replace('reset();\n</script>', 'reset();\n</script>\n' + phase4_js, 1)
page = page.replace('Review due</span>', """'+(closed(r)?'Closed at':'Review due')+'</span>""").replace("utc(d.deadline)","utc(closed(r)?r.events.at(-1).at:d.deadline)")
page = page.replace('esc(r.owner? "Reviewer "', 'esc(closed(r)?"Closed":r.owner? "Reviewer "').replace("Due '+utc(r.decision.deadline)", """'+(closed(r)?'Closed '+utc(r.events.at(-1).at):'Due '+utc(r.decision.deadline))""")
page = page.replace('<head>',"""<head><meta http-equiv="Content-Security-Policy" content="default-src 'none'; connect-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">""")
for variant, name in [("editorial","A · City portraits"),("desk","B · Investigation desk")]:
    html = page.replace("<body>",f'<body class="{variant}" data-service="offline">').replace("<title>",f"<title>{name} · ")
    if variant == "editorial":
        html = html.replace("<main>", "<main>"+photos, 1)
    html = html.replace("<main>", "<main>" + theme_markup, 1)
    html = html.replace('<div id="pattern" aria-hidden="true"></div>', '').replace(
        "<header>", '<div id="pattern" aria-hidden="true"></div><header>', 1)
    (folder / f"{variant}.html").write_text(html,encoding="utf-8")
