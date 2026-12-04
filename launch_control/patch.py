"""Draws an SVG mission patch for a Mission."""

from __future__ import annotations

import math
from html import escape

from .mission import Mission


def _stars(count: int, seed_bytes: bytes, radius: float) -> str:
    stars = []
    for i in range(count):
        a = seed_bytes[i % len(seed_bytes)] / 255 * 2 * math.pi + i
        r = radius * (0.25 + 0.6 * (seed_bytes[(i * 3) % len(seed_bytes)] / 255))
        x, y = 200 + r * math.cos(a), 185 + r * math.sin(a) * 0.8
        stars.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{1.2 + (i % 3) * 0.6:.1f}" fill="#ffffff" opacity="0.85"/>')
    return "".join(stars)


def render_patch(mission: Mission) -> str:
    bg, ring, accent = mission.palette
    name = escape(mission.name.replace("Operation ", "").upper())
    callsign = escape(mission.callsign)
    stars = _stars(14, mission.seed.encode() or b"x", 120)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" role="img" aria-label="Mission patch for {escape(mission.name)}">
  <defs>
    <path id="top-arc" d="M 60 200 A 140 140 0 0 1 340 200"/>
    <path id="bottom-arc" d="M 40 200 A 160 160 0 0 0 360 200"/>
  </defs>
  <circle cx="200" cy="200" r="190" fill="{ring}"/>
  <circle cx="200" cy="200" r="172" fill="{bg}"/>
  <circle cx="200" cy="200" r="118" fill="none" stroke="{ring}" stroke-width="3" opacity="0.6"/>
  {stars}
  <ellipse cx="200" cy="268" rx="62" ry="12" fill="{accent}" opacity="0.35"/>
  <g transform="translate(200 200) rotate(-20)">
    <path d="M 0 -95 C 24 -70 28 -25 22 30 L -22 30 C -28 -25 -24 -70 0 -95 Z" fill="#f4f4f4" stroke="{ring}" stroke-width="3"/>
    <circle cx="0" cy="-35" r="11" fill="{bg}" stroke="{ring}" stroke-width="3"/>
    <path d="M -22 10 L -42 45 L -20 34 Z M 22 10 L 42 45 L 20 34 Z" fill="{accent}"/>
    <path d="M -14 32 Q 0 95 14 32 Z" fill="{accent}"/>
    <path d="M -7 32 Q 0 70 7 32 Z" fill="#ffe08a"/>
  </g>
  <text font-family="Helvetica, Arial, sans-serif" font-size="25" font-weight="700" fill="{ring}" letter-spacing="3">
    <textPath href="#top-arc" startOffset="50%" text-anchor="middle">{name}</textPath>
  </text>
  <text font-family="Helvetica, Arial, sans-serif" font-size="18" font-weight="700" fill="{ring}" letter-spacing="4">
    <textPath href="#bottom-arc" startOffset="50%" text-anchor="middle">{callsign} · RANGE SAFE</textPath>
  </text>
</svg>
"""
