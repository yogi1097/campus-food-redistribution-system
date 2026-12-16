"""Food card component."""
from html import escape

_PIN = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="#6B7280" aria-hidden="true">'
    '<path d="M12 2a7 7 0 0 0-7 7c0 5.25 7 13 7 13s7-7.75 7-13a7 7 0 0 0-7-7zm0 9.5a2.5 2.5 0 1 1 0-5 '
    '2.5 2.5 0 0 1 0 5z"/></svg>'
)


def food_card_html(item: dict, image_uri) -> str:
    status = item["status"]  # available | low | sold

    if image_uri:
        media = f'<img src="{image_uri}" alt="{escape(item["name"])}">'
    else:
        media = f'<div class="ah-fc-ph">{item["emoji"]}</div>'

    if status == "available":
        badge = '<span class="ah-badge ah-badge--ok">AVAILABLE</span>'
    elif status == "low":
        badge = f'<span class="ah-badge ah-badge--low">ONLY {item["remaining"]} LEFT</span>'
    else:
        badge = '<span class="ah-soldout">SOLD OUT</span>'

    chips = ""
    if item["allergens"]:
        chips = '<span class="ah-chip ah-chip--label">ALLERGENS:</span>' + "".join(
            f'<span class="ah-chip">{escape(a.upper())}</span>' for a in item["allergens"]
        )

    low = " ah-stat--low" if status == "low" else ""
    return "".join(
        [
            f'<div class="ah-fc ah-fc--{status}">',
            f'<div class="ah-fc-img">{media}{badge}</div>',
            '<div class="ah-fc-body">',
            '<div class="ah-fc-head">',
            f'<span class="ah-fc-name">{escape(item["name"])}</span>',
            f'<span class="ah-fc-price">${item["price"]:.2f}</span></div>',
            f'<div class="ah-fc-loc">{_PIN}<span>{escape(item["hall"])}</span></div>',
            '<div class="ah-fc-stats">',
            f'<div class="ah-stat{low}"><div class="ah-stat-label">REMAINING</div>'
            f'<div class="ah-stat-value">{item["remaining"]}</div></div>',
            f'<div class="ah-stat"><div class="ah-stat-label">PICKUP</div>'
            f'<div class="ah-stat-value ah-stat-value--sm">{escape(item["pickup"])}</div></div>',
            "</div>",
            f'<div class="ah-fc-allergens">{chips}</div>',
            "</div></div>",
        ]
    )