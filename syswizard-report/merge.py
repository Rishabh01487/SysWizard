#!/usr/bin/env python3
"""Merge cover.pdf (page 0) + body.pdf -> final single PDF, normalized to A4."""
from pypdf import PdfReader, PdfWriter

A4_W, A4_H = 595.28, 841.89

COVER = "/home/z/my-project/syswizard-report/cover.pdf"
BODY = "/home/z/my-project/syswizard-report/body.pdf"
OUT = "/home/z/my-project/SysWizard-v2-Project-Report.pdf"


def normalize(page):
    w, h = float(page.mediabox.width), float(page.mediabox.height)
    if abs(w - A4_W) > 0.05 or abs(h - A4_H) > 0.05:
        page.scale_to(A4_W, A4_H)
    return page


writer = PdfWriter()
writer.add_page(normalize(PdfReader(COVER).pages[0]))
for p in PdfReader(BODY).pages:
    writer.add_page(normalize(p))

writer.add_metadata({
    "/Title": "SysWizard v2 - Complete Project Report",
    "/Author": ("Rishabh Gupta, Esha, Shreya, Anshu Singh Yadav "
                "(Guide: Dr. Balak Ram)"),
    "/Creator": "Z.ai",
    "/Subject": "Engineering report for the SysWizard v2 rewrite: visual engine, "
                "topic expansion, AI tutor, deployment, and vendor neutralization.",
})
with open(OUT, "wb") as f:
    writer.write(f)
print("Final PDF:", OUT, "| pages:", len(writer.pages))
