"""Modern PropTech SaaS CSS styling for Tashkent Real Estate Price Predictor (Dark & Light theme adaptive)."""

from __future__ import annotations

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.8rem;
        max-width: 1280px;
    }
    .hero-card {
        background: linear-gradient(130deg, #0b1f3a 0%, #133b5c 52%, #0f766e 100%);
        color: #ffffff;
        padding: 2.0rem 2.4rem;
        border-radius: 18px;
        margin-bottom: 1.5rem;
        box-shadow: 0 12px 30px rgba(11, 31, 58, 0.25);
        border: 1px solid rgba(255, 255, 255, 0.14);
    }
    .hero-pill {
        display: inline-block;
        background: rgba(255, 255, 255, 0.14);
        color: #99f6e4;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        padding: 0.28rem 0.80rem;
        border-radius: 999px;
        margin-bottom: 0.65rem;
        border: 1px solid rgba(153, 246, 228, 0.28);
    }
    .hero-card h1 {
        color: #ffffff !important;
        font-size: 2.15rem;
        margin-bottom: 0.45rem;
        font-weight: 800;
        letter-spacing: -0.01em;
    }
    .hero-card p {
        color: #e2e8f0;
        font-size: 1.03rem;
        line-height: 1.55;
        margin-bottom: 0;
    }
    .kpi-box {
        background: var(--secondary-background-color, #ffffff);
        border: 1px solid rgba(148, 163, 184, 0.24);
        border-top: 4px solid #14b8a6;
        border-radius: 14px;
        padding: 1.1rem 1.25rem;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
        min-height: 118px;
    }
    .kpi-label {
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: var(--text-color, #475569);
        opacity: 0.78;
        font-weight: 700;
    }
    .kpi-value {
        font-size: 1.65rem;
        font-weight: 800;
        color: var(--text-color, #0f172a);
        margin-top: 0.25rem;
    }
    .kpi-sub {
        font-size: 0.83rem;
        color: var(--text-color, #64748b);
        opacity: 0.72;
        margin-top: 0.2rem;
    }
    .feature-step {
        background: var(--secondary-background-color, #ffffff);
        border: 1px solid rgba(148, 163, 184, 0.24);
        border-radius: 14px;
        padding: 1.2rem 1.35rem;
        height: 100%;
        box-shadow: 0 3px 10px rgba(15, 23, 42, 0.05);
    }
    .feature-step h4 {
        color: var(--text-color, #0b1f3a);
        margin-top: 0;
        margin-bottom: 0.45rem;
        font-size: 1.02rem;
        font-weight: 700;
    }
    .feature-step p {
        color: var(--text-color, #475569);
        opacity: 0.84;
        font-size: 0.91rem;
        line-height: 1.5;
        margin-bottom: 0;
    }
    .val-banner {
        background: rgba(20, 184, 166, 0.10);
        border: 1px solid rgba(20, 184, 166, 0.38);
        border-radius: 14px;
        padding: 1.05rem 1.25rem;
        margin-bottom: 0.9rem;
    }
    .val-banner-note {
        margin-top: 0.48rem;
        font-size: 0.86rem;
        color: var(--text-color, #334155);
        opacity: 0.88;
    }
    .badge-high {
        display: inline-block;
        padding: 0.28rem 0.85rem;
        border-radius: 999px;
        background: #16a34a;
        color: #ffffff;
        font-weight: 700;
        font-size: 0.84rem;
    }
    .badge-moderate {
        display: inline-block;
        padding: 0.28rem 0.85rem;
        border-radius: 999px;
        background: #d97706;
        color: #ffffff;
        font-weight: 700;
        font-size: 0.84rem;
    }
    .badge-low {
        display: inline-block;
        padding: 0.28rem 0.85rem;
        border-radius: 999px;
        background: #dc2626;
        color: #ffffff;
        font-weight: 700;
        font-size: 0.84rem;
    }
</style>
"""
