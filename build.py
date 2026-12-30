"""Build both PDFs.  python build.py ["Author name"]"""
import re, sys, subprocess, pathlib, pandas as pd
author = sys.argv[1] if len(sys.argv) > 1 else "[Author name]"
s = pd.read_csv("hijri-pos/sector_effects.csv", index_col=0)
names = {"Beverage and Food": "Food and beverages", "Restaurants & Café": "Restaurants and cafés", "Clothing and Footwear": "Clothing and footwear", "Gas Stations": "Petrol stations", "Health": "Health", "Transportation": "Transport", "Hotels": "Hotels", "Jewelry": "Jewellery"}
W = ["pre_ramadan", "ramadan_1_20", "ramadan_last", "eid_fitr", "pre_adha", "eid_adha"]
rows = "".join(f"<tr><td>{v}</td><td>{s.share_2024[k]:.1f}</td>" + "".join(f"<td>{s.loc[k, w]:+.0f}{'*' if s.loc[k, w + '_p'] < .001 else ''}</td>" for w in W).replace("-", "−") + "</tr>\n" for k, v in names.items())
for d, out in (("flat-rate", "flat-rate-cost-saudi-arabia.pdf"), ("hijri-pos", "hijri-seasons-saudi-pos.pdf")):
    p = pathlib.Path(d); h = (p / "paper.html").read_text().replace("{{AUTHOR}}", author).replace("{{SECTORS}}", rows)
    h = re.sub(r"\{\{FIG(\d)\}\}", lambda m: re.sub(r"^.*?(?=<svg)", "", (p / f"fig{m[1]}.svg").read_text(), flags=re.S).replace('id="', f'id="f{m[1]}').replace('"#', f'"#f{m[1]}').replace("url(#", f"url(#f{m[1]}"), h)
    title = re.search("<h1>(.*?)</h1>", h)[1]
    (p / "_page.html").write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{title}</title><style>{open("style.css").read()}</style>{h}</html>')
    subprocess.run(["node", "pdf.js", str((p / "_page.html").resolve()), str(p / out)], check=True); (p / "_page.html").unlink()
