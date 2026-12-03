#  Seller reviews (database operations)
# Ezaria Alexander

from db import get_connection


def get_reviews(storefront_id):
    """Returns {"average": float, "count": int, "reviews": [...]} for one storefront."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT r.id, r.rating, r.comment, r.created_at, u.username
            FROM reviews r
            JOIN users u ON u.id = r.buyer_id
            WHERE r.storefront_id = %s
            ORDER BY r.created_at DESC;
            """,
            (storefront_id,),
        )
        rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    #turn each db row into dictionary the websice can read as JSON
    reviews = [
        {"id": r[0], "rating": r[1], "comment": r[2], "created_at": r[3].isoformat() if r[3] else None, "reviewer": r[4]}
        for r in rows
    ]
    #Average is 0 when there arent any reviews so there is no dividing by 0 issue
    count = len(reviews)
    average = round(sum(r["rating"] for r in reviews) / count, 1) if count else 0
    return {"average": average, "count": count, "reviews": reviews}


def find_reviewable_order(buyer_id, storefront_id):
    """
    Returns the id of a PAID order by this buyer that contains an item from this
    storefront and has not been reviewed yet. Returns None if there is none.
    """
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT o.id
            FROM orders o
            JOIN order_items oi ON oi.order_id = o.id
            JOIN listings l ON l.id = oi.listing_id
            WHERE o.user_id = %s
              AND l.storefront_id = %s
              AND o.payment_status = 'paid'
              AND NOT EXISTS (
                  SELECT 1 FROM reviews r
                  WHERE r.order_id = o.id AND r.storefront_id = l.storefront_id
              )
            ORDER BY o.created_at DESC
            LIMIT 1;
            """,
            (buyer_id, storefront_id),
        )
        row = cur.fetchone()
    finally:
        cur.close()
        conn.close()
    return row[0] if row else None


def add_review(storefront_id, buyer_id, order_id, rating, comment):
    """Inserts a review and returns its id."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            INSERT INTO reviews (storefront_id, buyer_id, order_id, rating, comment)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id;
            """,
            (storefront_id, buyer_id, order_id, rating, comment),
        )
        review_id = cur.fetchone()[0]
        conn.commit()
        return review_id
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()