"""Original brand mark, custom illustrated character ("Pip"), and icon set for ContentVerse AI.

Clean, centered Pip character illustration (no overlapping CSS-transform props!).
Interactive orbiting studio pills live as real clickable Streamlit buttons on
either side of Pip in `ui/overview_page.py`.
"""

from __future__ import annotations

LOGO_SVG = (
    '<svg class="cv-logo-svg" width="34" height="34" viewBox="0 0 40 40" '
    'fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="ContentVerse AI logo">'
    '<rect x="1" y="1" width="38" height="38" rx="10" fill="#14534B"/>'
    '<path d="M11 21C11 14.5 14.8 11 20 11C25.2 11 29 14.5 29 21" stroke="#C9512C" stroke-width="2.6" stroke-linecap="round"/>'
    '<rect x="8.5" y="18" width="4" height="7" rx="2" fill="#C9512C"/>'
    '<rect x="27.5" y="18" width="4" height="7" rx="2" fill="#C9512C"/>'
    '<circle cx="20" cy="22" r="8" fill="#FAF8F3"/>'
    '<circle cx="17" cy="21.5" r="2.7" stroke="#C58F21" stroke-width="1.5"/>'
    '<circle cx="23" cy="21.5" r="2.7" stroke="#C58F21" stroke-width="1.5"/>'
    '<line x1="19.7" y1="21.5" x2="20.3" y2="21.5" stroke="#C58F21" stroke-width="1.4"/>'
    '<circle cx="17" cy="21.5" r="1.1" fill="#181715"/>'
    '<circle cx="23" cy="21.5" r="1.1" fill="#181715"/>'
    '<path d="M18 25.5C19 26.5 21 26.5 22 25.5" stroke="#181715" stroke-width="1.3" stroke-linecap="round"/>'
    '</svg>'
)

# Clean centered Pip companion SVG — zero CSS-transform collisions on positioned <g> nodes
STUDIO_CHARACTER_SVG = (
    '<svg class="cv-char-svg" width="290" height="218" viewBox="145 14 290 218" '
    'fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Pip, ContentVerse AI studio companion">'
    '<defs>'
    '<linearGradient id="cvDeskGrad" x1="160" y1="145" x2="420" y2="210" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#14534B"/>'
    '<stop offset="100%" stop-color="#1D6E63"/>'
    '</linearGradient>'
    '<linearGradient id="cvBodyGrad" x1="250" y1="54" x2="330" y2="178" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#FFFDF9"/>'
    '<stop offset="100%" stop-color="#EFE9DD"/>'
    '</linearGradient>'
    '<filter id="cvCharShadow" x="150" y="135" width="280" height="90" filterUnits="userSpaceOnUse">'
    '<feDropShadow dx="0" dy="8" stdDeviation="11" flood-color="#14534B" flood-opacity="0.16"/>'
    '</filter>'
    '</defs>'
    # Subtle static decorative sparks (clean balanced framing)
    '<circle cx="182" cy="58" r="4" fill="#C58F21" fill-opacity="0.82"/>'
    '<circle cx="402" cy="64" r="3.4" fill="#14534B" fill-opacity="0.72"/>'
    '<circle cx="192" cy="134" r="3" fill="#C9512C" fill-opacity="0.68"/>'
    '<path d="M396 122L398.2 128.4L404.6 130.6L398.2 132.8L396 139.2L393.8 132.8L387.4 130.6L393.8 128.4L396 122Z" fill="#C58F21"/>'
    # Base: Folded Emerald Open Book / Desk
    '<g filter="url(#cvCharShadow)">'
    '<path d="M180 176C215 152 252 152 290 166C328 152 365 152 400 176L388 196C356 177 322 177 290 190C258 177 224 177 192 196Z" fill="url(#cvDeskGrad)"/>'
    '<path d="M290 166V190" stroke="#FAF8F3" stroke-width="2" stroke-opacity="0.55"/>'
    '<path d="M192 196C226 178 258 178 290 190C322 178 354 178 388 196" stroke="#C58F21" stroke-width="2.6" stroke-linecap="round" fill="none"/>'
    '</g>'
    # Pip companion character (gentle bob only on inner group with no transform attribute)
    '<g class="cv-char-bob">'
    '<path d="M286 58C284 44 275 37 268 35" stroke="#181715" stroke-width="2.6" stroke-linecap="round"/>'
    '<circle cx="268" cy="34" r="5" fill="#C58F21"/>'
    '<path d="M226 112C226 68 254 50 290 50C326 50 354 68 354 112" stroke="#C9512C" stroke-width="11" stroke-linecap="round" fill="none"/>'
    '<path d="M226 112C226 68 254 50 290 50C326 50 354 68 354 112" stroke="#E06D47" stroke-width="3" stroke-linecap="round" fill="none" stroke-opacity="0.5"/>'
    '<rect x="210" y="96" width="24" height="44" rx="12" fill="#C9512C" stroke="#181715" stroke-width="2"/>'
    '<rect x="216" y="106" width="6" height="24" rx="3" fill="#FFFFFF" fill-opacity="0.28"/>'
    '<rect x="346" y="96" width="24" height="44" rx="12" fill="#C9512C" stroke="#181715" stroke-width="2"/>'
    '<rect x="358" y="106" width="6" height="24" rx="3" fill="#FFFFFF" fill-opacity="0.28"/>'
    '<rect x="234" y="64" width="112" height="106" rx="48" fill="url(#cvBodyGrad)" stroke="#DDD5C7" stroke-width="2"/>'
    '<path d="M250 156C262 146 318 146 330 156L324 170C302 178 278 178 256 170Z" fill="#14534B"/>'
    '<rect x="282" y="150" width="16" height="8" rx="4" fill="#C58F21"/>'
    '<circle cx="268" cy="112" r="16.5" fill="#FFFFFF" fill-opacity="0.68" stroke="#C58F21" stroke-width="3.6"/>'
    '<circle cx="312" cy="112" r="16.5" fill="#FFFFFF" fill-opacity="0.68" stroke="#C58F21" stroke-width="3.6"/>'
    '<path d="M284.5 110C288 107 292 107 295.5 110" stroke="#C58F21" stroke-width="3.2" stroke-linecap="round"/>'
    '<line x1="251.5" y1="110" x2="236" y2="108" stroke="#C58F21" stroke-width="2.6" stroke-linecap="round"/>'
    '<line x1="328.5" y1="110" x2="344" y2="108" stroke="#C58F21" stroke-width="2.6" stroke-linecap="round"/>'
    '<circle cx="269" cy="112.5" r="5" fill="#181715"/>'
    '<circle cx="311" cy="112.5" r="5" fill="#181715"/>'
    '<circle cx="271" cy="110.5" r="1.7" fill="#FFFFFF"/>'
    '<circle cx="313" cy="110.5" r="1.7" fill="#FFFFFF"/>'
    '<ellipse cx="252" cy="130" rx="7" ry="4" fill="#C9512C" fill-opacity="0.22"/>'
    '<ellipse cx="328" cy="130" rx="7" ry="4" fill="#C9512C" fill-opacity="0.22"/>'
    '<path d="M280 133C285 139.5 295 139.5 300 133" stroke="#181715" stroke-width="2.8" stroke-linecap="round"/>'
    '<g transform="translate(332, 134)">'
    '<circle cx="14" cy="16" r="10" fill="#F4EFE5" stroke="#DDD5C7" stroke-width="1.6"/>'
    '<path d="M18 14L30 2" stroke="#14534B" stroke-width="3.6" stroke-linecap="round"/>'
    '<circle cx="31" cy="1" r="2.2" fill="#C58F21"/>'
    '</g>'
    '</g>'
    '</svg>'
)

WAVY_UNDERLINE_SVG = (
    '<svg class="cv-wavy-underline" width="250" height="14" viewBox="0 0 250 14" '
    'fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<path d="M3 8.5C28 2 52 13 78 7C104 2 130 13 156 7C182 2 208 12 232 7C239 5.5 244 6 247 6.5" '
    'stroke="#C9512C" stroke-width="2.8" stroke-linecap="round"/>'
    '</svg>'
)

_ICON_PATHS: dict[str, str] = {
    "overview": (
        '<rect x="3" y="3" width="8" height="10" rx="2"/>'
        '<rect x="13" y="3" width="8" height="6" rx="2"/>'
        '<rect x="13" y="11" width="8" height="10" rx="2"/>'
        '<rect x="3" y="15" width="8" height="6" rx="2"/>'
    ),
    "chat": (
        '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3h11A2.5 2.5 0 0 1 20 5.5v8A2.5 2.5 0 0 1 17.5 16H10l-4.5 4v-4A2.5 2.5 0 0 1 4 13.5v-8Z"/>'
        '<path d="M8 8.5h8M8 12h5"/>'
    ),
    "vision": (
        '<rect x="3" y="4" width="18" height="16" rx="3"/>'
        '<circle cx="9" cy="9.5" r="2"/>'
        '<path d="m21 15-4.6-4.6a1.5 1.5 0 0 0-2.1 0L7 17.7"/>'
    ),
    "voice": (
        '<rect x="9" y="3" width="6" height="11" rx="3"/>'
        '<path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3M8.5 21h7"/>'
    ),
    "pipeline": (
        '<rect x="3" y="4" width="6" height="6" rx="1.5"/>'
        '<rect x="15" y="4" width="6" height="6" rx="1.5"/>'
        '<rect x="9" y="14" width="6" height="6" rx="1.5"/>'
        '<path d="M9 7h6M6 10v3.5a2 2 0 0 0 2 2h1M18 10v3.5a2 2 0 0 1-2 2h-1"/>'
    ),
    "evaluation": (
        '<path d="M4 19h16"/>'
        '<rect x="6" y="11" width="3" height="8" rx="1"/>'
        '<rect x="10.5" y="6" width="3" height="13" rx="1"/>'
        '<rect x="15" y="13" width="3" height="6" rx="1"/>'
        '<path d="M6 8.5 10.5 4.5 15 8l4-3.5"/>'
    ),
    "history": (
        '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/>'
        '<path d="M3 3.5V8h4.5"/>'
        '<path d="M12 7v5l3.5 2"/>'
    ),
    "settings": (
        '<circle cx="12" cy="12" r="3"/>'
        '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33h.01a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82v.01a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z"/>'
    ),
    "search": (
        '<circle cx="11" cy="11" r="7"/>'
        '<path d="m20 20-3.8-3.8"/>'
    ),
    "calculator": (
        '<rect x="5" y="3" width="14" height="18" rx="2.5"/>'
        '<rect x="8" y="6" width="8" height="3.5" rx="0.8"/>'
        '<path d="M8.5 13h.01M12 13h.01M15.5 13h.01M8.5 16.5h.01M12 16.5h.01M15.5 16.5h.01"/>'
    ),
    "sparkles": (
        '<path d="M12 3l1.9 5.3L19.5 10l-5.6 1.7L12 17l-1.9-5.3L4.5 10l5.6-1.7L12 3Z"/>'
        '<path d="M18.5 16.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8.8-2.2Z"/>'
    ),
    "check": '<path d="m5 12.5 4.2 4.2L19 7"/>',
    "alert": (
        '<path d="M10.3 3.9 2.6 17.5A2 2 0 0 0 4.3 20.5h15.4a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/>'
        '<path d="M12 9v4.5M12 17h.01"/>'
    ),
    "arrow_right": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "document": (
        '<path d="M6 3h8l4 4v14H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z"/>'
        '<path d="M14 3v4h4M8 12h8M8 16h6"/>'
    ),
    "shield": (
        '<path d="M12 3 5 6v6c0 4.6 3.1 8.5 7 9.5 3.9-1 7-4.9 7-9.5V6l-7-3Z"/>'
        '<path d="m9 12 2 2 4-4"/>'
    ),
    "wave": '<path d="M3 12h2M7 8v8M11 5v14M15 8v8M19 10v4M22 12h-1"/>',
    "layers": (
        '<path d="m12 3 9 5-9 5-9-5 9-5Z"/>'
        '<path d="m3 12.5 9 5 9-5"/>'
        '<path d="m3 17 9 5 9-5"/>'
    ),
}


def icon(name: str, *, size: int = 18, color: str = "currentColor", stroke_width: float = 1.85) -> str:
    """Return an inline crisp SVG icon by semantic name."""
    paths = _ICON_PATHS.get(name, _ICON_PATHS["sparkles"])
    return (
        f'<svg class="cv-icon" width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{stroke_width}" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>'
    )
