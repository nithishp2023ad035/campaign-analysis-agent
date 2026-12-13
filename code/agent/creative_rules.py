"""
Catalogue of signed ad-limit wording.

A signed ad limit is one of two things:

* a plain spend cap (stock, capacity, budget). It limits money only and
  places no condition on the creative;
* a creative requirement. The delivered creative must satisfy it.

Wording that matches neither stays unrecognised and is not funded.
"""

import re


SPEND_CAP_PATTERNS = [
    r"operations cleared up to \$[\d.,]+ of additional spend",
    r"available stock supports only \$[\d.,]+ of additional spend",
    r"dealer can support \$[\d.,]+ of additional spend",
    r"^provisional clearance before the placement review",
    r"^revised placement clearance after the next inventory check",
    r"^signed placement clearance for the current rollout",
    r"^signed northeast rollout clearance",
    r"^current approved ceiling for this delivery line",
    r"^placement approval for this variant and segment",
    r"^approved local backup capacity",
    r"^earlier provisional allocation limit",
    r"^current signed spend clearance",
    r"^next allocation window after the current booking",
    r"^signed indivisible booking",
    r"^earlier provisional booking quote",
    r"^signed account finance terms",
    r"^next-cycle finance revision",
    r"^provisional allocation before review of",
    r"^updated operations approval for",
    r"^next release for",
    r"^both slots attach to this general pdf",
]


# key -> (all phrases that identify it, element to change, what to do)
CREATIVE_RULES = {
    "order_ahead_within_4_seconds": (
        ("maximum 4-second video slot", "order-ahead message"),
        "video opening",
        "Deliver a cut of four seconds or less that shows the order-ahead message.",
    ),
    "working_pickup_time_selector": (
        ("working pickup-time selector",),
        "pickup-time selector",
        "Show a pickup time being chosen and the pickup field updating.",
    ),
    "working_pickup_time_choice": (
        ("working pickup-time choice",),
        "pickup-time selector",
        "Show a pickup time being chosen in the video and keep the order-ahead message, caption and destination.",
    ),
    "caption_only_pickup_promise": (
        ("caption-only placement", "pickup-time promise"),
        "delivery format",
        "Serve the caption only, with the pickup-time promise and Install Now and no image or video.",
    ),
    "setup_dialog_with_trigger_fields": (
        ("onboarding slot", "automation setup dialog", "trigger fields"),
        "product demonstration",
        "Show the automation setup dialog with its trigger fields inside the played window.",
    ),
    "generated_draft_with_highlights": (
        ("output-verification slot", "generated draft", "highlights section visible"),
        "generated output",
        "Show the generated draft with its Highlights section inside the played window.",
    ),
    "jbl_training_story": (
        ("training-story slot", "forward-facing outdoor running footage"),
        "video footage",
        "Use forward-facing outdoor running footage with the training caption.",
    ),
    "jbl_fit_placement": (
        ("fit placement", "side-on view", "blue open-ear clip"),
        "product demonstration",
        "Show the blue ear clip side-on while the wearer is moving.",
    ),
    "nashik_top_crop": (
        ("nashik placement", "top 76%"),
        "storefront image crop",
        "Serve only the top 76% of the storefront photo with the Nashik caption and CTA.",
    ),
    "cost_ownership_breakdown": (
        ("ownership breakdown", "learn more"),
        "artwork breakdown",
        "Show a team, project or key-level ownership breakdown and keep Learn More.",
    ),
    "provider_and_model_breakdown": (
        ("provider and model", "request a demo"),
        "artwork breakdown",
        "Trace AI spend by provider and model in the artwork and keep Request a demo.",
    ),
    "single_oolong_cup": (
        ("da hong pao with cap only",),
        "drink shown",
        "Show a single cocoa-topped Da Hong Pao cup with no second drink or matcha hero.",
    ),
    "both_matcha_cups": (
        ("both matcha presentations",),
        "drink shown",
        "Show both matcha presentations, including the green-topped cup.",
    ),
    "single_dark_red_in_hand": (
        ("exactly one image", "dark-red case"),
        "product image",
        "Serve one image of a real hand holding the dark-red case with the camera cutout visible.",
    ),
    "full_case_gallery": (
        ("full stack leatherette gallery",),
        "gallery order",
        "Serve the full gallery, starting on the several-colours card with a later dark-red in-hand frame.",
    ),
    "silent_gift_search_cut": (
        ("silent graphic cut", "secret santa search line"),
        "video opening",
        "Use the silent graphic cut with the gift promise and search line in the first second.",
    ),
    "live_booth_sign_and_board": (
        ("postal service sign", "purple gift message board"),
        "video footage",
        "Keep the Postal Service sign and the purple gift message board visible.",
    ),
    "consideration_route_question": (
        ("consideration page", "caption to ask"),
        "caption and CTA",
        "Ask in the caption how the exact electric trim fits a route and use Learn More.",
    ),
    "trim_in_artwork": (
        ("exact e-tech electric trim in the artwork", "book now"),
        "trim label in artwork",
        "Put the E-Tech Electric trim in the artwork and keep Book Now and the dealer invitation.",
    ),
    "samsung_presents_intro": (
        ("samsung presents",),
        "video opening",
        "Keep the “Samsung presents” introduction inside the played window.",
    ),
    "quick_share_label": (
        ("labeled quick share",),
        "product demonstration",
        "Show a Fold8 screen labelled Quick Share inside the played window.",
    ),
    "price_and_qualifier_legible": (
        ("starting monthly price", "four-line qualifier"),
        "price and qualifier text",
        "Show the starting monthly price and the four-line qualifier legibly.",
    ),
    "unpriced_same_phones": (
        ("unpriced bring-your-own-phone", "same phones"),
        "offer text",
        "Use an unpriced cut that shows the “Same phones” proposition.",
    ),
    "shift_schedule_result": (
        ("populated weekly shift schedule",),
        "generated output",
        "Show the populated weekly shift schedule inside the played window.",
    ),
    "group_chat_problem_first": (
        ("group-chat problem",),
        "video opening",
        "Show the group-chat problem before any build workflow.",
    ),
    "payment_links_title_card": (
        ("payment links title card",),
        "title card",
        "Show the readable purple Payment Links title card, not a checkout capture.",
    ),
    "checkout_and_method_list": (
        ("example checkout", "payment-method list"),
        "product demonstration",
        "Show a readable example checkout and the payment-method list.",
    ),
    "presenter_at_open_laptop": (
        ("presenter visibly at an open laptop",),
        "opening shot",
        "Open on the presenter at an open laptop.",
    ),
    "green_sweater_no_laptop": (
        ("green-sweater discussion shot",),
        "opening shot",
        "Use the green-sweater discussion shot with the laptop out of frame.",
    ),
    "wrapper_in_first_second": (
        ("salted caramel creme wrapper",),
        "opening shot",
        "Show a legible Salted Caramel Creme wrapper in the first second.",
    ),
    "rider_holding_bar": (
        ("train rider visibly holding",),
        "opening shot",
        "Introduce the bar in the train rider's hand.",
    ),
    "finserv_pdf_cover": (
        ("only the financial-services pdf",),
        "PDF cover",
        "Use the Financial Services PDF cover with the edition name visible.",
    ),
    "general_pdf_cover": (
        ("general engineering pdf this flight",),
        "PDF cover",
        "Use the general engineering cover with no Financial Services label.",
    ),
    "tilted_dresser_demo": (
        ("tilted dresser and open drawers",),
        "demonstration image",
        "Use the image that shows the tilted dresser with open drawers.",
    ),
    "anchoring_safety_headline": (
        ("written anchoring safety headline",),
        "headline and caption",
        "Use the written anchoring safety headline and model-check caption, without the tilt demonstration.",
    ),
    "light_silver_device": (
        ("light silver device hero",),
        "device finish",
        "Use the light silver device hero.",
    ),
    "dark_device": (
        ("dark device hero",),
        "device finish",
        "Use the dark device hero, not a silver front-and-back render.",
    ),
    "telugu_body_copy": (
        ("telugu body copy",),
        "body copy language",
        "Write the offer explanation in Telugu body copy.",
    ),
    "english_body_copy": (
        ("only the english body copy",),
        "body copy language",
        "Keep the signed-off English body copy.",
    ),
    "black_shoe_sku": (
        ("black sku placement",),
        "product variant shown",
        "Show the all-black shoe.",
    ),
    "white_shoe_sku": (
        ("white sku display",),
        "product variant shown",
        "Show the white shoe with a light upper and contrasting Swoosh.",
    ),
    "solo_counter_sequence": (
        ("solo kitchen-counter sequence",),
        "video footage",
        "Use the solo kitchen-counter sequence.",
    ),
    "shared_meal_table": (
        ("shared meal table visibly on screen",),
        "video footage",
        "Keep the shared meal table on screen in the played window.",
    ),
}


def match_creative_rule(reason):
    text = str(reason).lower()

    for key, (phrases, _, _) in CREATIVE_RULES.items():
        if all(phrase in text for phrase in phrases):
            return key

    return None


def is_spend_cap_only(reason):
    text = " ".join(str(reason).split()).lower()
    text = re.sub(
        r"^cross-check this unit against the same placement sign-off\.\s*",
        "",
        text
    )

    if match_creative_rule(text):
        return False

    return any(re.search(p, text) for p in SPEND_CAP_PATTERNS)
