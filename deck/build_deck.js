const path = require("path");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const {
  FaSearch, FaBrain, FaShieldAlt, FaUsers, FaCheckCircle,
  FaExclamationTriangle, FaLayerGroup, FaChartLine, FaLock, FaRocket,
  FaFilter, FaDatabase, FaFingerprint, FaUserSecret, FaBolt
} = require("react-icons/fa");

function renderIconSvg(IconComponent, color, size) {
  return ReactDOMServer.renderToStaticMarkup(
    React.createElement(IconComponent, { color, size: String(size) })
  );
}

async function iconToBase64Png(IconComponent, color, size = 256) {
  const svg = renderIconSvg(IconComponent, color, size);
  const pngBuffer = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + pngBuffer.toString("base64");
}

// ---------------------------------------------------------------------------
// Palette: "Midnight Executive" base, adapted - deep navy/ink as dominant,
// a focused teal accent for "signal/trust", warm amber/red reserved ONLY for
// warnings/traps (so their appearance always means "be careful here").
// ---------------------------------------------------------------------------
const INK = "151B2E";
const NAVY = "1E2A4A";
const PAPER = "F7F8FA";
const TEAL = "0EA5A0";
const TEAL_DARK = "0B7A76";
const AMBER = "D97B29";
const SLATE = "5B6678";
const SLATE_LIGHT = "8D96A8";
const WHITE = "FFFFFF";
const RED_SOFT = "C24A4A";

async function buildDeck() {
  let pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.3 x 7.5
  pres.author = "Redrob Ranker Team";
  pres.title = "Redrob Ranker — AI Hiring Intelligence";

  const icons = {};
  const iconSpecs = [
    ["search", FaSearch, TEAL],
    ["brain", FaBrain, TEAL],
    ["shield", FaShieldAlt, TEAL],
    ["users", FaUsers, TEAL],
    ["check", FaCheckCircle, TEAL],
    ["warn", FaExclamationTriangle, AMBER],
    ["warn_red", FaExclamationTriangle, RED_SOFT],
    ["layers", FaLayerGroup, TEAL],
    ["chart", FaChartLine, TEAL],
    ["lock", FaLock, TEAL],
    ["rocket", FaRocket, TEAL],
    ["filter", FaFilter, TEAL],
    ["database", FaDatabase, TEAL],
    ["fingerprint", FaFingerprint, TEAL],
    ["usersecret", FaUserSecret, RED_SOFT],
    ["bolt", FaBolt, TEAL],
    ["warn_white", FaExclamationTriangle, WHITE],
    ["check_white", FaCheckCircle, WHITE],
    ["search_white", FaSearch, WHITE],
    ["brain_white", FaBrain, WHITE],
    ["shield_white", FaShieldAlt, WHITE],
    ["chart_white", FaChartLine, WHITE],
    ["users_white", FaUsers, WHITE],
  ];
  for (const [key, Comp, color] of iconSpecs) {
    icons[key] = await iconToBase64Png(Comp, color, 256);
  }

  function iconCircle(slide, iconData, x, y, d, bgColor) {
    slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: bgColor } });
    const pad = d * 0.26;
    slide.addImage({ data: iconData, x: x + pad, y: y + pad, w: d - 2 * pad, h: d - 2 * pad });
  }

  // =========================================================================
  // SLIDE 1 — Title
  // =========================================================================
  {
    let s = pres.addSlide();
    s.background = { color: INK };
    s.addShape(pres.shapes.OVAL, { x: 9.8, y: -1.5, w: 5, h: 5, fill: { color: TEAL, transparency: 92 } });
    s.addShape(pres.shapes.OVAL, { x: 11.2, y: -0.3, w: 3, h: 3, fill: { color: TEAL, transparency: 88 } });

    s.addText("REDROB HACKATHON", {
      x: 0.9, y: 1.5, w: 8, h: 0.4, fontSize: 13, color: TEAL, bold: true, charSpacing: 3, fontFace: "Calibri",
    });
    s.addText("Ranking candidates the way\na great recruiter actually would", {
      x: 0.9, y: 2.0, w: 10.5, h: 2.1, fontSize: 40, color: WHITE, bold: true, fontFace: "Cambria", lineSpacingMultiple: 1.08,
    });
    s.addText(
      "A hybrid scoring system that reads career narrative the way a recruiter does — title and " +
      "job history first, skills list as supporting evidence — instead of matching keywords.",
      { x: 0.9, y: 4.35, w: 9.2, h: 0.9, fontSize: 15, color: "C7CCDA", fontFace: "Calibri", lineSpacingMultiple: 1.25 }
    );

    const stats = [["100,000", "candidates ranked"], ["0", "network calls at rank time"], ["~41s", "end-to-end runtime"]];
    let sx = 0.9;
    for (const [num, label] of stats) {
      s.addText(num, { x: sx, y: 5.7, w: 3.0, h: 0.6, fontSize: 30, color: TEAL, bold: true, fontFace: "Cambria" });
      s.addText(label, { x: sx, y: 6.35, w: 3.0, h: 0.5, fontSize: 12, color: SLATE_LIGHT, fontFace: "Calibri" });
      sx += 3.05;
    }

    s.addNotes(
      "Open with the headline: this isn't a keyword matcher, it reasons about whether the " +
      "candidate's actual career backs up what their skills list claims. All three numbers on " +
      "screen are measured, not estimated."
    );
  }

  // =========================================================================
  // SLIDE 2 — The problem, concretely
  // =========================================================================
  {
    let s = pres.addSlide();
    s.background = { color: PAPER };
    s.addText("Keyword ATS systems get fooled. Easily.", {
      x: 0.7, y: 0.5, w: 11.5, h: 0.7, fontSize: 28, color: INK, bold: true, fontFace: "Cambria",
    });
    s.addText("Recruiters don't hire skills lists — they hire people whose actual work backs up what's on the page.", {
      x: 0.7, y: 1.18, w: 11, h: 0.5, fontSize: 14, color: SLATE, fontFace: "Calibri",
    });

    const colW = 5.55, colY = 2.05, colH = 4.7, leftX = 0.7, rightX = 7.05;

    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: leftX, y: colY, w: colW, h: colH, rectRadius: 0.08, fill: { color: WHITE },
      shadow: { type: "outer", color: "000000", blur: 8, offset: 3, angle: 90, opacity: 0.10 },
    });
    iconCircle(s, icons.warn_red, leftX + 0.35, colY + 0.35, 0.55, "FBE9E7");
    s.addText("Looks perfect on keywords", { x: leftX + 1.1, y: colY + 0.32, w: 4.0, h: 0.4, fontSize: 15, bold: true, color: RED_SOFT, fontFace: "Calibri" });
    s.addText("Operations Manager — real candidate in the dataset", { x: leftX + 1.1, y: colY + 0.7, w: 4.2, h: 0.4, fontSize: 10.5, italic: true, color: SLATE_LIGHT, fontFace: "Calibri" });
    s.addText(
      [
        { text: "Skills listed: ", options: { bold: true, color: INK, breakLine: true } },
        { text: "Embeddings, FAISS, RAG, Recommendation Systems, LangChain", options: { color: SLATE, breakLine: true } },
        { text: "", options: { breakLine: true } },
        { text: "In their own words: ", options: { bold: true, color: INK, breakLine: true } },
        { text: "\u201cI've been taking online courses on RAG and vector databases, experimenting with LangChain for side projects...\u201d", options: { italic: true, color: SLATE, breakLine: true } },
        { text: "", options: { breakLine: true } },
        { text: "Career history: ", options: { bold: true, color: INK, breakLine: true } },
        { text: "100% marketing/ops roles. Zero engineering.", options: { color: SLATE } },
      ],
      { x: leftX + 0.35, y: colY + 1.3, w: colW - 0.7, h: colH - 1.6, fontSize: 12.5, fontFace: "Calibri", lineSpacingMultiple: 1.18 }
    );

    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x: rightX, y: colY, w: colW, h: colH, rectRadius: 0.08, fill: { color: WHITE },
      shadow: { type: "outer", color: "000000", blur: 8, offset: 3, angle: 90, opacity: 0.10 },
    });
    iconCircle(s, icons.check, rightX + 0.35, colY + 0.35, 0.55, "DEF5F3");
    s.addText("Doesn't use a single JD buzzword", { x: rightX + 1.1, y: colY + 0.32, w: 4.2, h: 0.4, fontSize: 15, bold: true, color: TEAL_DARK, fontFace: "Calibri" });
    s.addText("Staff ML Engineer @ LinkedIn — also real, also in the dataset", { x: rightX + 1.1, y: colY + 0.7, w: 4.3, h: 0.4, fontSize: 10.5, italic: true, color: SLATE_LIGHT, fontFace: "Calibri" });
    s.addText(
      [
        { text: "Skills listed: ", options: { bold: true, color: INK, breakLine: true } },
        { text: "\u201cVector Representations\u201d, \u201cSearch Infrastructure\u201d, \u201cModel Adaptation\u201d — paraphrased, not buzzwords", options: { color: SLATE, breakLine: true } },
        { text: "", options: { breakLine: true } },
        { text: "Career history: ", options: { bold: true, color: INK, breakLine: true } },
        { text: "\u201cDesigned the ranking layer for the company's flagship product... owned search and discovery end-to-end.\u201d", options: { italic: true, color: SLATE, breakLine: true } },
        { text: "", options: { breakLine: true } },
        { text: "8.0 years experience, Noida-based, exactly the JD's target profile.", options: { color: SLATE } },
      ],
      { x: rightX + 0.35, y: colY + 1.3, w: colW - 0.7, h: colH - 1.6, fontSize: 12.5, fontFace: "Calibri", lineSpacingMultiple: 1.18 }
    );

    s.addText(
      "A pure keyword matcher ranks the left profile higher. Our system ranks the right one #2 out of 100,000 — and the left one #84,643.",
      { x: 0.7, y: 6.85, w: 11.9, h: 0.5, fontSize: 13, color: INK, bold: true, fontFace: "Calibri" }
    );

    s.addNotes(
      "Both profiles are real rows in candidates.jsonl, not constructed examples. The left one " +
      "admits in its own summary text that the AI skills are self-study. The right one is part of " +
      "the 'golden pool' - 8 candidates whose skill lists deliberately paraphrase the JD's " +
      "vocabulary instead of using it literally."
    );
  }

  // =========================================================================
  // SLIDE 3 — What we found in the data (title census)
  // =========================================================================
  {
    let s = pres.addSlide();
    s.background = { color: PAPER };
    s.addText("We read the data before writing a single scoring rule", {
      x: 0.7, y: 0.5, w: 11.9, h: 0.7, fontSize: 26, color: INK, bold: true, fontFace: "Cambria",
    });
    s.addText("Every weight and threshold in this system traces back to something we measured in the 100,000-row dataset, not a guess.", {
      x: 0.7, y: 1.18, w: 11.3, h: 0.5, fontSize: 14, color: SLATE, fontFace: "Calibri",
    });

    s.addChart(pres.charts.BAR, [{
      name: "Candidates",
      labels: ["Core ML / search\ntitle", "Engineering-\nadjacent title", "Unrelated\ntitle", "Other /\nunclassified"],
      values: [1017, 16368, 82595, 20],
    }], {
      x: 0.7, y: 1.95, w: 6.7, h: 4.6, barDir: "col",
      chartColors: [TEAL],
      chartArea: { fill: { color: WHITE }, roundedCorners: true },
      catAxisLabelColor: SLATE, valAxisLabelColor: SLATE, catAxisLabelFontSize: 10,
      valGridLine: { color: "E2E8F0", size: 0.5 }, catGridLine: { style: "none" },
      showValue: true, dataLabelPosition: "outEnd", dataLabelColor: INK, dataLabelFontSize: 11,
      showLegend: false, showTitle: true, title: "100,000 candidates, by title relevance to the role",
      titleFontSize: 12, titleColor: SLATE,
    });

    const callouts = [
      ["83%", "of candidates have a title with no real connection to ML/search engineering", AMBER],
      ["~1%", "have a genuine core ML/AI/search title — this is a needle-in-haystack problem", TEAL_DARK],
      ["5,688", "non-technical-titled candidates list 5+ AI buzzwords as skills anyway", RED_SOFT],
    ];
    let cy = 2.0;
    for (const [num, label, color] of callouts) {
      s.addText(num, { x: 7.75, y: cy, w: 1.7, h: 0.55, fontSize: 26, bold: true, color, fontFace: "Cambria" });
      s.addText(label, { x: 9.45, y: cy + 0.02, w: 3.2, h: 1.0, fontSize: 11.5, color: SLATE, fontFace: "Calibri", lineSpacingMultiple: 1.15 });
      cy += 1.55;
    }

    s.addNotes(
      "This chart is the actual title census from candidates.jsonl. The 83% unrelated figure is " +
      "why title coherence had to be the load-bearing signal in the whole system."
    );
  }

  // =========================================================================
  // SLIDE 4 — Architecture overview
  // =========================================================================
  {
    let s = pres.addSlide();
    s.background = { color: INK };
    s.addShape(pres.shapes.OVAL, { x: -1.5, y: 5.2, w: 4.5, h: 4.5, fill: { color: TEAL, transparency: 93 } });

    s.addText("Six signals, one verdict", { x: 0.7, y: 0.5, w: 9, h: 0.7, fontSize: 28, color: WHITE, bold: true, fontFace: "Cambria" });
    s.addText("Each module is independently testable and produces both a score and a plain-English reason. No single signal decides a candidate's fate alone.", {
      x: 0.7, y: 1.2, w: 11.5, h: 0.5, fontSize: 13.5, color: "C7CCDA", fontFace: "Calibri",
    });

    const modules = [
      ["search_white", "Title Coherence", "Does the actual job match the role? The primary anti-trap signal."],
      ["brain_white", "Skill Relevance", "Proficiency + duration weighted match against 5 JD skill families."],
      ["chart_white", "Semantic Similarity", "TF-IDF/SVD match between career narrative and the JD — catches paraphrased fits."],
      ["check_white", "Career & Logistics Fit", "Experience band, education, location/visa, notice period."],
      ["users_white", "Behavioral Signals", "Availability, responsiveness, platform trust — a multiplier, never a substitute."],
      ["shield_white", "Consistency Guard", "Flags internally-impossible profiles generically, not by ID lookup."],
    ];

    const cw = 3.85, ch = 2.15, gx = 0.25, gy = 0.25;
    let mx = 0.7, my = 2.05;
    for (let i = 0; i < modules.length; i++) {
      const [iconKey, title, desc] = modules[i];
      const col = i % 3, row = Math.floor(i / 3);
      const x = mx + col * (cw + gx), y = my + row * (ch + gy);
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: cw, h: ch, rectRadius: 0.07, fill: { color: NAVY } });
      iconCircle(s, icons[iconKey] || icons.check_white, x + 0.28, y + 0.28, 0.5, TEAL_DARK);
      s.addText(title, { x: x + 0.28, y: y + 0.9, w: cw - 0.55, h: 0.4, fontSize: 14.5, bold: true, color: WHITE, fontFace: "Calibri" });
      s.addText(desc, { x: x + 0.28, y: y + 1.3, w: cw - 0.55, h: 0.78, fontSize: 10.5, color: "AEB6C9", fontFace: "Calibri", lineSpacingMultiple: 1.15 });
    }

    s.addNotes("Walk through these quickly by name - the next slide goes deep on why the combination isn't a simple weighted sum.");
  }

  // =========================================================================
  // SLIDE 5 — The key design decision: gating, not weighted sum
  // =========================================================================
  {
    let s = pres.addSlide();
    s.background = { color: PAPER };
    s.addText("The decision that actually beats keyword stuffing", {
      x: 0.7, y: 0.5, w: 11.7, h: 0.7, fontSize: 26, color: INK, bold: true, fontFace: "Cambria",
    });
    s.addText(
      "Raw skill-match score alone gives buzzword-padded traps 0.55–0.60 against genuine senior ML candidates' 0.93–1.0 — real separation, but not enough if skills are just one weighted term among several.",
      { x: 0.7, y: 1.2, w: 11.7, h: 0.65, fontSize: 13.5, color: SLATE, fontFace: "Calibri", lineSpacingMultiple: 1.2 }
    );

    const fcY = 2.15, fcH = 2.0, fcW = 11.9;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.7, y: fcY, w: fcW, h: fcH, rectRadius: 0.07, fill: { color: "FBE9E7" } });
    s.addText("✗  Rejected: weighted sum", { x: 1.0, y: fcY + 0.2, w: 6, h: 0.4, fontSize: 14, bold: true, color: RED_SOFT, fontFace: "Calibri" });
    s.addText("score = 0.25·title + 0.30·skills + 0.20·semantic + 0.25·career", { x: 1.0, y: fcY + 0.65, w: fcW - 0.6, h: 0.5, fontSize: 15, color: INK, fontFace: "Courier New" });
    s.addText("A trap candidate's high skill (0.58) and decent career-fit scores can still add up to enough to threaten top-100 placement, even with a near-zero title score — title is just 1 of 4 terms.", {
      x: 1.0, y: fcY + 1.15, w: fcW - 0.6, h: 0.75, fontSize: 12, color: "7A3B36", fontFace: "Calibri", lineSpacingMultiple: 1.2,
    });

    const fc2Y = fcY + fcH + 0.3;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.7, y: fc2Y, w: fcW, h: fcH + 0.25, rectRadius: 0.07, fill: { color: "DEF5F3" } });
    s.addText("✓  Shipped: title as a gate, not just a term", { x: 1.0, y: fc2Y + 0.2, w: 7, h: 0.4, fontSize: 14, bold: true, color: TEAL_DARK, fontFace: "Calibri" });
    s.addText("score = 0.25·title + 0.30·(skills·gate) + 0.20·(semantic·gate) + 0.25·career", { x: 1.0, y: fc2Y + 0.65, w: fcW - 0.6, h: 0.5, fontSize: 15, color: INK, fontFace: "Courier New" });
    s.addText("gate = 0.15 + 0.85 · title_score^0.6      (floor of 0.15, saturates fast)", { x: 1.0, y: fc2Y + 1.13, w: fcW - 0.6, h: 0.4, fontSize: 13, color: TEAL_DARK, fontFace: "Courier New" });
    s.addText("Skill and semantic evidence is only trusted in proportion to how plausible the title already is — mirroring how a recruiter actually reads a resume: title first, skills as supporting evidence.", {
      x: 1.0, y: fc2Y + 1.6, w: fcW - 0.6, h: 0.75, fontSize: 12, color: "1F5F5C", fontFace: "Calibri", lineSpacingMultiple: 1.2,
    });

    s.addNotes(
      "This is the slide to slow down on if a judge asks 'why not just train a model'. The gate " +
      "function has a floor (0.15) so an honest career-transitioner with a real adjacent title " +
      "still gets some skill credit - it's not a hard cutoff, it's a trust calibration."
    );
  }

  // =========================================================================
  // SLIDE 6 — Honeypots / consistency guard
  // =========================================================================
  {
    let s = pres.addSlide();
    s.background = { color: PAPER };
    s.addText("Some profiles are simply impossible", { x: 0.7, y: 0.5, w: 11, h: 0.7, fontSize: 26, color: INK, bold: true, fontFace: "Cambria" });
    s.addText(
      "We found two distinct, zero-overlap patterns of internally-contradictory profiles in the dataset — and built generic consistency checks, not a hardcoded ID list.",
      { x: 0.7, y: 1.2, w: 11.3, h: 0.55, fontSize: 13.5, color: SLATE, fontFace: "Calibri" }
    );

    const cardY = 2.05, cardH = 4.1, cardW = 5.75;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.7, y: cardY, w: cardW, h: cardH, rectRadius: 0.08, fill: { color: WHITE },
      shadow: { type: "outer", color: "000000", blur: 8, offset: 3, angle: 90, opacity: 0.10 } });
    iconCircle(s, icons.fingerprint, 1.05, cardY + 0.35, 0.55, "DEF5F3");
    s.addText("Pattern A — timeline mismatch", { x: 1.8, y: cardY + 0.38, w: 4.4, h: 0.4, fontSize: 15, bold: true, color: INK, fontFace: "Calibri" });
    s.addText("years_of_experience vs. sum of career_history duration", { x: 1.05, y: cardY + 1.0, w: cardW - 0.6, h: 0.4, fontSize: 11, italic: true, color: SLATE_LIGHT, fontFace: "Calibri" });
    s.addText([
      { text: "Example found in the data:", options: { bold: true, color: INK, breakLine: true } },
      { text: "Claims 13.7 years of experience.", options: { color: SLATE, breakLine: true } },
      { text: "Career history sums to 0.9 years.", options: { color: SLATE, breakLine: true } },
      { text: "Ratio: 0.07 — flagged severe.", options: { color: RED_SOFT, bold: true, breakLine: true } },
      { text: "", options: { breakLine: true } },
      { text: "33 candidates with ratio < 0.3 or > 2.0 across the full 100,000-row dataset.", options: { color: SLATE } },
    ], { x: 1.05, y: cardY + 1.55, w: cardW - 0.7, h: 2.3, fontSize: 12.5, fontFace: "Calibri", lineSpacingMultiple: 1.25 });

    const rx = 6.85;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: rx, y: cardY, w: cardW, h: cardH, rectRadius: 0.08, fill: { color: WHITE },
      shadow: { type: "outer", color: "000000", blur: 8, offset: 3, angle: 90, opacity: 0.10 } });
    iconCircle(s, icons.lock, rx + 0.35, cardY + 0.35, 0.55, "DEF5F3");
    s.addText("Pattern B — instant expertise", { x: rx + 1.1, y: cardY + 0.38, w: 4.4, h: 0.4, fontSize: 15, bold: true, color: INK, fontFace: "Calibri" });
    s.addText("'expert' proficiency claimed with near-zero duration", { x: rx + 0.35, y: cardY + 1.0, w: cardW - 0.6, h: 0.4, fontSize: 11, italic: true, color: SLATE_LIGHT, fontFace: "Calibri" });
    s.addText([
      { text: "Example found in the data:", options: { bold: true, color: INK, breakLine: true } },
      { text: "5 skills simultaneously marked", options: { color: SLATE, breakLine: true } },
      { text: "'expert', each used for 0 months.", options: { color: SLATE, breakLine: true } },
      { text: "MLflow, Photoshop, Content Writing...", options: { color: RED_SOFT, bold: true, breakLine: true } },
      { text: "", options: { breakLine: true } },
      { text: "21 candidates with 3+ such skills. Zero overlap with Pattern A.", options: { color: SLATE } },
    ], { x: rx + 0.35, y: cardY + 1.55, w: cardW - 0.7, h: 2.3, fontSize: 12.5, fontFace: "Calibri", lineSpacingMultiple: 1.25 });

    s.addText("Combined: 57 candidates flagged below our consistency threshold — closely matching the brief's documented ~80 honeypots, without ever looking up a candidate ID.", {
      x: 0.7, y: 6.35, w: 11.9, h: 0.6, fontSize: 12.5, bold: true, color: INK, fontFace: "Calibri", lineSpacingMultiple: 1.2,
    });

    s.addNotes(
      "The spec explicitly says you don't need to special-case honeypots - a good ranker should " +
      "fail them naturally. The count we get (57) lines up with their ~80 estimate without curve-fitting to it."
    );
  }

  // =========================================================================
  // SLIDE 7 — Behavioral signals
  // =========================================================================
  {
    let s = pres.addSlide();
    s.background = { color: PAPER };
    s.addText("Perfect on paper, unreachable in practice", { x: 0.7, y: 0.5, w: 10.5, h: 0.7, fontSize: 26, color: INK, bold: true, fontFace: "Cambria" });
    s.addText(
      "The JD is explicit: down-weight disengaged candidates. We treat this as a multiplier on top of fit — never a way for engagement alone to outrank real qualification.",
      { x: 0.7, y: 1.2, w: 11.4, h: 0.6, fontSize: 13.5, color: SLATE, fontFace: "Calibri", lineSpacingMultiple: 1.2 }
    );

    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.7, y: 2.1, w: 11.9, h: 1.3, rectRadius: 0.07, fill: { color: NAVY } });
    s.addText("final_score = fit_score × behavioral_modifier", { x: 1.0, y: 2.28, w: 11.3, h: 0.45, fontSize: 17, color: WHITE, fontFace: "Courier New", bold: true });
    s.addText("modifier = 0.55 + 0.55 · (0.45·availability + 0.35·responsiveness + 0.20·trust)        range ≈ 0.55 – 1.10", {
      x: 1.0, y: 2.82, w: 11.3, h: 0.45, fontSize: 12.5, color: "AEB6C9", fontFace: "Courier New",
    });

    const exY = 3.75, exW = 5.75, exH = 2.85;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.7, y: exY, w: exW, h: exH, rectRadius: 0.08, fill: { color: WHITE },
      shadow: { type: "outer", color: "000000", blur: 8, offset: 3, angle: 90, opacity: 0.10 } });
    s.addText("Staff MLE @ LinkedIn — engaged", { x: 1.0, y: exY + 0.25, w: 5, h: 0.4, fontSize: 14, bold: true, color: TEAL_DARK, fontFace: "Calibri" });
    s.addText([
      { text: "Active 46 days ago", options: { color: SLATE, breakLine: true } },
      { text: "87% recruiter response rate", options: { color: SLATE, breakLine: true } },
      { text: "93% profile completeness", options: { color: SLATE, breakLine: true } },
    ], { x: 1.0, y: exY + 0.75, w: exW - 0.6, h: 1.3, fontSize: 12.5, fontFace: "Calibri", lineSpacingMultiple: 1.3 });
    s.addText("modifier: 1.02×", { x: 1.0, y: exY + exH - 0.55, w: exW - 0.6, h: 0.4, fontSize: 16, bold: true, color: TEAL_DARK, fontFace: "Cambria" });

    const ex2X = 6.85;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: ex2X, y: exY, w: exW, h: exH, rectRadius: 0.08, fill: { color: WHITE },
      shadow: { type: "outer", color: "000000", blur: 8, offset: 3, angle: 90, opacity: 0.10 } });
    s.addText("Lead AI Eng @ Salesforce — quieter", { x: ex2X + 0.3, y: exY + 0.25, w: 5, h: 0.4, fontSize: 14, bold: true, color: AMBER, fontFace: "Calibri" });
    s.addText([
      { text: "Active 53 days ago, not flagged open-to-work", options: { color: SLATE, breakLine: true } },
      { text: "66% recruiter response rate", options: { color: SLATE, breakLine: true } },
      { text: "92% profile completeness", options: { color: SLATE, breakLine: true } },
    ], { x: ex2X + 0.3, y: exY + 0.75, w: exW - 0.6, h: 1.3, fontSize: 12.5, fontFace: "Calibri", lineSpacingMultiple: 1.3 });
    s.addText("modifier: 0.96×", { x: ex2X + 0.3, y: exY + exH - 0.55, w: exW - 0.6, h: 0.4, fontSize: 16, bold: true, color: AMBER, fontFace: "Cambria" });

    s.addText("Both are equally strong candidates on paper — and both still land in our top 100. The modifier nudges rank order; it never erases qualification.", {
      x: 0.7, y: 6.7, w: 11.9, h: 0.55, fontSize: 12.5, italic: true, color: SLATE, fontFace: "Calibri",
    });

    s.addNotes("These are two real golden-pool candidates, both ultimately placed in the top 100, with the more-engaged one ranking slightly higher as a result of this exact modifier.");
  }

  // =========================================================================
  // SLIDE 8 — Results
  // =========================================================================
  {
    let s = pres.addSlide();
    s.background = { color: INK };
    s.addShape(pres.shapes.OVAL, { x: 10.5, y: -2, w: 5, h: 5, fill: { color: TEAL, transparency: 92 } });

    s.addText("What actually happened when we ran it", { x: 0.7, y: 0.5, w: 10.5, h: 0.7, fontSize: 28, color: WHITE, bold: true, fontFace: "Cambria" });
    s.addText("All numbers below are measured against the real 100,000-candidate dataset, not projected.", {
      x: 0.7, y: 1.2, w: 11, h: 0.45, fontSize: 13.5, color: "C7CCDA", fontFace: "Calibri",
    });

    const results = [
      ["8 / 8", "planted golden-pool candidates placed in the top 100 (ranks 2–83)"],
      ["0 / 5,688", "keyword-stuffer trap candidates leaked into the top 100"],
      ["0 / 57", "honeypot-pattern candidates leaked into the top 100"],
      ["33", "distinct companies represented in the top 100 — no single-source collapse"],
    ];
    let ry = 2.0;
    for (const [num, label] of results) {
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.7, y: ry, w: 11.9, h: 0.92, rectRadius: 0.06, fill: { color: NAVY } });
      s.addText(num, { x: 1.0, y: ry + 0.12, w: 2.6, h: 0.7, fontSize: 24, bold: true, color: TEAL, fontFace: "Cambria", valign: "middle" });
      s.addText(label, { x: 3.7, y: ry + 0.12, w: 8.7, h: 0.7, fontSize: 14, color: "DCE1EC", fontFace: "Calibri", valign: "middle" });
      ry += 1.08;
    }

    s.addNotes(
      "These four numbers are the whole pitch in miniature. If a judge only remembers one slide, " +
      "it should be this one."
    );
  }

  // =========================================================================
  // SLIDE 9 — Compute compliance + score distribution
  // =========================================================================
  {
    let s = pres.addSlide();
    s.background = { color: PAPER };
    s.addText("Fast, local, and within budget", { x: 0.7, y: 0.5, w: 9, h: 0.7, fontSize: 27, color: INK, bold: true, fontFace: "Cambria" });
    s.addText("Benchmarked on hardware weaker than the grading target — 1 CPU core, ~4GB RAM total.", {
      x: 0.7, y: 1.2, w: 11, h: 0.45, fontSize: 13.5, color: SLATE, fontFace: "Calibri",
    });

    const budgetRows = [
      ["Runtime", 41, 300, "s", TEAL],
      ["Peak memory", 1.76, 16, "GB", TEAL_DARK],
    ];
    let by = 2.1;
    const barMaxW = 3.5, barX = 1.9;
    for (const [label, used, budget, unit, color] of budgetRows) {
      s.addText(label, { x: 0.7, y: by, w: 1.1, h: 0.4, fontSize: 12.5, bold: true, color: INK, fontFace: "Calibri" });
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: barX, y: by + 0.02, w: barMaxW, h: 0.32, rectRadius: 0.04, fill: { color: "E2E8F0" } });
      const usedW = Math.max(0.12, (used / budget) * barMaxW);
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: barX, y: by + 0.02, w: usedW, h: 0.32, rectRadius: 0.04, fill: { color } });
      by += 0.55;
      s.addText(`${used}${unit} used / ${budget}${unit} budget`, { x: barX, y: by, w: 4.6, h: 0.35, fontSize: 10.5, color: SLATE, fontFace: "Calibri" });
      by += 0.65;
    }

    const checks = [
      "CPU-only — no GPU code path exists",
      "Zero network calls during ranking",
      "Optional sentence-transformers backend forces HF_HUB_OFFLINE — falls back cleanly, never silently calls out",
      "Single reproducible command: python rank.py --candidates ... --out ...",
    ];
    let chy = 4.6;
    for (const c of checks) {
      iconCircle(s, icons.check, 0.7, chy, 0.38, "DEF5F3");
      s.addText(c, { x: 1.22, y: chy - 0.03, w: 11.3, h: 0.46, fontSize: 12, color: SLATE, fontFace: "Calibri", valign: "middle" });
      chy += 0.54;
    }

    s.addChart(pres.charts.BAR, [{
      name: "Candidates", labels: ["0.80–0.85", "0.85–0.90", "0.90–0.95", "0.95–1.0", "1.0"],
      values: [3, 52, 28, 14, 3],
    }], {
      x: 7.6, y: 1.9, w: 5.0, h: 2.3, barDir: "col",
      chartColors: [TEAL],
      chartArea: { fill: { color: WHITE }, roundedCorners: true },
      catAxisLabelColor: SLATE, valAxisLabelColor: SLATE, catAxisLabelFontSize: 9,
      valGridLine: { color: "E2E8F0", size: 0.5 }, catGridLine: { style: "none" },
      showValue: true, dataLabelPosition: "outEnd", dataLabelColor: INK, dataLabelFontSize: 9,
      showLegend: false, showTitle: true, title: "Final score distribution across the top 100",
      titleFontSize: 10.5, titleColor: SLATE,
    });

    s.addNotes("The score bars are deliberately drawn to scale - the gap between used and budget is the headroom story.");
  }

  // =========================================================================
  // SLIDE 10 — Limitations + roadmap
  // =========================================================================
  {
    let s = pres.addSlide();
    s.background = { color: INK };
    s.addText("What we'd build next", { x: 0.7, y: 0.5, w: 8, h: 0.7, fontSize: 28, color: WHITE, bold: true, fontFace: "Cambria" });
    s.addText("Honest about where this stands today, and where the architecture already has room to grow.", {
      x: 0.7, y: 1.2, w: 11.3, h: 0.45, fontSize: 13.5, color: "C7CCDA", fontFace: "Calibri",
    });

    const leftItems = [
      ["Today: rule-based + TF-IDF semantic layer", "Deterministic, auditable, zero network calls — chosen deliberately for the no-network compute constraint."],
      ["Today: title taxonomy is hand-curated", "Built from reading the actual title census, but a fixed list — won't generalize to job titles outside this dataset without manual extension."],
    ];
    const rightItems = [
      ["Next: learned title classifier", "Replace the hand-curated tier list with a model trained on recruiter-labeled title/JD-fit pairs, keeping the same gating architecture."],
      ["Next: sentence-transformer by default", "The architecture already supports it (offline-cached) — just needs the model bundled or pre-cached in the deployment environment."],
    ];

    function itemBlock(items, x) {
      let y = 2.1;
      for (const [title, desc] of items) {
        s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 5.75, h: 1.85, rectRadius: 0.07, fill: { color: NAVY } });
        s.addText(title, { x: x + 0.3, y: y + 0.22, w: 5.2, h: 0.55, fontSize: 14, bold: true, color: TEAL, fontFace: "Calibri" });
        s.addText(desc, { x: x + 0.3, y: y + 0.78, w: 5.2, h: 0.95, fontSize: 11.5, color: "C7CCDA", fontFace: "Calibri", lineSpacingMultiple: 1.2 });
        y += 2.1;
      }
    }
    itemBlock(leftItems, 0.7);
    itemBlock(rightItems, 6.85);

    s.addText(
      "The gating architecture (title coherence as a multiplier on skill/semantic credit) is the part we'd keep unchanged — it's the decision that's already proven out against this dataset.",
      { x: 0.7, y: 6.55, w: 11.9, h: 0.6, fontSize: 12.5, italic: true, color: "8D96A8", fontFace: "Calibri", lineSpacingMultiple: 1.2 }
    );

    s.addNotes("Close on the architecture decision, not the tooling - that's the part that's actually validated and the part we'd defend if challenged.");
  }

  const outputPath = path.join(__dirname, "deck.pptx");
  await pres.writeFile({ fileName: outputPath });
  console.log("All 10 slides written");
}

buildDeck().catch((e) => { console.error(e); process.exit(1); });
