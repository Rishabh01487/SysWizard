#!/usr/bin/env python3
"""
Fill the official KCC/AKTU Project_Report_Template.docx with the SysWizard
report content, team members (Shreya, Esha, Rishabh Gupta, Anshu Singh Yadav) and guide
Dr. Balak Ram. Two-pass page numbers for TOC / List of Figures / List of
Tables via --pages pages.json.
"""
import sys, copy, json, subprocess, re
from docx import Document
from docx.shared import Inches, Pt, Emu
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

TEMPLATE = "/home/z/my-project/upload/Project_Report_Template.docx"
OUT_DOCX = "/home/z/my-project/SysWizard-Final-Report.docx"
ASSETS = "/home/z/my-project/report-assets"

TITLE = ("SysWizard: An Interactive System Design Learning Platform with "
         "Animated Visualizations and AI Tutoring")
GUIDE = "Dr. Balak Ram"
DATE_STR = "28/12/2026"

MEMBERS = [
    ("Shreya", "2304921640114"),
    ("Esha", "2304921640042"),
    ("Rishabh Gupta", "2304921640089"),
    ("Anshu Singh Yadav", "2304921640017"),
]

# ------------------------------------------------------------------ helpers
def strip_anchors(p):
    for tag in ("w:bookmarkStart", "w:bookmarkEnd", "w:proofErr"):
        for el in p.findall(qn(tag)):
            p.remove(el)

def make_para_factory(protos):
    def make(style_key, text, hang=False):
        p = copy.deepcopy(protos[style_key])
        strip_anchors(p)
        runs = p.findall(qn("w:r"))
        rpr = None
        if runs:
            r = runs[0].find(qn("w:rPr"))
            if r is not None:
                rpr = copy.deepcopy(r)
        for r in runs:
            p.remove(r)
        for h in p.findall(qn("w:hyperlink")):
            p.remove(h)
        if hang:  # literal-number list look: hanging indent
            ppr = p.find(qn("w:pPr"))
            if ppr is None:
                ppr = OxmlElement("w:pPr"); p.insert(0, ppr)
            for ind in ppr.findall(qn("w:ind")):
                ppr.remove(ind)
            ind = OxmlElement("w:ind")
            ind.set(qn("w:left"), "720"); ind.set(qn("w:hanging"), "360")
            ppr.append(ind)
        if style_key == "caption":  # keep caption on same page as figure/table
            ppr = p.find(qn("w:pPr"))
            if ppr is None:
                ppr = OxmlElement("w:pPr"); p.insert(0, ppr)
            if ppr.find(qn("w:keepNext")) is None:
                kn = OxmlElement("w:keepNext")
                ppr.insert(0, kn)
        r = OxmlElement("w:r")
        if rpr is not None:
            r.append(rpr)
        t = OxmlElement("w:t"); t.set(qn("xml:space"), "preserve"); t.text = text
        r.append(t)
        p.append(r)
        return p
    return make

def set_para_text(para, text):
    """Replace text of a python-docx paragraph, keep first-run formatting."""
    runs = para.runs
    if not runs:
        para.add_run(text); return
    runs[0].text = text
    for r in runs[1:]:
        r._element.getparent().remove(r._element)
    # strip line breaks left inside first run's siblings
    for br in para._p.findall(".//" + qn("w:br")):
        br.getparent().remove(br)

def fill_cell(cell, text, align_center=False):
    """Fill a table cell; '\\n' splits into paragraphs."""
    lines = text.split("\n")
    paras = cell.paragraphs
    first = paras[0]
    set_para_text(first, lines[0])
    if align_center:
        first.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for extra in paras[1:]:
        extra._element.getparent().remove(extra._element)
    for line in lines[1:]:
        newp = copy.deepcopy(first._p)
        strip_anchors(newp)
        # set text of clone
        rs = newp.findall(qn("w:r"))
        for r in rs[1:]:
            newp.remove(r)
        if rs:
            ts = rs[0].findall(qn("w:t"))
            if ts:
                for t in ts[1:]:
                    rs[0].remove(t)
                ts[0].text = line
            else:
                t = OxmlElement("w:t"); t.set(qn("xml:space"), "preserve"); t.text = line
                rs[0].append(t)
        cell._tc.append(newp)

def add_row(tbl):
    new_tr = copy.deepcopy(tbl.rows[-1]._tr)
    tbl._tbl.append(new_tr)
    from docx.table import _Row
    return _Row(new_tr, tbl)

def set_cell_paras_font_size(cell, start_idx, half_points):
    """Set font size (half-points) on runs of cell paragraphs from start_idx on,
    so long lines (e.g. member roll numbers) stay on one line."""
    for p in cell.paragraphs[start_idx:]:
        for r in p.runs:
            r.font.size = Pt(half_points / 2)

def set_cell_text_keep_first_para(cell, text, align_center=False):
    fill_cell(cell, text, align_center)

IMG_DIMS = {
    "fig-usecase.png": (2334, 2516), "fig-architecture.png": (1960, 1008),
    "fig-pipeline.png": (1876, 1912), "fig-sequence.png": (1960, 1480),
    "fig-activity.png": (1436, 2856), "fig-erd.png": (2050, 1810),
    "fig-code-registry.png": (1240, 887), "fig-code-engine.png": (1240, 906),
    "fig-code-api.png": (1240, 865),
    "ui-auth-screen.png": (1440, 900), "ui-home-grid.png": (1440, 900),
    "ui-topic-animation.png": (1440, 900), "ui-ai-tutor.png": (1440, 900),
    "ui-game-arena.png": (1440, 1200), "ui-design-generator.png": (1440, 900),
}

def put_figure(tbl, fname, max_w=6.1, max_h=6.7):
    iw, ih = IMG_DIMS[fname]
    w = min(max_w, max_h * iw / ih)
    cell = tbl.rows[0].cells[0]
    paras = cell.paragraphs
    p = paras[0]
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    for extra in paras[1:]:
        extra._element.getparent().remove(extra._element)
    run = p.add_run()
    run.add_picture(f"{ASSETS}/{fname}", width=Inches(w))
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

# ------------------------------------------------------------------ content
ABSTRACT = (
    "System design has become a decisive skill in software engineering hiring, yet the dominant "
    "learning resources rely on static diagrams that show only the start and end of a request, "
    "hiding the intermediate processes where real understanding lives. This project presents "
    "SysWizard, an interactive web platform that teaches system design, full-stack web "
    "development, and software engineering through step-by-step animated visualizations. The "
    "platform hosts 206 topics across 13 categories, each rendered as a multi-stage animated "
    "pipeline in which data packets visibly flow through five to nine real intermediate entities "
    "such as DNS resolvers, load balancers, API gateways, caches, and databases. Every animation "
    "is paired with study notes, runnable code, trade-off analyses, and interview tips, and a "
    "built-in AI tutor provides adaptive, topic-aware explanations. The system is built with "
    "Next.js 16, TypeScript 5, and a custom canvas animation engine, and is deployed on Vercel."
)

ACK_P1 = (
    "I would like to express my sincere gratitude to my guide Dr. Balak Ram, Assistant Professor, "
    "for his valuable guidance, continuous support, and encouragement throughout the course of "
    "this project. His expertise, suggestions, and constructive feedback were essential in "
    "shaping this work."
)
ACK_P2 = (
    "I am extremely thankful to KCC Institute of Technology & Management, for providing all the "
    "necessary facilities and academic support. I also extend my heartfelt thanks to all the "
    "faculty members of the Department of Computer Science & Engineering, for their cooperation "
    "and motivation."
)
DECL = (
    "We hereby declare that the project entitled \u201CSysWizard: An Interactive System Design "
    "Learning Platform with Animated Visualizations and AI Tutoring\u201D, which is being "
    "submitted as project report of the 7th Semester in Department of Computer Science & "
    "Engineering of KCC Institute of Technology and Management, G.B Nagar (U.P.) is an authentic "
    "record of our genuine work done under the guidance of \u201CDr. Balak Ram\u201D, Department "
    "of Computer Science & Engineering, KCC Institute of Technology and Management, G.B Nagar "
    "(U.P.)."
)

# ---- body operations: (kind, text) ----
# kinds: h1, h2, h3, side, body, bullet, num(literal), caption, fig, table
OPS = []
A = OPS.append

# ============ CHAPTER 1 ============
A(("h1", "Introduction"))
A(("h2", "Background"))
A(("body", "The way software engineers are evaluated has changed decisively over the last decade. Beyond writing correct code, hiring processes at product companies now weigh the ability to design scalable systems: to reason about load balancers, caches, queues, replication, and consistency under real-world constraints [6]. This shift has made system design fluency one of the most valuable and most examined skills in the software industry, and it directly affects the placement outcomes of engineering graduates."))
A(("body", "In the Indian context this matters acutely. India produces more than a million engineering graduates every year, and a large share of them compete for a limited number of product-engineering roles in which system design rounds are standard. Candidates typically prepare from scattered sources: heavy textbooks such as Designing Data-Intensive Applications [3], interview-preparation blogs, YouTube videos, and paid courses. The material is abundant, but it is fragmented, and almost all of it is static."))
A(("body", "Educational research explains why this is a problem. Mayer's cognitive theory of multimedia learning shows that people learn more deeply from words and pictures together than from words alone, and that learning improves further when material is segmented into learner-paced steps and attention is signaled to essential elements [1]. Paivio's dual coding theory similarly holds that information processed through both verbal and visual channels is retained far better than information processed through one [2]. System design is inherently about motion: requests travelling through networks, services, caches, and databases. A static two-box diagram of a client and a server simply cannot show the DNS lookup, the TLS handshake, the load-balancing decision, or the cache miss that happen in between."))
A(("body", "Recognizing these needs, this project presents SysWizard, an interactive learning platform designed to teach system design, full-stack development, and software engineering through multi-stage animated visualizations, readable notes, and an integrated AI tutor."))
A(("h2", "Problem Statement"))
A(("side", "Understanding the Learners' Challenges"))
A(("body", "A student preparing for system design interviews faces a specific kind of difficulty: the subject is dynamic, but the study material is not. Concepts such as request routing, cache invalidation, replication lag, or consensus are processes that unfold over time and across many components. When these processes are explained only through paragraphs of text or a single static architecture diagram, the learner must mentally simulate the motion, which is effortful, error-prone, and easy to forget."))
A(("side", "Shortcomings in Current Systems"))
A(("body", "The existing options each fail in a different way. Textbooks and blogs are thorough but static. Video lectures animate the material but are passive: the learner cannot pause a specific step, replay a single hop, or control the pace. Interactive courses such as Grokking the System Design Interview [5] improve on this with structured text and images, but their diagrams remain static illustrations, their coverage is limited to roughly thirty system design topics, and they sit behind a paid subscription. Free resources such as the System Design Primer [4] are text-first. None of them combine animation, complete coverage, and doubt-solving in one place, and none track what the learner has actually finished."))
A(("side", "The Core Challenge"))
A(("body", "A reliable solution must show every intermediate process in a data flow, not just the starting and ending entities, because that is precisely where understanding lives. It should meet several essential criteria:"))
A(("bullet", "Animate the complete path: render the five to nine intermediate entities a request actually passes through, with visible data movement between them."))
A(("bullet", "Unify coverage: include system design, full-stack web development, and software engineering practice in one consistent, navigable structure."))
A(("bullet", "Pair visuals with readable notes: follow multimedia learning principles by placing explanation, code, and interview guidance adjacent to the animation [1]."))
A(("bullet", "Answer questions in context: provide an AI tutor that knows which topic the learner is watching instead of forcing a context switch to an external chat tool."))
A(("side", "Why a More Advanced Solution Is Needed"))
A(("body", "Users need to see systems in motion, at their own pace, with the ability to step, replay, and question. Passive resources cannot offer this, and assembling it from separate tools, one for diagrams, one for notes, one for AI chat, one for progress, fragments attention exactly where concentration is needed most."))
A(("side", "Closing the Gap"))
A(("body", "The solution therefore requires a combination of several key components: a curated topic registry with structured, animation-ready content; a canvas animation engine capable of rendering multi-stage pipelines with packet flow; a server-side AI endpoint with topic-aware prompting; and lightweight progress tracking with gamified practice modes to sustain motivation."))
A(("side", "Key Takeaway"))
A(("body", "System design is learned by watching systems run, not by staring at their photographs. SysWizard is proposed to make that possible in a single, free platform."))
A(("h2", "Aim of the Project"))
A(("body", "The aim of the project is to develop SysWizard, an interactive web platform designed to teach system design, full-stack web development, and software engineering through step-by-step animated visualizations paired with readable notes and an AI tutor."))
A(("body", "The first core element is a custom canvas animation engine that resolves every topic into an explicit pipeline of five to nine real intermediate entities, laid out using eight layout patterns including linear flows, trees, rings, and meshes. The second element is the knowledge corpus: 206 topics across 13 categories, each carrying a structured content model with an overview, step-by-step explanation, key concepts, trade-offs, a runnable code example, and interview tips, totalling more than 12,000 lines of curated content. The third element is the AI tutor, Rishi, which answers questions with adaptive chain-of-thought reasoning and automatic awareness of the topic the learner is currently viewing. The fourth element is a progress and practice layer with per-topic completion tracking and three revision mini-games."))
A(("body", "Overall, the goal of the project is to make abstract system architecture observable, replayable, and complete, so that a learner can move from fundamentals to advanced distributed systems in a single free platform."))
A(("h2", "Objectives of the Project"))
A(("body", "The specific objectives of the proposed system SysWizard are outlined below:"))
A(("num", "1.  To design and develop a comprehensive topic registry covering system design, full-stack web development, and software engineering, with 206 topics organized into 13 categories and no gaps in coverage."))
A(("num", "2.  To implement a multi-stage canvas animation engine that renders five to nine intermediate entities per topic, with data packets that visibly travel hop-by-hop through every stage of the pipeline."))
A(("num", "3.  To provide in-depth study material for every topic, including step-by-step explanations, key concepts, advantages and disadvantages, runnable code examples, and interview tips."))
A(("num", "4.  To develop an AI tutor with adaptive chain-of-thought reasoning, a sixteen-message conversation context, and automatic topic awareness for contextual answers."))
A(("num", "5.  To ensure a responsive, dark-mode, accessible interface with search, category and difficulty filtering, progress tracking, and gamified practice through mini-games."))
A(("num", "6.  To build a deployable production system using modern web technology (Next.js 16, TypeScript 5) with version control on GitHub (https://github.com/Rishabh01487/SysWizard) and hosting on Vercel."))
A(("h2", "Scope of the Project"))
A(("body", "The scope of SysWizard includes the following areas:"))
A(("bullet", "Interactive, multi-stage animated visualizations for all 206 topics, with ten narrative steps per topic and full playback control (play, pause, previous, next, restart, and speed adjustment from 0.25x to 3x)."))
A(("bullet", "Six study-note tabs per topic: Learn, Request Flow, Data Flow, Caching, Deep Analysis, and Interview preparation."))
A(("bullet", "An integrated AI tutor chat panel that answers questions with the current topic as context."))
A(("bullet", "A Game Arena with three mini-games for revision, and a Design Generator for guided system-design walkthroughs."))
A(("bullet", "Local user accounts with sign-up, login, per-topic completion tracking, and a visual progress indicator."))
A(("bullet", "Search across all topics, with filtering by category and by difficulty level."))
A(("body", "The system strictly avoids:"))
A(("bullet", "Server-side user accounts and cloud synchronisation; progress is stored in browser localStorage to keep the platform free and serverless."))
A(("bullet", "Paid or gated content; every topic is available without payment."))
A(("bullet", "Native mobile applications; the platform is delivered as a responsive web application."))
A(("h2", "Target Users"))
A(("body", "The intended users of SysWizard include:"))
A(("bullet", "B.Tech, MCA, and BCA students preparing for campus placements, for whom system design rounds have become standard at product companies."))
A(("bullet", "Working software engineers preparing for job switches or internal interviews who need a fast, visual refresher across many topics."))
A(("bullet", "Educators and workshop trainers who can use the step-controlled animations as live teaching aids during lectures."))
A(("bullet", "Self-learners who prefer visual, self-paced study over long-form reading."))
A(("h2", "Advantages of the Proposed System"))
A(("caption", "Table 1.1 Advantages of the Proposed System"))
A(("table", 5))
A(("body", "In summary, SysWizard converts the passive reading of architecture into the active watching and steering of architecture, which is exactly what the subject demands."))

# ============ CHAPTER 2 ============
A(("h1", "Literature Review & Existing System"))
A(("h2", "Review of Existing Research Work"))
A(("body", "The research most relevant to this project falls into two streams: how people learn from multimedia, and how system design is currently taught."))
A(("body", "In the first stream, Mayer's cognitive theory of multimedia learning is foundational. Across dozens of controlled experiments, Mayer demonstrated the multimedia principle, that words combined with pictures produce deeper learning than words alone, and derived practical design principles that apply directly to this project [1]. The segmenting principle states that learner-paced segments outperform continuous presentation; SysWizard implements this as ten discrete, navigable steps per topic. The signaling principle states that attention should be guided to essential elements; SysWizard highlights the active pipeline stage and animates packets along the live path. The spatial contiguity principle states that text should appear near the corresponding visuals; SysWizard places the step description, study notes, and code directly beneath the animation canvas. Paivio's dual coding theory provides the underlying memory model: information encoded both verbally and visually has two retrieval paths instead of one [2]."))
A(("body", "In the second stream, the canonical system design knowledge itself is well documented. Kleppmann's Designing Data-Intensive Applications [3] is the standard deep reference for replication, partitioning, consistency, and batch processing. The System Design Primer [4] organizes interview-oriented material as an open, text-first repository. Grokking the System Design Interview [5] packages a guided, paid course of roughly thirty topics. Xu's System Design Interview volumes [6] provide prose walkthroughs with static illustrations. What all of these share is that the architecture they describe is set in motion only in the reader's imagination."))
A(("body", "Despite these advancements, the existing landscape still presents major concerns: material is static rather than animated, coverage is fragmented across sources and rarely extends beyond core system design into full-stack and software engineering practice, and none of the resources embed an AI tutor that knows what the learner is currently studying."))
A(("h2", "Traditional Learning System"))
A(("body", "Historically, system design has been learned mainly through:"))
A(("bullet", "Textbook study, in which a learner reads chapters on databases, networking, and distributed systems and interprets printed diagrams."))
A(("bullet", "Classroom teaching and lecture notes, where an instructor draws boxes and arrows on a board that disappear after the class."))
A(("bullet", "Interview-preparation blogs and community wikis, read shortly before an interview and rarely retained."))
A(("body", "These conventional methods are limited because:"))
A(("bullet", "The diagrams cannot move, so every intermediate process must be imagined by the reader."))
A(("bullet", "The pace is fixed by the author or lecturer rather than the learner."))
A(("bullet", "Coverage is scattered across sources with inconsistent depth, and questions cannot be asked in the moment without leaving the material."))
A(("h2", "Technology-Based Solutions in System Design Education"))
A(("body", "Three technology-based solutions dominate the current landscape. Grokking the System Design Interview [5] offers structured text with static illustrations for about thirty topics behind a subscription; it is well organized but does not animate, does not cover full-stack or software engineering topics, and offers no tutor. ByteByteGo [6] publishes a newsletter, books, and a course with polished static diagrams; its visual quality is high, but again the diagrams are still images, coverage is selective, and interaction is limited. The System Design Primer [4] is a free, widely starred GitHub repository with thorough textual explanations; it is text-first, has no animation or tutor, and requires the learner to assemble their own path through the material. Video platforms animate the material but are linear and passive: a learner cannot isolate one step of a CDN resolution flow and replay exactly that hop."))
A(("h2", "Research Gap Identification"))
A(("body", "The review of existing research and tools exposes several important gaps:"))
A(("num", "1.  No multi-stage animation. Existing diagrams, even in interactive courses, show a start and an end box; none render the complete chain of intermediate processes, such as DNS lookup, TLS termination, gateway routing, cache lookup, and database query, as an observable, step-controlled animation."))
A(("num", "2.  Fragmented coverage. No single free platform covers system design, full-stack web development, and software engineering practice together; learners must buy one course for system design, find another for React or CI/CD, and a third for interview practice."))
A(("num", "3.  No integrated, context-aware AI tutor. Learners watching or reading material must switch to a separate chat application, re-explain their context, and receive a generic answer that does not reference the animation in front of them."))
A(("num", "4.  No progress or motivation layer. None of the surveyed systems track which topics a learner has completed or offer any form of revision practice or gamification to sustain the long study schedule that placement preparation demands."))
A(("caption", "Table 2.1 Comparative Evaluation of Grokking, ByteByteGo, and SysWizard"))
A(("table", 6))
A(("body", "These findings clearly indicate the need for a system that:"))
A(("bullet", "Animates complete data flows instead of showing static start and end states."))
A(("bullet", "Unifies system design, full-stack development, and software engineering in one free platform."))
A(("bullet", "Embeds a context-aware tutor and tracks learner progress end to end."))
A(("h2", "Relevance to the Project"))
A(("body", "The reviewed research directly shapes the design of SysWizard. Mayer's segmenting principle [1] motivated the ten-step narrative structure in which each step is a discrete, replayable unit. The signaling principle motivated the active-stage highlighting and animated packet trails on the canvas. The contiguity principle motivated placing the step description directly under the canvas and the study notes one scroll away. The gap analysis determined the four defining features: full pipeline animation, unified 206-topic coverage, an integrated topic-aware tutor, and a progress layer."))
A(("h2", "Key Concept Behind the Project"))
A(("body", "The project depends on the combined application of multimedia learning principles and adaptive AI tutoring. Scientific literature indicates that multimedia instruction is associated with deeper understanding when it is segmented, signaled, and contiguous with explanations [1], and that dual verbal-visual encoding improves retention [2]. SysWizard operationalizes each of these findings directly in its interface, and then adds the tutoring layer: an AI mentor that receives the current topic as context, classifies each question by complexity, and reasons step-by-step through architectural questions while answering quick factual questions with minimal latency."))
A(("h2", "Justification for SysWizard"))
A(("body", "Based on the literature and the comparative study:"))
A(("bullet", "Every major learning-science principle with experimental support (segmenting, signaling, contiguity, dual coding) is implemented as a concrete interface feature rather than left as theory."))
A(("bullet", "The identified gaps, no full-pipeline animation, fragmented coverage, no context-aware tutor, and no progress layer, are each addressed by a dedicated system module."))
A(("bullet", "The platform is free and web-deployed, removing the cost barrier that the leading paid alternative imposes on students."))
A(("body", "SysWizard is therefore proposed as a single, free, visually oriented platform that unifies animated architecture, complete subject coverage, contextual AI tutoring, and progress tracking."))

# ============ CHAPTER 3 ============
A(("h1", "System Analysis"))
A(("h2", "Existing System"))
A(("body", "Today, a learner studying system design assembles their own environment from static parts: a textbook or blog open in one tab, a video in another, a general-purpose AI chat in a third, and a spreadsheet or notebook tracking what they have revised. The diagrams they study show a client and a server, or a before-and-after snapshot, and the learner is left to imagine everything that happens in between. Nothing in this arrangement moves at the learner's pace, nothing answers questions about the exact diagram in view, and nothing remembers what has been completed. The result is high cognitive overhead, shallow retention, and uneven coverage."))
A(("h2", "Proposed System"))
A(("body", "SysWizard replaces that assembly with a single interactive platform. The learner selects a topic, watches a ten-step animation in which a request visibly travels through every intermediate entity of a realistic pipeline, reads the paired notes and code, asks the built-in AI tutor questions that are automatically grounded in the current topic, marks the topic complete, and moves to the next one, all without leaving the application."))
A(("h2", "System Overview"))
A(("body", "SysWizard is a Next.js application with a React user interface, a client-side canvas animation engine, a topic registry of structured content, and a single server-side API route that proxies AI tutor requests to an OpenAI-compatible large language model endpoint. User identity and progress are stored in the browser's localStorage, which keeps the hosting footprint serverless and free."))
A(("body", "The primary processes include:"))
A(("bullet", "Authentication: sign-up and login against browser-local storage, with a session that survives reloads."))
A(("bullet", "Discovery: browsing 13 categories, searching by keyword, and filtering by difficulty level."))
A(("bullet", "Visualization: opening any topic and watching its ten-step, multi-stage animated pipeline with full playback control."))
A(("bullet", "Study: reading the six content tabs, including request-flow and data-flow explanations, caching strategy, deep analysis, code, and interview tips."))
A(("bullet", "Tutoring: chatting with Rishi, whose answers adapt their reasoning depth to the question and reference the open topic."))
A(("bullet", "Practice and progress: three revision mini-games, a design generator, and per-topic completion tracking with a progress ring."))
A(("h2", "System Requirements"))
A(("body", "Functional Requirements:"))
A(("bullet", "The system shall allow a visitor to sign up with a name, email, and password, and to log in and log out."))
A(("bullet", "The system shall display all 206 topics grouped into 13 categories, each with an icon, description, difficulty level, and category badge."))
A(("bullet", "The system shall support keyword search across titles, descriptions, and tags, and filtering by category and level."))
A(("bullet", "The system shall render, for every topic, a step-based canvas animation with at least five pipeline entities, ten narrative steps, and playback controls including speed adjustment."))
A(("bullet", "The system shall provide six study-note tabs per topic with explanations, code examples, and interview guidance."))
A(("bullet", "The system shall provide an AI tutor chat that sends the last sixteen messages of conversation along with the current topic name, and that enables step-by-step reasoning for complex questions."))
A(("bullet", "The system shall record per-topic completion, display aggregate progress, and offer three mini-games and a design generator."))
A(("body", "Non-Functional Requirements:"))
A(("bullet", "Usability: a dark, high-contrast glassmorphic interface with responsive layouts from mobile to desktop widths and accessible, labelled controls."))
A(("bullet", "Performance and reliability: canvas animation at approximately 60 frames per second, AI responses for quick questions typically within two seconds, and static topic content compiled into the application for instant loading."))
A(("bullet", "Security and privacy: credentials remain in the learner's own browser storage; the AI endpoint is called only from the server side, so no API key is ever exposed to the client."))
A(("bullet", "Scalability: all topic content is static and cacheable at the edge; the only dynamic workload is the AI route, which scales as a serverless function."))
A(("h2", "Use Case Description"))
A(("body", "The primary user is the Learner. After signing up, the learner browses or searches the topic library, opens a topic, and interacts with the animation using the playback bar, stepping forward and backward through the ten stages while reading the synchronized description beneath the canvas. When a step is unclear, the learner opens the Rishi panel and asks a question, which the tutor answers with knowledge of the current topic. The learner studies the notes tabs, marks the topic complete to advance the progress ring, and may consolidate learning through the Game Arena or the Design Generator. Figure 3.1 shows the complete use case model."))
A(("caption", "Figure 3.1 Use Case Diagram of SysWizard"))
A(("figure", "fig-usecase.png"))
A(("h2", "Feasibility Overview"))
A(("body", "A feasibility study was carried out across technical, economic, and operational dimensions before development began."))
A(("caption", "Table 3.1 Feasibility Overview"))
A(("table", 8))
A(("h2", "System Architecture"))
A(("body", "SysWizard follows a three-tier architecture, shown in Figure 3.2. The browser tier contains the React user interface components, the authentication and progress service backed by localStorage, the topic registry compiled into the application bundle, and the canvas animation engine. The server tier is the Next.js App Router: a root page that hydrates the client application and a single API route (/api/ai) that hosts the tutor logic, including question classification and prompt assembly. The external tier consists of the large language model endpoint accessed through a self-contained OpenAI-compatible client, and Vercel's edge network that serves the application globally. Topic viewing is entirely client-side, so the animation engine never performs network calls; only the tutor panel invokes the server route."))
A(("caption", "Figure 3.2 System Architecture of SysWizard"))
A(("figure", "fig-architecture.png"))
A(("h2", "Multi-Stage Animation Pipeline"))
A(("body", "The animation engine is the technical heart of the system, and its design answers the core problem identified in Chapter 1: showing every intermediate process. When a topic is opened, the engine resolves it into an explicit pipeline. Approximately 150 topics carry hand-authored pipelines that name the real entities of that architecture, such as Browser, DNS, TCP/TLS, API Gateway, Controller, Service Layer, Database, and Cache for the HTTP and REST APIs topic; remaining topics derive a sensible six-stage chain automatically from their step content. A layout builder then places the entities using one of eight patterns, including linear and bidirectional flows, trees, rings, meshes, triangles, comparisons, and vertical chains, and connects them with labelled arrows. A step builder generates the ten-step narrative, and the render loop highlights the active stage while dispatching data packets that ripple hop-by-hop through the chain so that the learner literally watches a request traverse the system. Figure 3.3 shows the pipeline architecture, and the flow works as follows:"))
A(("caption", "Figure 3.3 Multi-Stage Animation Pipeline Architecture"))
A(("figure", "fig-pipeline.png"))
A(("body", "The pipeline works in the following steps:"))
A(("num", "1.  Topic selection supplies the topic identifier and its structured content to the engine."))
A(("num", "2.  The pipeline resolver loads an explicit registry pipeline for the topic if one exists, or derives a default pipeline from the topic's how-it-works steps."))
A(("num", "3.  The layout builder positions five to nine entities on the canvas using the pattern best suited to the architecture, from linear to ring to mesh."))
A(("num", "4.  Entity and connection objects are created with typed node classes for servers, clients, databases, caches, gateways, and load balancers."))
A(("num", "5.  The step builder produces ten narrative steps: an overview, one step per pipeline stage, key concepts, trade-offs, real-world usage, and a summary."))
A(("num", "6.  The requestAnimationFrame loop renders at sixty frames per second, highlighting the active stage and animating multi-hop packets between entities."))
A(("h2", "Sequence of Operation"))
A(("body", "Figure 3.4 traces the two central interactions. In the animation flow, the learner selects a topic; the page component renders the topic detail view; the detail view calls the animation engine, which resolves the pipeline and returns ten ready steps; the learner presses play, and the render loop animates the canvas and synchronized step description. In the tutoring flow, the learner submits a question; the AI route classifies the question as quick or architectural; for complex questions it enables chain-of-thought reasoning before calling the language model, while quick questions skip reasoning for low latency; the answer streams back into the Rishi panel formatted in Markdown. This sequence demonstrates that animation never blocks tutoring and that both share the topic context."))
A(("caption", "Figure 3.4 Sequence Diagram of Animation and AI Tutoring"))
A(("figure", "fig-sequence.png"))
A(("body", "This diagram clearly demonstrates the separation of concerns:"))
A(("bullet", "Animation is entirely client-side, so topic viewing works instantly and even offline once loaded."))
A(("bullet", "AI tutoring is a single server round-trip whose depth adapts to the question."))
A(("h2", "Workflow Behavior Model"))
A(("body", "Figure 3.5 models learner behavior across a full session. After login, the learner browses or searches, opens a topic, watches the animation, and studies the notes. The decision point on questions routes to the AI tutor and back to study, keeping the learner inside one flow. Completion leads to a practice decision: the Game Arena, the Design Generator, or another topic, and finally session end. The loop structure reflects how placement preparation actually happens, in short, repeated cycles rather than one long reading pass."))
A(("caption", "Figure 3.5 Activity Diagram of User Interaction"))
A(("figure", "fig-activity.png"))
A(("h2", "Database Schema"))
A(("body", "SysWizard deliberately keeps persistence lightweight. The learner's data model, shown in Figure 3.6, has three localStorage-backed entities: User, which stores the name, email, and password of each account created on that device; Session, which holds the currently signed-in identity; and Progress, which records the set of completed topic identifiers and timestamps. A Topic entity represents registry content, and a Category entity groups topics with an id, name, icon, and level. A Prisma schema with a server-side User model is included for future migration to cloud accounts, but the production system does not require it."))
A(("caption", "Figure 3.6 Entity Relationship Diagram of SysWizard"))
A(("figure", "fig-erd.png"))
A(("body", "The ER model ensures:"))
A(("bullet", "Privacy: credentials never leave the learner's device, as no server-side account store exists."))
A(("bullet", "Simplicity: completion state is a set of topic ids, making progress logic trivial and corruption-proof."))
A(("bullet", "A migration path: the Prisma schema mirrors the localStorage User shape, so moving to server accounts requires no data model redesign."))
A(("h2", "User Interface Implementation"))
A(("body", "The interface follows a dark, glassmorphic design language with a purple-orange gradient system, the Outfit typeface for text and JetBrains Mono for code, and subtle motion throughout. Six screenshots document the experience. Figure 3.7 shows the welcome screen with its split layout, animated branding, and login or sign-up form. Figure 3.8 shows the home screen: a hero with live statistics (206 topics, completed count, 13 categories), category and difficulty filters, and the searchable topic grid. Figure 3.9 shows a topic in mid-animation: the canvas renders the resolved pipeline with the active stages glowing, while the playback bar offers ten step indicators plus play, restart, and speed controls, and the synchronized step description sits directly beneath. Figure 3.10 shows the Rishi panel answering a question about the content delivery network topic with the topic as context. Figure 3.11 shows the Game Arena lobby with its mini-games and best scores, and Figure 3.12 shows the Design Generator producing an architecture blueprint from a one-line product idea."))
A(("caption", "Figure 3.7 Welcome Screen UI Screenshot"))
A(("figure", "ui-auth-screen.png"))
A(("caption", "Figure 3.8 Home Screen UI Screenshot"))
A(("figure", "ui-home-grid.png"))
A(("caption", "Figure 3.9 Topic Detail with Live Animation"))
A(("figure", "ui-topic-animation.png"))
A(("caption", "Figure 3.10 Rishi AI Tutor Panel"))
A(("figure", "ui-ai-tutor.png"))
A(("caption", "Figure 3.11 Game Arena Mini-Games"))
A(("figure", "ui-game-arena.png"))
A(("caption", "Figure 3.12 Design Generator with Generated Blueprint"))
A(("figure", "ui-design-generator.png"))
A(("body", "Interface features include:"))
A(("bullet", "Responsive single-column to four-column topic grids with safe touch targets on mobile."))
A(("bullet", "Consistent playback idiom, play, pause, previous, next, restart, and speed, familiar from video players."))
A(("bullet", "Live progress feedback through the sidebar ring, per-category counters, and per-topic check marks."))
A(("h2", "Code-Level Implementation"))
A(("body", "Three excerpts illustrate the implementation at its key points. Figure 3.13 shows the topic registry: thirteen category modules are composed into a single array, and a flattening function attaches category metadata to every topic, producing the 206-topic catalogue that the rest of the application consumes. Figure 3.14 shows the animation engine core: the multi-hop packet function that walks a packet from entity to entity so that data visibly traverses every intermediate stage, together with a sample explicit pipeline definition. Figure 3.15 shows the AI tutor endpoint: question classification decides whether reasoning is enabled, the last sixteen messages and the topic-aware system prompt are assembled, and the response is returned with its model and reasoning flag."))
A(("caption", "Figure 3.13 Topic Registry Module Setup"))
A(("figure", "fig-code-registry.png"))
A(("caption", "Figure 3.14 Multi-Hop Packet Animation Engine"))
A(("figure", "fig-code-engine.png"))
A(("caption", "Figure 3.15 AI Tutor API Endpoint"))
A(("figure", "fig-code-api.png"))
A(("h2", "Benefits of Proposed System"))
A(("caption", "Table 3.2 Benefits of the Proposed System"))
A(("table", 19))
A(("body", "The principal benefit is that SysWizard makes the invisible middle of every architecture visible, animated, and repeatable."))
A(("h2", "Operational Summary"))
A(("body", "The entire process can be summarized:"))
A(("bullet", "A learner signs up in seconds and lands on a searchable library of 206 topics."))
A(("bullet", "Opening a topic compiles its pipeline, entities, and steps and starts the animation on demand."))
A(("bullet", "The learner steps through ten stages, consults the notes, and questions the tutor without leaving the page."))
A(("bullet", "Completion is recorded, progress advances, and practice games consolidate what was learned."))
A(("body", "This end-to-end flow ensures that every minute of study happens inside a single, coherent, visually grounded environment."))

# ============ CHAPTER 4 ============
MODULES = [
    ("Authentication & Progress Tracking",
     "Handles learner identity and achievement: sign-up and login against browser-local storage, session persistence across reloads, per-topic completion toggling, and the aggregate progress ring and category counters shown in the sidebar.",
     ["Sign-up with name, email, and password validation",
      "Login, logout, and session restore on reload",
      "Per-topic completion toggle with progress ring and per-category counts"]),
    ("Topic Registry & Content",
     "The knowledge corpus: 206 topics across 13 categories, each defined as a typed object with overview, step-by-step explanation, key concepts, trade-offs, a runnable code example, and interview tips. Category modules compose into one registry that flattens into the catalogue consumed by the UI.",
     ["206 typed topic objects in 13 category modules, over 12,000 lines of content",
      "Flattening API that attaches category and level metadata to each topic",
      "Search across titles, descriptions, and tags, plus category and level filters"]),
    ("Canvas Animation Engine",
     "The visualization core: a requestAnimationFrame renderer with typed entity classes (servers, clients, databases, caches, gateways, load balancers), arrow connections, and data packets. The engine resolves each topic into a pipeline of five to nine entities using approximately 150 hand-authored pipelines and eight layout patterns, then animates multi-hop packet flow through the ten narrative steps.",
     ["Pipeline resolution: explicit registry pipelines or derived defaults, eight layout patterns",
      "Multi-hop packet animation that ripples through every intermediate entity",
      "Ten-step narrative with highlighting, ambient motion, and playback control at 0.25x to 3x speed"]),
    ("Topic Detail & Study Notes",
     "The reading experience beneath every animation: the step description synchronized with playback, plus six content tabs (Learn, Request Flow, Data Flow, Caching, Deep Analysis, Interview) that present the registry content with styled tables, code, and checklists.",
     ["Synchronized step description and architecture diagram per topic",
      "Six study tabs generated from the structured content model",
      "Step navigation bar, mark-complete control, and presentation mode"]),
    ("AI Tutor (Rishi)",
     "The doubt-solving layer: a chat panel that sends the last sixteen messages plus a topic-aware system prompt to the server route, which classifies each question, enables chain-of-thought reasoning for architectural questions, disables it for quick factual ones, and renders the Markdown answer inline.",
     ["Adaptive chain-of-thought: reasoning enabled for design and compare questions, off for quick lookups",
      "Topic-aware context injection and sixteen-message conversation memory",
      "Streaming-quality Markdown rendering of code blocks and lists"]),
    ("Game Arena & Design Generator",
     "The practice layer: three mini-games that replay registry content as quiz-style challenges, converting passive revision into active recall, and a guided walkthrough that steps the learner through designing a system from requirements to architecture, with the option to send the resulting design to Rishi for critique.",
     ["Three mini-games covering topic recognition and concepts",
      "Step-by-step guided design flow with architecture assembly from learned components",
      "Hand-off to the AI tutor for evaluation of generated designs"]),
    ("Search & Navigation",
     "The discovery layer: a sidebar with a quick search box, category list with completion counters, and level filters, plus the home view's category tab strip, ensuring the 206-topic library stays navigable.",
     ["Instant keyword search across all topic metadata",
      "Category navigation with per-category progress",
      "Difficulty level filtering across the whole library"]),
]
MODULE_SHORT = {
    "Authentication & Progress Tracking": "Local accounts, sessions, and per-topic completion with a progress ring.",
    "Topic Registry & Content": "206 typed topics across 13 categories with full study content.",
    "Canvas Animation Engine": "Multi-stage pipeline renderer with eight layouts and packet flow.",
    "Topic Detail & Study Notes": "Six-tab study experience synchronized with the animation.",
    "AI Tutor (Rishi)": "Topic-aware chat with adaptive chain-of-thought reasoning.",
    "Game Arena & Design Generator": "Three revision mini-games and a guided design walkthrough.",
    "Search & Navigation": "Keyword search, category filters, and level filters across the library.",
}
PROGRESS_ROWS = [
    ("1 – 2", "01/09/2026 – 14/09/2026",
     "Frontend: project scaffolding in Next.js 16 with TypeScript, design system (colors, typography, glassmorphism), welcome and authentication screens.\nBackend: none.",
     "14/09/2026: working login and signup flow with local sessions."),
    ("3 – 4", "15/09/2026 – 28/09/2026",
     "Frontend: sidebar with categories and search, home topic grid with cards and filters.\nBackend: topic registry with the initial 64 topics across 10 categories.",
     "28/09/2026: complete browsable library with category counters."),
    ("5 – 6", "29/09/2026 – 12/10/2026",
     "Frontend: topic detail page with six study tabs and playback controls.\nBackend: canvas animation engine ported and rebuilt in TypeScript with entity classes.",
     "12/10/2026: step animations playing for every topic."),
    ("7 – 8", "13/10/2026 – 26/10/2026",
     "Frontend: AI panel UI with Markdown rendering.\nBackend: AI tutor API route with system prompt and conversation context.",
     "26/10/2026: tutor answering questions grounded in the open topic."),
    ("9 – 10", "27/10/2026 – 09/11/2026",
     "Frontend: Game Arena with three mini-games and the Design Generator.\nBackend: adaptive chain-of-thought classification added to the tutor.",
     "09/11/2026: games playable and tutor depth adapting per question."),
    ("11 – 12", "10/11/2026 – 05/12/2026",
     "Frontend: 142 new topics across full-stack, software engineering, and expanded design categories, raising coverage to 206 topics.\nBackend: engine upgraded to explicit multi-stage pipelines (5 to 9 entities, 8 layouts, multi-hop packets).\nTesting: end-to-end browser verification, then deployment to Vercel.",
     "05/12/2026: production deployment verified, all flows green."),
]

A(("h1", "Modules / Functionality / Work Progress Status"))
A(("h2", "Introduction"))
A(("body", "This chapter describes the core modules developed in the SysWizard system along with their functionalities, work completion status, and testing progress. The system is divided along its defining concerns: identity and progress, content, visualization, and tutoring, with discovery and practice modules completing the experience."))
A(("h2", "List of Modules and Functional Description"))
A(("body", "The system consists of the following main modules:"))
A(("caption", "Table 4.1 Modules & Functionality Summary"))
A(("table", 20))
for name, desc, fns in MODULES:
    A(("h3", name))
    A(("body", desc))
    A(("body", "Key functionalities:"))
    for f in fns:
        A(("bullet", f))
    A(("body", "Status: fully implemented and verified through end-to-end browser testing of signup, browsing, animation playback, tutoring, gaming, and progress flows."))
A(("h2", "Work Progress Status Table"))
A(("body", "The current implementation status is summarized below:"))
A(("caption", "Table 4.2 Work Progress Status of SysWizard"))
A(("table", 21))
A(("body", "All seven modules are complete, integrated, and deployed; the project concluded on schedule with full functionality verified in the production environment."))

# ============ CHAPTER 5 ============
A(("h1", "Conclusion And Future Scope"))
A(("side", "Conclusion"))
A(("body", "The project SysWizard successfully addresses the core weakness of system design education: static resources that show only the endpoints of an architecture while hiding the intermediate processes where understanding actually forms. Where a textbook offers a two-box diagram, SysWizard animates the complete path, five to nine real entities per topic, connected by labelled arrows, with data packets that ripple through every hop in a ten-step, learner-controlled narrative."))
A(("body", "The delivered system is substantial and measurable: 206 topics across 13 categories spanning system design, full-stack web development, and software engineering, more than 12,000 lines of curated topic content, and an animation engine of approximately 3,600 lines built on Next.js 16, TypeScript 5, and Tailwind CSS 4. The integrated AI tutor answers with adaptive chain-of-thought reasoning grounded in the topic being viewed, responding to quick factual questions typically within two seconds. The platform is deployed in production at syswizard.vercel.app, with source code version-controlled on GitHub at https://github.com/Rishabh01487/SysWizard, and every core flow, authentication, browsing, animation playback, tutoring, gaming, and progress tracking, was verified end-to-end in the browser before release."))
A(("body", "By implementing the segmenting, signaling, and contiguity principles of multimedia learning research directly as interface features, SysWizard converts the passive reading of architecture into the active watching and steering of architecture, at zero cost to the learner."))
A(("side", "Future Scope"))
A(("body", "Although SysWizard shows promising outcomes, there are multiple enhancements planned:"))
A(("bullet", "Cloud accounts and synchronisation. Server-side accounts with the existing Prisma schema would let progress follow the learner across devices, backed by a hosted database."))
A(("bullet", "Spaced repetition review. Scheduling completed topics for periodic replay in the Game Arena would convert the existing tracker into an evidence-based revision system."))
A(("bullet", "Voice narration and offline mode. Extending the existing presentation feature with synchronized narration, and registering the app as a Progressive Web App for offline study, are both natural next steps on the current stack."))
A(("bullet", "Collaborative classrooms. Shared sessions in which an instructor steers the animation and learners follow would turn SysWizard into a live teaching aid."))
A(("bullet", "Expanded practice. Question banks per topic with interview-style grading by the AI tutor would deepen the placement-preparation value."))
A(("bullet", "Multilingual content. Translating the topic corpus would widen access for learners more comfortable in regional languages."))
A(("body", "In the long term, SysWizard is positioned to grow from a study aid into a complete, visually oriented curriculum platform for software engineering education."))

# ============ CHAPTER 6 ============
REFS = [
    "R. E. Mayer, Multimedia Learning, 2nd ed. Cambridge, UK: Cambridge University Press, 2009.",
    "A. Paivio, Mind and Its Evolution: A Dual Coding Theoretical Approach. Mahwah, NJ, USA: Lawrence Erlbaum Associates, 2007.",
    "M. Kleppmann, Designing Data-Intensive Applications: The Big Ideas Behind Reliable, Scalable, and Maintainable Systems. Sebastopol, CA, USA: O'Reilly Media, 2017.",
    "D. Martin, \u201CSystem Design Primer,\u201D GitHub repository, 2024. [Online]. Available: https://github.com/donnemartin/system-design-primer. [Accessed: Dec. 2026].",
    "Educative Inc., \u201CGrokking the System Design Interview,\u201D 2024. [Online]. Available: https://www.educative.io/courses/grokking-the-system-design-interview. [Accessed: Dec. 2026].",
    "A. Xu, System Design Interview: An Insider's Guide. Independently published, 2020; and ByteByteGo, \u201CSystem Design Newsletter,\u201D 2024. [Online]. Available: https://bytebytego.com. [Accessed: Dec. 2026].",
    "Vercel Inc., \u201CNext.js Documentation,\u201D 2026. [Online]. Available: https://nextjs.org/docs. [Accessed: Dec. 2026].",
    "Meta Platforms, Inc., \u201CReact Documentation,\u201D 2026. [Online]. Available: https://react.dev. [Accessed: Dec. 2026].",
    "Microsoft Corporation, \u201CTypeScript Documentation,\u201D 2026. [Online]. Available: https://www.typescriptlang.org/docs. [Accessed: Dec. 2026].",
    "Tailwind Labs, \u201CTailwind CSS Documentation,\u201D 2026. [Online]. Available: https://tailwindcss.com/docs. [Accessed: Dec. 2026].",
    "shadcn, \u201Cshadcn/ui: Beautifully Designed Components,\u201D 2026. [Online]. Available: https://ui.shadcn.com. [Accessed: Dec. 2026].",
    "Mozilla Foundation, \u201CCanvas API,\u201D MDN Web Docs, 2026. [Online]. Available: https://developer.mozilla.org/en-US/docs/Web/API/Canvas_API. [Accessed: Dec. 2026].",
]
A(("h1", "References"))
A(("body", "The sources below are cited in the text by the bracketed numbers shown, in the order of their first appearance, and are listed in IEEE reference style."))
for r in REFS:
    A(("ref", r))

# ------------------------------------------------------------------ tables data
T5_ROWS = [
    ["Static text and static two-box diagrams that hide intermediate processes",
     "Five to nine stage animated pipelines in which data packets visibly flow through every intermediate entity"],
    ["Coverage fragmented across books, blogs, videos, and paid courses",
     "206 topics unified across 13 categories spanning system design, full-stack development, and software engineering"],
    ["Passive video lectures with no step-level control",
     "Ten-step animations with play, pause, replay, speed control, and direct step navigation"],
    ["No integrated doubt-solving; learners must switch to an external AI tool and re-explain context",
     "Built-in AI tutor that automatically receives the topic being viewed and answers with adaptive depth"],
    ["No record of what the learner has completed",
     "Per-topic completion tracking with a visual progress ring and gamified revision games"],
    ["Subscription fees for structured content",
     "Completely free, open platform deployed on the web"],
]
T6_ROWS = [
    ("Content format",
     "Grokking: text with static images\nByteByteGo: newsletter, books, static diagrams\nSysWizard: animated 5 to 9 stage pipelines with multi-hop packets"),
    ("Topic coverage",
     "Grokking: about 30 system design topics\nByteByteGo: selective system design catalog\nSysWizard: 206 topics across 13 categories including full-stack and software engineering"),
    ("Interactivity",
     "Grokking: read-only\nByteByteGo: read-only with some quizzes\nSysWizard: 10-step playback with play, pause, replay, speed 0.25x to 3x, and direct step jumps"),
    ("AI tutor",
     "Grokking: none\nByteByteGo: none\nSysWizard: built-in tutor with topic context and adaptive chain-of-thought"),
    ("Progress tracking",
     "Grokking: none\nByteByteGo: none\nSysWizard: per-topic completion with progress ring and revision games"),
    ("Cost",
     "Grokking: paid subscription\nByteByteGo: freemium\nSysWizard: free, deployed on the web"),
]
T8_ROWS = [
    ("Technical", "All tools are mature and freely available: Next.js 16 and React 19 for the application, the HTML Canvas API for animation, TypeScript for type safety, and any OpenAI-compatible endpoint for tutoring. The development environment and deployment target (Vercel) both support the stack natively."),
    ("Economic", "Development cost is effectively zero: the stack is open source, topic content is original, and hosting uses the free tiers of GitHub and Vercel. The AI tutor requires only a lightweight API key. There are no per-user server costs because progress is stored client-side."),
    ("Operational", "The system is a website requiring no installation, works on any modern browser, and matches behavior learners already know from video players. Adoption requires only a URL, which makes classroom and self-study use immediate."),
]
T19_ROWS = [
    ["Static diagrams show only start and end points",
     "Animated pipelines of five to nine entities with hop-by-hop packet motion"],
    ["Learner must mentally simulate timing and flow",
     "Ten synchronized steps with the active stage highlighted in real time"],
    ["Separate tools for notes, diagrams, and questions",
     "Animation, notes, code, and tutor in one contiguous flow"],
    ["Generic AI answers that lack study context",
     "Tutor answers grounded in the exact topic being viewed"],
    ["No record of progress across dozens of topics",
     "Completion tracking, progress ring, and category counters"],
    ["Cost barriers for structured content",
     "Free platform with open source stack and serverless hosting"],
]
FIG_FOR_TABLE = {
    7: "fig-usecase.png", 9: "fig-architecture.png", 10: "fig-pipeline.png",
    11: "fig-sequence.png", 12: "fig-activity.png", 13: "fig-erd.png",
    14: "ui-auth-screen.png", 15: "ui-home-grid.png",
    16: "fig-code-registry.png", 17: "fig-code-engine.png", 18: "fig-code-api.png",
}
LOF_TITLES = [
    "Use Case Diagram of SysWizard",
    "System Architecture of SysWizard",
    "Multi-Stage Animation Pipeline Architecture",
    "Sequence Diagram of Animation and AI Tutoring",
    "Activity Diagram of User Interaction",
    "Entity Relationship Diagram of SysWizard",
    "Welcome Screen UI Screenshot",
    "Home Screen UI Screenshot",
    "Topic Detail with Live Animation",
    "Rishi AI Tutor Panel",
    "Game Arena Mini-Games",
    "Design Generator with Generated Blueprint",
    "Topic Registry Module Setup",
    "Multi-Hop Packet Animation Engine",
    "AI Tutor API Endpoint",
]
LOT_TITLES = [
    "Advantages of the Proposed System",
    "Comparative Evaluation of Grokking, ByteByteGo, and SysWizard",
    "Feasibility Overview",
    "Benefits of the Proposed System",
    "Modules & Functionality Summary",
    "Work Progress Status of SysWizard",
]

# ------------------------------------------------------------------ main fill
def main(pages=None):
    doc = Document(TEMPLATE)
    tables = doc.tables  # 0..21 in document order

    # ---------- prototypes ----------
    protos = {}
    for p in doc.paragraphs:
        st = p.style.name if p.style else ""
        if st == "Heading 1" and "h1" not in protos: protos["h1"] = p._p
        elif st == "Heading 2" and "h2" not in protos: protos["h2"] = p._p
        elif st == "Heading 3" and "h3" not in protos: protos["h3"] = p._p
        elif st == "Side Heading" and "side" not in protos: protos["side"] = p._p
        elif st == "Body Text" and "body" not in protos: protos["body"] = p._p
        elif st == "List Bullet" and "bullet" not in protos: protos["bullet"] = p._p
        elif st == "List Number" and "num" not in protos: protos["num"] = p._p
        elif st == "Caption" and "caption" not in protos: protos["caption"] = p._p
        elif st == "Reference" and "ref" not in protos: protos["ref"] = p._p
    assert all(k in protos for k in
               ["h1", "h2", "h3", "side", "body", "bullet", "num", "caption", "ref"]), \
        f"missing protos: {[k for k in ['h1','h2','h3','side','body','bullet','num','caption','ref'] if k not in protos]}"
    # numbered items: use Body Text proto + hanging indent (avoid shared numbering)
    protos["num"] = protos["body"]
    make = make_para_factory(protos)

    # ---------- cover ----------
    # The template's first section (roman page I) is authored as ONE page in
    # Word: cover text + emblems + the "Submitted By / Under The Supervision
    # of" table.  LibreOffice's rendering of the stock spacing is ~85pt taller
    # than the text area, which spills the table onto a second page.  Compress
    # the cover (emblems at 80%, tighter exact-line spacing, slimmer table
    # rows) so the whole section fits on page 1, as in the template.
    for p in doc.paragraphs:
        if p.style and p.style.name == "Cover":
            t = p.text
            if "[Project Name]" in t:
                set_para_text(p, "A Project/Dissertation Final Report On \u2018" + TITLE + "\u2019")
            elif "SESSION" in t:
                set_para_text(p, "SESSION (2025-2026)")

    def tune_cover_para(para, line=None, before=None, after=None):
        ppr = para._p.find(qn("w:pPr"))
        if ppr is None:
            ppr = OxmlElement("w:pPr"); para._p.insert(0, ppr)
        sp = ppr.find(qn("w:spacing"))
        if sp is None:
            sp = OxmlElement("w:spacing"); ppr.append(sp)
        if line is not None:
            sp.set(qn("w:line"), str(line))
            sp.set(qn("w:lineRule"), "exact")
        if before is not None: sp.set(qn("w:before"), str(before))
        if after is not None: sp.set(qn("w:after"), str(after))

    # emblems (the only inline shapes at this point) -> 80%
    for shp in doc.inline_shapes:
        shp.width = Emu(int(shp.width * 0.8))
        shp.height = Emu(int(shp.height * 0.8))

    # tighter exact-line spacing on the cover paragraphs
    for p in doc.paragraphs:
        if not (p.style and p.style.name == "Cover") or not p.text.strip():
            continue
        t = p.text
        if "A Project/Dissertation" in t:
            tune_cover_para(p, line=600, before=60)
        elif "Submitted in partial" in t:
            tune_cover_para(p, line=500)
        elif "for the award of degree" in t:
            tune_cover_para(p, line=500)
        elif "BACHELOR OF TECHNOLOGY" in t:
            tune_cover_para(p, line=560, before=80, after=40)
        elif "ABDUL KALAM" in t:
            tune_cover_para(p, line=460, before=20, after=60)
        elif "SESSION" in t:
            tune_cover_para(p, line=460, after=40)

    # cover table 0 (fits on page 1 together with the cover, as in the
    # template's first section)
    t0 = tables[0]
    lc, rc = t0.rows[0].cells
    fill_cell(lc, "Submitted By :\nGroup Members\u2019 Names\n" +
              "\n".join(f"{i+1}) {n} ({r})" for i, (n, r) in enumerate(MEMBERS)))
    fill_cell(rc, "Under The Supervision of :\n" + GUIDE + "\n(Assistant Professor)"
              "\nGitHub Repository :\nRishabh01487/SysWizard")
    # keep each member on a single line inside the template's narrow column
    set_cell_paras_font_size(lc, 2, 22)   # 11pt for member lines
    set_cell_paras_font_size(rc, 4, 20)   # 10pt: repo URL stays on one line
    # slimmer Submitted By rows (line 360 exact, after 100)
    for cell in (lc, rc):
        for cp in cell.paragraphs:
            tune_cover_para(cp, line=360, after=100)

    # ---------- front matter ----------
    for p in doc.paragraphs:
        st = p.style.name if p.style else ""
        t = p.text
        if "[Project Name - Full Project Title]" in t:
            set_para_text(p, DECL)
        elif "[Guide Name], [Assistant Professor]" in t:
            set_para_text(p, ACK_P1)
        elif "I am extremely thankful" in t and "Department of" in t:
            set_para_text(p, ACK_P2)
        elif t.strip().startswith("Date:"):
            set_para_text(p, "Date: " + DATE_STR)
        elif "[Write one paragraph" in t:
            set_para_text(p, ABSTRACT)

    # declaration table 1
    t1 = tables[1]
    fill_cell(t1.rows[0].cells[0], "Place: Greater Noida")
    fill_cell(t1.rows[0].cells[1],
              "Group Members\u2019 Names\n" +
              "\n".join(f"{i+1})  {n} ({r})" for i, (n, r) in enumerate(MEMBERS)))

    # ---------- body rebuild ----------
    body_el = doc.element.body
    intro_p = None
    for p in doc.paragraphs:
        if p.style and p.style.name == "Heading 1" and p.text.strip() == "Introduction":
            intro_p = p; break
    assert intro_p is not None, "Introduction heading not found"

    children = list(body_el)
    start_i = children.index(intro_p._p)
    final_sect = children[-1]           # body-level sectPr
    assert final_sect.tag == qn("w:sectPr"), "last body child is not sectPr"

    # data tables to re-insert; figure placeholder tables (7, 9-18) are dropped
    # and replaced by real image paragraphs
    data_table_ids = {5, 6, 8, 19, 20, 21}
    body_tables = {i: tables[i]._tbl for i in data_table_ids}
    # remove everything in rebuild range
    for el in children[start_i:-1]:
        body_el.remove(el)

    # spacer paragraph proto (empty body text)
    spacer_proto = make("body", "")

    def insert(el):
        final_sect.addprevious(el)

    from docx.text.paragraph import Paragraph as DxParagraph
    for op, val in OPS:
        if op == "table":
            insert(body_tables[val])
            insert(copy.deepcopy(spacer_proto))
        elif op == "figure":
            p = make("body", "")
            para = DxParagraph(p, doc)
            for r in list(para.runs):
                r._element.getparent().remove(r._element)
            run = para.add_run()
            iw, ih = IMG_DIMS[val]
            w = min(6.1, 6.5 * iw / ih)
            run.add_picture(f"{ASSETS}/{val}", width=Inches(w))
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            insert(p)
        else:
            hang = (op == "num")
            insert(make(op, val, hang=hang))

    # ---------- fill data tables ----------
    def pad_rows(tbl, want_rows):
        have = len(tbl.rows)
        while have < want_rows:
            add_row(tbl); have += 1

    t5 = tables[5]                       # Advantages 1.1
    fill_cell(t5.rows[0].cells[0], "Existing Systems", align_center=True)
    fill_cell(t5.rows[0].cells[1], "SysWizard", align_center=True)
    pad_rows(t5, 1 + len(T5_ROWS))
    for i, (a, b) in enumerate(T5_ROWS, start=1):
        fill_cell(t5.rows[i].cells[0], a); fill_cell(t5.rows[i].cells[1], b)

    t6 = tables[6]                       # Comparative 2.1
    pad_rows(t6, 1 + len(T6_ROWS))
    for i, (cat, cmp_) in enumerate(T6_ROWS, start=1):
        fill_cell(t6.rows[i].cells[0], cat); fill_cell(t6.rows[i].cells[1], cmp_)

    t8 = tables[8]                       # Feasibility 3.1
    for i, (k, v) in enumerate(T8_ROWS, start=1):
        fill_cell(t8.rows[i].cells[0], k); fill_cell(t8.rows[i].cells[1], v)

    t19 = tables[19]                     # Benefits 3.2
    fill_cell(t19.rows[0].cells[0], "Existing Systems", align_center=True)
    fill_cell(t19.rows[0].cells[1], "SysWizard", align_center=True)
    pad_rows(t19, 1 + len(T19_ROWS))
    for i, (a, b) in enumerate(T19_ROWS, start=1):
        fill_cell(t19.rows[i].cells[0], a); fill_cell(t19.rows[i].cells[1], b)

    t20 = tables[20]                     # Modules 4.1
    for i, (name, _d, _f) in enumerate(MODULES, start=1):
        fill_cell(t20.rows[i].cells[0], name)
        fill_cell(t20.rows[i].cells[1], MODULE_SHORT[name])

    t21 = tables[21]                     # Progress 4.2
    for i, (wk, dur, tasks, rev) in enumerate(PROGRESS_ROWS, start=1):
        fill_cell(t21.rows[i].cells[0], wk)
        fill_cell(t21.rows[i].cells[1], dur)
        fill_cell(t21.rows[i].cells[2], tasks)
        fill_cell(t21.rows[i].cells[3], rev)

    # figures were inserted as image paragraphs during the rebuild;
    # nothing to do here for tables 7, 9-18 (they were removed)

    # ---------- LOF / LOT titles ----------
    t3 = tables[3]                       # List of Figures
    pad_rows(t3, 1 + len(LOF_TITLES))    # template ships 11 rows; need 15
    for i, title in enumerate(LOF_TITLES, start=1):
        fill_cell(t3.rows[i].cells[0], str(i))
        fill_cell(t3.rows[i].cells[1], f"Figure 3.{i}")
        fill_cell(t3.rows[i].cells[2], title)
    t4 = tables[4]                       # List of Tables
    lot_nos = ["Table 1.1", "Table 2.1", "Table 3.1", "Table 3.2", "Table 4.1", "Table 4.2"]
    for i, title in enumerate(LOT_TITLES, start=1):
        fill_cell(t4.rows[i].cells[1], lot_nos[i-1])
        fill_cell(t4.rows[i].cells[2], title)

    # ---------- page numbers (pass 2) ----------
    if pages:
        t2 = tables[2]                   # TOC
        for i, rng in enumerate(pages["chapters"], start=1):
            fill_cell(t2.rows[i].cells[2], rng)
        for i in range(1, 1 + len(LOF_TITLES)):
            fill_cell(t3.rows[i].cells[3], str(pages["figures"][str(i)]))
        for i in range(1, 7):
            fill_cell(t4.rows[i].cells[3], str(pages["tables"][str(i)]))
    else:
        # placeholders so pass-1 layout approximates final
        for i in range(1, len(t2r := tables[2].rows)):
            fill_cell(tables[2].rows[i].cells[2], "00")
        for i in range(1, 1 + len(LOF_TITLES)):
            fill_cell(t3.rows[i].cells[3], "00")
        for i in range(1, 7):
            fill_cell(t4.rows[i].cells[3], "00")

    # ---------- metadata ----------
    cp = doc.core_properties
    cp.title = TITLE
    cp.author = "Shreya, Esha, Rishabh Gupta, Anshu Singh Yadav"
    cp.subject = "B.Tech Final Project Report (Guide: Dr. Balak Ram)"

    doc.save(OUT_DOCX)
    print("saved", OUT_DOCX)


if __name__ == "__main__":
    pages = None
    if len(sys.argv) > 1 and sys.argv[1] == "--pages":
        with open(sys.argv[2]) as f:
            pages = json.load(f)
    main(pages)
