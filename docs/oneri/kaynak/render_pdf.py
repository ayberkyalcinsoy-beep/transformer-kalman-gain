import pathlib
import sys
from playwright.sync_api import sync_playwright

src = pathlib.Path(sys.argv[1]).resolve()
out = sys.argv[2]
footer = ("<div style='font-family:Carlito,sans-serif;font-size:8pt;color:#666;width:100%;text-align:center;'>"
          "<span class='pageNumber'></span> / <span class='totalPages'></span></div>")
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto(src.as_uri())
    page.wait_for_load_state("networkidle")
    page.pdf(path=out, format="A4", print_background=True, display_header_footer=True,
             header_template="<div></div>", footer_template=footer,
             margin={"top": "16mm", "bottom": "16mm", "left": "20mm", "right": "20mm"})
    browser.close()

from pypdf import PdfReader, PdfWriter
w = PdfWriter(clone_from=PdfReader(out))
w.add_metadata({"/Title": "ELEC 642 Project Proposal: Learning the Kalman Gain with a Transformer for Maneuvering Aircraft Tracking",
                "/Author": "Ayberk Yalçınsoy",
                "/Subject": "ELEC 642 Machine Learning for Signal Processing, 2026-2027 Autumn"})
with open(out, "wb") as f:
    w.write(f)
print("written", out)
