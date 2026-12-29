"""Build the owner-approved, single-file GitHub Pages demo outside the repo."""
from base64 import b64encode
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
target = Path(sys.argv[1]).resolve()
if target.is_relative_to(root) or target.name != "index.html":
    raise ValueError("Use an external Pages staging directory and index.html")
page = (root / "prototypes/editorial.html").read_text(encoding="utf-8")
logo = b64encode((root / "JJMB logo.png").read_bytes()).decode("ascii")
start = page.index('<svg', page.index('<div class="brand">'))
end = page.index('</svg>', start) + len('</svg>')
page = page[:start] + f'<img alt="JJMB Data Science" src="data:image/png;base64,{logo}">' + page[end:]
page = page.replace("Africa</span></div>", 'Africa</span><small style="display:block;font:600 12px/1.6 Segoe UI,sans-serif;letter-spacing:1px;color:#b9f4d9">JJMB Data Science</small></div>', 1)
if "connect-src 'none'" not in page or 'data-service="offline"' not in page:
    raise ValueError("Only the offline demo can be published")
target.write_text(page, encoding="utf-8", newline="\n")
