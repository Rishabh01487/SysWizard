"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { FileDown, Eye } from "lucide-react";

const REPORT_VERSION = "v2813"; // cache-buster: bump whenever the report is regenerated
const PDF_URL = `/SysWizard-Final-Report.pdf?${REPORT_VERSION}`;
const DOCX_URL = `/SysWizard-Final-Report.docx?${REPORT_VERSION}`;

interface ReportButtonsProps {
  /** "full" = two side-by-side buttons (hero), "compact" = small inline links (auth screen) */
  variant?: "full" | "compact";
}

/**
 * Download + Preview buttons for the SysWizard v2 project report PDF.
 * Preview opens an embedded PDF viewer inside a dialog.
 */
export function ReportButtons({ variant = "full" }: ReportButtonsProps) {
  const [previewOpen, setPreviewOpen] = useState(false);

  if (variant === "compact") {
    return (
      <>
        <div className="mt-3 mx-auto flex items-center justify-center gap-4 text-xs">
          <a
            href={PDF_URL}
            download="SysWizard-Final-Report.pdf"
            className="flex items-center gap-1.5 text-white/50 hover:text-purple-300 transition-colors"
          >
            <FileDown className="w-3.5 h-3.5" />
            Download Report (PDF)
          </a>
          <span className="text-white/20">|</span>
          <button
            type="button"
            onClick={() => setPreviewOpen(true)}
            className="flex items-center gap-1.5 text-white/50 hover:text-purple-300 transition-colors"
          >
            <Eye className="w-3.5 h-3.5" />
            Preview
          </button>
        </div>
        <ReportPreviewDialog open={previewOpen} onOpenChange={setPreviewOpen} />
      </>
    );
  }

  return (
    <>
      <div className="flex items-center gap-2">
        <Button
          type="button"
          size="sm"
          variant="outline"
          className="h-10 px-4 text-xs font-bold border-border bg-card hover:bg-muted"
          onClick={() => setPreviewOpen(true)}
        >
          <Eye className="w-4 h-4 mr-1.5" />
          Preview
        </Button>
        <a
          href={DOCX_URL}
          download="SysWizard-Final-Report.docx"
          className="inline-flex items-center gap-2 h-10 px-4 rounded-xl text-xs font-bold border border-border bg-card hover:bg-muted transition-all hover:-translate-y-0.5"
        >
          <FileDown className="w-4 h-4" />
          Word File
        </a>
        <a
          href={PDF_URL}
          download="SysWizard-Final-Report.pdf"
          className="inline-flex items-center gap-2 h-10 px-4 rounded-xl text-xs font-bold text-white shadow-sm transition-all hover:shadow-md hover:-translate-y-0.5"
          style={{ background: "var(--grad-warm)" }}
        >
          <FileDown className="w-4 h-4" />
          Download PDF
        </a>
      </div>
      <ReportPreviewDialog open={previewOpen} onOpenChange={setPreviewOpen} />
    </>
  );
}

function ReportPreviewDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (v: boolean) => void;
}) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-5xl sm:max-w-5xl w-[95vw] h-[88vh] flex flex-col p-0 gap-0 overflow-hidden rounded-xl">
        <DialogHeader className="px-5 py-3.5 border-b border-border shrink-0">
          <DialogTitle className="text-base font-bold flex items-center gap-2">
            <span className="sw-gradient-text">SysWizard</span> — Final Project
            Report
          </DialogTitle>
          <DialogDescription className="text-xs">
            Official university template · 36 pages · Guide: Dr. Balak Ram
          </DialogDescription>
        </DialogHeader>

        <div className="flex-1 min-h-0 bg-muted/40">
          {open && (
            <iframe
              src={`${PDF_URL}#toolbar=1&navpanes=0&view=FitH`}
              title="SysWizard v2 Project Report PDF preview"
              className="w-full h-full border-0"
            />
          )}
        </div>

        <DialogFooter className="px-5 py-3 border-t border-border shrink-0 flex items-center justify-between sm:justify-between gap-2">
          <span className="text-[11px] text-muted-foreground hidden sm:block">
            Use the toolbar inside the viewer to zoom or print
          </span>
          <div className="flex items-center gap-2">
            <Button variant="outline" size="sm" onClick={() => onOpenChange(false)}>
              Close
            </Button>
            <a
              href={DOCX_URL}
              download="SysWizard-Final-Report.docx"
              className="inline-flex items-center gap-1.5 h-8 px-3.5 rounded-lg text-xs font-bold border border-border bg-card hover:bg-muted transition-all"
            >
              <FileDown className="w-3.5 h-3.5" />
              Word
            </a>
            <a
              href={PDF_URL}
              download="SysWizard-Final-Report.pdf"
              className="inline-flex items-center gap-1.5 h-8 px-3.5 rounded-lg text-xs font-bold text-white transition-all hover:opacity-90"
              style={{ background: "var(--grad-warm)" }}
            >
              <FileDown className="w-3.5 h-3.5" />
              PDF
            </a>
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
