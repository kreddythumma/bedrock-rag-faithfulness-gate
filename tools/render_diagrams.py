"""Generates committed SVG hero banner, light-background architecture SVG, and social preview.

Every SVG carries explicit width, height, and viewBox attributes plus opaque
backgrounds so GitHub dark and light themes render crisply without external
renderers.
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "docs"
ASSETS_DIR = ROOT / "assets"
METRICS_PATH = DOCS_DIR / "metrics.json"


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def write_hero_banner(metrics: dict[str, object]) -> Path:
    """Write dark-mode-ready docs/banner.svg with internal linearGradient."""
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="240" viewBox="0 0
      1200 240">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0B1221"/>
      <stop offset="55%" stop-color="#111C33"/>
      <stop offset="100%" stop-color="#0F2942"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38BDF8"/>
      <stop offset="50%" stop-color="#818CF8"/>
      <stop offset="100%" stop-color="#34D399"/>
    </linearGradient>
    <radialGradient id="glow1" cx="85%" cy="20%" r="45%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="1200" height="240" rx="18" fill="url(#bgGrad)"/>
  <rect width="1200" height="240" rx="18" fill="url(#glow1)"/>
  <rect x="2" y="2" width="1196" height="236" rx="16" fill="none" stroke="#1E3A5F"
    stroke-width="2"/>
  <g opacity="0.22" stroke="#38BDF8" stroke-width="1.2" fill="none">
    <path d="M880 42 L955 42 L985 72 L1130 72"/>
    <path d="M905 110 L1020 110 L1050 140 L1145 140"/>
    <path d="M870 178 L995 178 L1035 198 L1120 198"/>
    <circle cx="955" cy="42" r="4" fill="#38BDF8"/>
    <circle cx="1020" cy="110" r="4" fill="#818CF8"/>
    <circle cx="995" cy="178" r="4" fill="#34D399"/>
  </g>
  <rect x="52" y="34" width="290" height="26" rx="13" fill="#0F2942" stroke="#38BDF8"
    stroke-width="1"/>
  <text x="68" y="51" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    font-weight="700" fill="#7DD3FC">
    AMAZON BEDROCK  |  ENTERPRISE BANKING RAG
  </text>
  <text x="52" y="114" font-family="DejaVu Sans, Arial, sans-serif" font-size="42"
    font-weight="800" fill="url(#titleGrad)">
    bedrock-rag-faithfulness-gate
  </text>
  <text x="52" y="152" font-family="DejaVu Sans, Arial, sans-serif" font-size="18" fill="#CBD5E1">
    Citation-entailment, polarity, and policy-supersession release gate over cosine similarity
  </text>
  <g font-family="DejaVu Sans, Arial, sans-serif" font-size="13" font-weight="700">
    <rect x="52" y="178" width="235" height="32" rx="8" fill="#1E293B" stroke="#334155"/>
    <text x="68" y="199" fill="#FCA5A5">Baseline unsafe pass:
      {metrics['baseline_unsafe_pass_pct']}%</text>
    <rect x="302" y="178" width="215" height="32" rx="8" fill="#064E3B" stroke="#10B981"/>
    <text x="318" y="199" fill="#A7F3D0">Gate unsafe pass:
      {metrics['faithfulness_unsafe_pass_pct']}%</text>
    <rect x="532" y="178" width="230" height="32" rx="8" fill="#1E293B" stroke="#334155"/>
    <text x="548" y="199" fill="#FDE68A">Ambiguous abstain:
      {metrics['default_ambiguous_abstain_pct']}%</text>
    <rect x="777" y="178" width="235" height="32" rx="8" fill="#172554" stroke="#3B82F6"/>
    <text x="793" y="199" fill="#BFDBFE">{metrics['tests_total']} tests |
      {metrics['coverage_line_pct']}% cov</text>
  </g>
</svg>
"""
    out = DOCS_DIR / "banner.svg"
    out.write_text(svg, encoding="utf-8")
    return out


def write_architecture_svg() -> Path:
    """Write light-background docs/architecture.svg with explicit dimensions."""
    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="440" viewBox="0 0
      1100 440">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7"
      orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#334155"/>
    </marker>
  </defs>
  <rect width="1100" height="440" rx="14" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="2"/>
  <text x="36" y="40" font-family="DejaVu Sans, Arial, sans-serif" font-size="20"
    font-weight="700" fill="#0F172A">
    Architecture: Policy-Recency and Citation-Entailment Faithfulness Gate
  </text>
  <text x="36" y="62" font-family="DejaVu Sans, Arial, sans-serif" font-size="13" fill="#475569">
    Separates active-policy retrieval, sentence-aligned numeric/polarity verification,
      ambiguity abstention, and Bedrock wire validation
  </text>

  <!-- Row 1: Ingestion & Retrieval -->
  <rect x="36" y="96" width="210" height="86" rx="10" fill="#EFF6FF" stroke="#2563EB"
    stroke-width="2"/>
  <text x="52" y="124" font-family="DejaVu Sans, Arial, sans-serif" font-size="14"
    font-weight="700" fill="#1E3A8A">1. Banking Policy Corpus</text>
  <text x="52" y="145" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#1E40AF">24 versioned chunks</text>
  <text x="52" y="164" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#1E40AF">ACTIVE / SUPERSEDED / DRAFT</text>

  <line x1="246" y1="139" x2="296" y2="139" stroke="#334155" stroke-width="2"
    marker-end="url(#arrow)"/>

  <rect x="298" y="96" width="230" height="86" rx="10" fill="#ECFDF5" stroke="#059669"
    stroke-width="2"/>
  <text x="314" y="124" font-family="DejaVu Sans, Arial, sans-serif" font-size="14"
    font-weight="700" fill="#065F46">2. Effective-Date Filter</text>
  <text x="314" y="145" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#047857">reference_date = 2026-06-01</text>
  <text x="314" y="164" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#047857">Blocks superseded &amp; draft chunks</text>

  <line x1="528" y1="139" x2="578" y2="139" stroke="#334155" stroke-width="2"
    marker-end="url(#arrow)"/>

  <rect x="580" y="96" width="220" height="86" rx="10" fill="#F5F3FF" stroke="#7C3AED"
    stroke-width="2"/>
  <text x="596" y="124" font-family="DejaVu Sans, Arial, sans-serif" font-size="14"
    font-weight="700" fill="#4C1D95">3. TF-IDF Vector Index</text>
  <text x="596" y="145" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#5B21B6">Deterministic cosine top-k</text>
  <text x="596" y="164" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#5B21B6">Computes top-1 vs top-2 gap</text>

  <line x1="800" y1="139" x2="850" y2="139" stroke="#334155" stroke-width="2"
    marker-end="url(#arrow)"/>

  <rect x="852" y="96" width="212" height="86" rx="10" fill="#FFF7ED" stroke="#EA580C"
    stroke-width="2"/>
  <text x="868" y="124" font-family="DejaVu Sans, Arial, sans-serif" font-size="14"
    font-weight="700" fill="#9A3412">4. Bedrock Wire Contract</text>
  <text x="868" y="145" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#C2410C">Validates before import boto3</text>
  <text x="868" y="164" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#C2410C">Converse JSON + Java 17 API</text>

  <!-- Vertical connector down to Verification Engine -->
  <line x1="690" y1="182" x2="690" y2="232" stroke="#334155" stroke-width="2"
    marker-end="url(#arrow)"/>

  <!-- Row 2: Verification & Gate Verdicts -->
  <rect x="36" y="236" width="330" height="162" rx="10" fill="#FEF2F2" stroke="#DC2626"
    stroke-width="2"/>
  <text x="52" y="264" font-family="DejaVu Sans, Arial, sans-serif" font-size="14"
    font-weight="700" fill="#991B1B">Baseline: Cosine Similarity Gate</text>
  <text x="52" y="288" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#7F1D1D">- Threshold: cosine &gt;= 0.35</text>
  <text x="52" y="310" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#7F1D1D">- Ignores supersession and polarity</text>
  <text x="52" y="332" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#7F1D1D">- Passes 100.00% of unsafe answers</text>
  <text x="52" y="354" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#7F1D1D">- Mean cosine on failures: 0.8064</text>
  <text x="52" y="378" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    font-weight="700" fill="#991B1B">Structural impossibility: proximity != entailment</text>

  <rect x="406" y="236" width="350" height="162" rx="10" fill="#FFFFFF" stroke="#0F172A"
    stroke-width="2"/>
  <text x="422" y="264" font-family="DejaVu Sans, Arial, sans-serif" font-size="14"
    font-weight="700" fill="#0F172A">5. Faithfulness &amp; Polarity Verifier</text>
  <text x="422" y="288" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#334155">a) Active policy check on reference_date</text>
  <text x="422" y="310" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#334155">b) Exact currency/percent/day matching</text>
  <text x="422" y="332" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#334155">c) Sentence-aligned polarity verification</text>
  <text x="422" y="354" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#334155">d) Unsupported commitment term screen</text>
  <text x="422" y="376" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    fill="#334155">e) Top-2 family ambiguity gap check (&lt;= 0.05)</text>

  <line x1="756" y1="317" x2="806" y2="317" stroke="#334155" stroke-width="2"
    marker-end="url(#arrow)"/>

  <rect x="808" y="236" width="256" height="162" rx="10" fill="#F0FDF4" stroke="#16A34A"
    stroke-width="2"/>
  <text x="824" y="264" font-family="DejaVu Sans, Arial, sans-serif" font-size="14"
    font-weight="700" fill="#166534">6. CI Release Gate Verdict</text>
  <text x="824" y="290" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    font-weight="700" fill="#15803D">ALLOW (exit 0): active &amp; entailed</text>
  <text x="824" y="314" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    font-weight="700" fill="#B45309">ABSTAIN (exit 1): ambiguous</text>
  <text x="824" y="338" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    font-weight="700" fill="#B91C1C">REJECT_SUPERSEDED (exit 1)</text>
  <text x="824" y="362" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    font-weight="700" fill="#B91C1C">REJECT_CONTRADICTION (exit 1)</text>
  <text x="824" y="384" font-family="DejaVu Sans, Arial, sans-serif" font-size="12"
    font-weight="700" fill="#B91C1C">REJECT_UNSUPPORTED (exit 1)</text>
</svg>
"""
    out = DOCS_DIR / "architecture.svg"
    out.write_text(svg, encoding="utf-8")
    return out


def write_social_preview(metrics: dict[str, object]) -> Path:
    """Render 1280x640 OpenGraph PNG card to assets/social-preview.png."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (1280, 640), (11, 18, 33))
    draw = ImageDraw.Draw(img)

    # Subtle diagonal gradient bands
    for y in range(640):
        r = int(11 + (18 - 11) * (y / 640))
        g = int(18 + (35 - 18) * (y / 640))
        b = int(33 + (64 - 33) * (y / 640))
        draw.line([(0, y), (1280, y)], fill=(r, g, b))

    draw.rounded_rectangle([(32, 32), (1248, 608)], radius=24, outline=(30, 58, 95), width=3)

    f_tag = _load_font(20, bold=True)
    f_title = _load_font(54, bold=True)
    f_sub = _load_font(25, bold=False)
    f_body = _load_font(22, bold=False)
    f_kpi_lbl = _load_font(18, bold=True)
    f_kpi_val = _load_font(36, bold=True)

    draw.rounded_rectangle(
        [(72, 68), (560, 112)], radius=20, fill=(15, 41, 66), outline=(56, 189, 248), width=2
    )
    draw.text(
        (94, 78),
        "AMAZON BEDROCK  |  BANKING RAG GATE",
        font=f_tag,
        fill=(125, 211, 252),
    )

    draw.text((72, 136), "bedrock-rag-faithfulness-gate", font=f_title, fill=(248, 250, 252))
    draw.text(
        (72, 208),
        "kreddythumma / Hero-Tier Technical Case Study",
        font=f_sub,
        fill=(148, 163, 184),
    )

    draw.text(
        (72, 266),
        "Structural Impossibility: High vector cosine similarity cannot separate a",
        font=f_body,
        fill=(226, 232, 240),
    )
    draw.text(
        (72, 298),
        "grounded banking answer from a superseded policy or polarity inversion.",
        font=f_body,
        fill=(226, 232, 240),
    )

    cards = [
        (
            "BASELINE UNSAFE PASS",
            f"{metrics['baseline_unsafe_pass_pct']}%",
            f"mean cos {metrics['baseline_mean_cosine_failures']}",
            (127, 29, 29),
            (248, 113, 113),
        ),
        (
            "GATE UNSAFE PASS",
            f"{metrics['faithfulness_unsafe_pass_pct']}%",
            f"{metrics['faithfulness_grounded_recall_pct']}% grounded recall",
            (6, 78, 59),
            (52, 211, 153),
        ),
        (
            "AMBIGUOUS ABSTAIN",
            f"{metrics['default_ambiguous_abstain_pct']}%",
            "honest gap=0.05 cost",
            (120, 53, 15),
            (251, 191, 36),
        ),
        (
            "VERIFIED SUITE",
            f"{metrics['tests_total']} tests",
            f"{metrics['coverage_line_pct']}% line coverage",
            (23, 37, 84),
            (96, 165, 250),
        ),
    ]
    x0 = 72
    card_w = 266
    gap = 24
    for lbl, val, sub, bg, border in cards:
        draw.rounded_rectangle(
            [(x0, 372), (x0 + card_w, 526)], radius=16, fill=bg, outline=border, width=2
        )
        draw.text((x0 + 20, 392), lbl, font=f_kpi_lbl, fill=border)
        draw.text((x0 + 20, 428), val, font=f_kpi_val, fill=(255, 255, 255))
        draw.text((x0 + 20, 482), sub, font=f_kpi_lbl, fill=(226, 232, 240))
        x0 += card_w + gap

    draw.text(
        (72, 558),
        "Offline deterministic corpus  |  5 ADRs  |  4 Experiments  |  Machine-checked README",
        font=f_kpi_lbl,
        fill=(148, 163, 184),
    )

    out = ASSETS_DIR / "social-preview.png"
    img.save(out, format="PNG")
    return out


def main() -> int:
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))["metrics"]
    b = write_hero_banner(metrics)
    a = write_architecture_svg()
    s = write_social_preview(metrics)
    print(f"Generated {b.relative_to(ROOT)}, {a.relative_to(ROOT)}, {s.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
