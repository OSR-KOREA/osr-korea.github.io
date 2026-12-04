# OSR Design System — V1.8

## 1. Design direction
OSR is presented as a field-based research and education institute, not a startup landing page or a generic AI-generated card site.

Core idea:
- **Field evidence over decoration**
- **Editorial hierarchy over repeated cards**
- **Real photographs and records over abstract stock-like graphics**
- **Information rhythm over visual symmetry**
- **Institutional trust over trend-driven effects**

The visual reference point is the intersection of a public research institute, an outdoor field journal, and a safety archive.

## 2. Brand palette
Use green in tiers rather than as one repeated dark tone.

- Deep Green `#183A2D`: brand anchor; hero, footer, strong field panels.
- Forest Green `#2B6047`: major CTA, emphasized surfaces, primary dark accent.
- Primary Green `#3F7456`: links, icons, active labels.
- Mid Green `#527D62`: secondary emphasis, rules and dividers.
- Soft Green `#DCE8DE`: icon backgrounds, low-emphasis highlights.
- Mist Green `#EEF4EF`: large soft surfaces, hover, breadcrumbs.
- Orange `#ED7900`: limited directional accent for action, current state and field energy.

Rule: do not make every component green. White, warm paper, photography and whitespace must carry most of the page.

## 3. Layout rules
- Avoid uniform 3-column card grids when information importance differs.
- Use 12-column editorial grids on desktop and allow 5/7, 4/4/4, 7/5 rhythms.
- Mobile becomes 1 column based on reading order, not a shrunken desktop.
- Prefer border-top rules, whitespace and typography to enclosing every item in a rounded rectangle.
- Maximum content width remains about 1180px.
- Long-form text should remain comfortably narrower than the full layout.

## 4. Card policy
Cards are allowed only when a real container is useful.
Avoid:
- repeated identical white cards
- large soft shadows
- excessive rounded corners
- decorative gradients with no information role
- icon + heading + paragraph repeated at the same size across an entire page

Prefer:
- editorial rows
- simple top rules
- one featured item plus lighter supporting items
- flat archive entries
- documentary lists

## 5. Typography
- Korean system sans-serif remains the default for reliability and performance.
- Headings use tighter tracking and strong scale differences.
- English eyebrow labels are small mono-style navigational metadata, not decoration.
- Do not place an English eyebrow above every single block.
- Paragraph line-height should support reading; avoid overly wide copy.

## 6. Photography
- Use OSR-owned/provided images as editorial evidence or atmosphere.
- Do not create a separate decorative photo gallery unless explicitly required.
- Avoid heavy green overlays that hide mountain, terrain or field detail.
- Crop for subject and terrain readability.
- Never imply that a contextual image documents a specific event unless verified.

## 7. OSR visual language
Use sparingly:
- route lines
- contour/topographic references
- coordinates or field-note metadata
- mountain, compass, rope, rescue and safety pictograms
- archival year/category labels

These are accents, not a theme park aesthetic.

## 8. Interaction
- Hover should be subtle: small translation, rule/color change, not bouncing cards.
- Support `prefers-reduced-motion`.
- Maintain visible keyboard focus.
- Minimum touch target around 44px where practical.
- Accessibility and content hierarchy take priority over visual novelty.

## 9. Public profiles
- Expertise before biography.
- Current public role before employer history.
- Education is minimized to degree/field when sufficient.
- Private-sector history may be summarized by function.
- Do not expose DOB, phone, address or unnecessary identifiers.
- Qualifications should be grouped by relevance, not displayed as a trophy wall.

## 10. Maintenance rule
Any new page should first reuse the established palette, spacing, editorial grid and archive patterns. New component styles should be added only when the content structure actually requires them.
