# Seller reviews (routes)
# Author: Ezaria Alexander
# GET  /api/storefronts/<id>/reviews  - anyone can read a storefront's reviews
# POST /api/storefronts/<id>/reviews  - a logged-in buyer posts a review

from flask import Blueprint, request, jsonify

from utils.auth_utils import get_current_user
from models.storefront_model import get_storefront_by_id
from models.review_model import get_reviews, find_reviewable_order, add_review

review_bp = Blueprint("review_bp", __name__, url_prefix="/api/storefronts")
# Longest comment we accept (the page also limits this in the textarea)
MAX_COMMENT_LENGTH = 500


def _reviewable_order_id(user, storefront):
    """Order id the user may review, or None (not logged in, own store, or no unreviewed paid order)."""
    if user is None or storefront["owner_id"] == user["id"]:
        return None
    return find_reviewable_order(user["id"], storefront["id"])


# GET /api/storefronts/<id>/reviews  (public)
@review_bp.get("/<int:storefront_id>/reviews")
def list_reviews_route(storefront_id):
    try:
        storefront = get_storefront_by_id(storefront_id)
        if storefront is None:
            return jsonify({"error": "Storefront not found."}), 404
        data = get_reviews(storefront_id)
        data["can_review"] = _reviewable_order_id(get_current_user(), storefront) is not None
        return jsonify(data), 200
    except Exception:
        return jsonify({"error": "Could not load reviews."}), 500


# POST /api/storefronts/<id>/reviews  (logged-in buyers with a paid order from this store)
@review_bp.post("/<int:storefront_id>/reviews")
def create_review_route(storefront_id):
    user = get_current_user()
    if user is None:
        return jsonify({"error": "Unauthorized: please log in"}), 401

    data = request.get_json(silent=True) or {}
    rating = data.get("rating")
    comment = (data.get("comment") or "").strip()

    # Rating must be a whole number 1-5 (True/False count as numbers in Python, so they are rejected too)
    if not isinstance(rating, int) or isinstance(rating, bool) or not 1 <= rating <= 5:
        return jsonify({"error": "Rating must be a whole number from 1 to 5."}), 400
    if len(comment) > MAX_COMMENT_LENGTH:
        return jsonify({"error": f"Comment must be {MAX_COMMENT_LENGTH} characters or fewer."}), 400

    try:
        storefront = get_storefront_by_id(storefront_id)
        if storefront is None:
            return jsonify({"error": "Storefront not found."}), 404
        
        # Blocks store owners and buyers who never bought from this store or already reviewed
        order_id = _reviewable_order_id(user, storefront)
        if order_id is None:
            return jsonify({"error": "You can review a storefront once after buying from it."}), 403
        
        # An empty comment is stored as NULL
        review_id = add_review(storefront_id, user["id"], order_id, rating, comment or None)
        return jsonify({"id": review_id}), 201
    except Exception:
        return jsonify({"error": "Could not save your review."}), 500