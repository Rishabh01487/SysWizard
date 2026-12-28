#!/usr/bin/env python3
"""Extract body page numbers of chapters, figures and tables from the rendered PDF."""
import subprocess, json, re, sys

PDF = "/home/z/my-project/SysWizard-Final-Report.pdf"
OUT = "/home/z/my-project/syswizard-report/pages.json"

n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", PDF],
             capture_output=True, text=True).stdout).group(1))
texts = {}
for p in range(1, n + 1):
    t = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "-layout", PDF, "-"],
                       capture_output=True, text=True).stdout
    texts[p] = re.sub(r"\s+", " ", t)

# body start: page containing the Introduction heading (auto-numbered "1. Introduction")
body_start = None
for p in range(1, n + 1):
    if "1. Introduction" in texts[p] and "1.1 Background" in texts[p]:
        body_start = p
        break
assert body_start, "body start not found"

def body_page(pdf_page):
    return pdf_page - body_start + 1

def find_page(token, start=None):
    s = start or body_start
    for p in range(s, n + 1):
        if token in texts[p]:
            return body_page(p)
    return None

chapters = ["1. Introduction", "2. Literature Review", "3. System Analysis",
            "4. Modules / Functionality", "5. Conclusion And Future Scope", "6. References"]
starts = [find_page(c) for c in chapters]
# end page of each chapter = start of next - 1 (references end = last page)
ends = [starts[i+1] - 1 for i in range(5)] + [n - body_start + 1]
# template style: always "s - e" (e.g. "21 - 21" for single-page chapters)
ranges = [f"{s} - {e}" for s, e in zip(starts, ends)]

FIG_CAPTIONS = {
    1: "Figure 3.1 Use Case Diagram", 2: "Figure 3.2 System Architecture",
    3: "Figure 3.3 Multi-Stage Animation Pipeline", 4: "Figure 3.4 Sequence Diagram",
    5: "Figure 3.5 Activity Diagram", 6: "Figure 3.6 Entity Relationship",
    7: "Figure 3.7 Welcome Screen", 8: "Figure 3.8 Home Screen",
    9: "Figure 3.9 Topic Detail", 10: "Figure 3.10 Rishi AI Tutor",
    11: "Figure 3.11 Game Arena", 12: "Figure 3.12 Design Generator",
    13: "Figure 3.13 Topic Registry", 14: "Figure 3.14 Multi-Hop Packet",
    15: "Figure 3.15 AI Tutor",
}
TBL_CAPTIONS = {
    1: "Table 1.1 Advantages", 2: "Table 2.1 Comparative", 3: "Table 3.1 Feasibility",
    4: "Table 3.2 Benefits", 5: "Table 4.1 Modules", 6: "Table 4.2 Work Progress",
}
figures = {str(i): find_page(cap) for i, cap in FIG_CAPTIONS.items()}
tables = {str(i): find_page(cap) for i, cap in TBL_CAPTIONS.items()}

data = {"chapters": ranges, "figures": figures, "tables": tables, "body_start_pdf": body_start}
with open(OUT, "w") as f:
    json.dump(data, f, indent=1)
print(json.dumps(data, indent=1))
