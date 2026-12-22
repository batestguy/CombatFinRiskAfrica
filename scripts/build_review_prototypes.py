"""Build the two offline design studies from the existing payment demo."""
from base64 import b64encode
from pathlib import Path

root = Path(__file__).resolve().parents[1]
folder = root / "prototypes"
source = (root / "payment_review.html").read_text(encoding="utf-8")
style = (folder / "design.css").read_text(encoding="utf-8")
theme_panel = (folder / "themes.html").read_text(encoding="utf-8")
default_theme = 4
default_shade = 22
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
page = page.replace('<span id="mode">Offline preview</span>',"""<span id="mode"><i class="stripe"></i>Nigeria</span><button class="ghost" onclick="document.getElementById('about').showModal()">Project &amp; photos</button>""")
page = page.replace('<dialog id="login">',credits+'<dialog id="login">')
page = page.replace('<h1>Payment review</h1>', '<div class="kicker">Uganda &nbsp; / &nbsp; Payment fraud study</div><h1>Payment review</h1>')
page = page.replace("Review the evidence and record your decision.", "Fictional payments in Ugandan shillings · Offline preview")
page = page.replace("esc(labels[r.decision.hits[0]])",'esc(r.decision.hits.map(h=>labels[h]).join(" · "))')
page = page.replace("prior.map(t=>", "prior.map((t,i)=>").replace("""+'%"></span>'""","""+'%">'+(i===2?'<em>3rd · +40</em>':i===4?'<em>5th · rule</em>':'')+'</span>'""")
page = page.replace("""'<details><summary>Evidence""","""(prior.length>=5?'<p class="reason">The fifth earlier payment triggered a separate review rule. Raising the score threshold alone would still leave this case in the queue.</p>':'')+'<details><summary>Evidence""")
page = page.replace("""<footer>""","""<footer><button onclick="document.getElementById('about').showModal()">Photo credits</button>""")
page = page.replace('if(location.protocol==="http:"&&["127.0.0.1","localhost"].includes(location.hostname))$("connect").hidden=false;', '')
page = page.replace('if(innerWidth<=730)$("detail").scrollIntoView()', 'if(innerWidth<=730)$("detail").scrollIntoView()')
page = page.replace('Review due</span>', """'+(closed(r)?'Closed at':'Review due')+'</span>""").replace("utc(d.deadline)","utc(closed(r)?r.events.at(-1).at:d.deadline)")
page = page.replace('esc(r.owner? "Reviewer "', 'esc(closed(r)?"Closed":r.owner? "Reviewer "').replace("Due '+utc(r.decision.deadline)", """'+(closed(r)?'Closed '+utc(r.events.at(-1).at):'Due '+utc(r.decision.deadline))""")
page = page.replace('if(action==="close")r.state="closed";','if(action==="close"){r.state="closed";tab="Closed"}')
page = page.replace('if(action==="release")','if(action==="release")').replace('if(action==="claim"){r.owner','if(action==="claim"){tab="Open";r.owner')
page = page.replace('<head>',"""<head><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; form-action 'none'; base-uri 'none'">""")
for variant, name in [("editorial","A · City portraits"),("desk","B · Investigation desk")]:
    html = page.replace("<body>",f'<body class="{variant}">').replace("<title>",f"<title>{name} · ")
    if variant == "editorial":
        html = html.replace("<main>", "<main>"+photos)
    index = default_theme if default_theme is not None else int(variant == "desk")
    panel = theme_panel.replace("DEFAULT_THEME", str(index)).replace("DEFAULT_SHADE", str(default_shade))
    html = html.replace("<main>", "<main>" + panel)
    html = html.replace('<div id="pattern" aria-hidden="true"></div>', '').replace(
        "<header>", '<div id="pattern" aria-hidden="true"></div><header>', 1)
    (folder / f"{variant}.html").write_text(html,encoding="utf-8")
