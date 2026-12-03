/*
    Hampton Garage 
    Created by Ezaria Alexander - Iteration 5 - 12/3/2026
*/

// The storefront id is the last part of the page address, e.g. /storefronts/5
// (named reviewStoreId so it does not clash with storefrontId in storefront_view.js)
const reviewStoreId = window.location.pathname.split("/").pop();
const REVIEWS_ENDPOINT = `/api/storefronts/${reviewStoreId}/reviews`;

const reviewSection = document.getElementById("reviewsSection");
const reviewSummary = document.getElementById("reviewSummary");
const reviewList = document.getElementById("reviewList");
const reviewForm = document.getElementById("reviewForm");
const reviewRating = document.getElementById("reviewRating");
const reviewComment = document.getElementById("reviewComment");
const reviewMessage = document.getElementById("reviewMessage");

// Turns a number into stars, e.g. 4 becomes ★★★★☆
function toStars(count) {
    return "★".repeat(count) + "☆".repeat(5 - count);
}

// Builds one review on the page: stars, reviewer name and optional comment
function createReviewItem(review) {
    const item = document.createElement("div");
    item.style.cssText = "border-top:1px solid #d1d5db; padding:0.6rem 0;";

    const heading = document.createElement("strong");
    // textContent (not innerHTML) so a review can never inject HTML or scripts into the page
    heading.textContent = `${toStars(review.rating)}  ${review.reviewer}`;
    item.appendChild(heading);

    if (review.comment) {
        const body = document.createElement("p");
        body.textContent = review.comment;
        item.appendChild(body);
    }

    return item;
}

// Draws the summary line and the list of reviews, and shows or hides the form
function renderReviews(data) {
    reviewSummary.textContent = data.count
        ? `${toStars(Math.round(data.average))} ${data.average} out of 5 (${data.count} review${data.count === 1 ? "" : "s"})`
        : "No reviews yet.";

    reviewList.innerHTML = "";
    data.reviews.forEach((review) => reviewList.appendChild(createReviewItem(review)));

    // The server decides: the user bought here, is not the owner, and has not reviewed that order yet
    reviewForm.style.display = data.can_review ? "block" : "none";
}

// Asks the server for the reviews and draws them
async function loadReviews() {
    try {
        const response = await fetch(REVIEWS_ENDPOINT);
        if (!response.ok) throw new Error("Bad response");
        renderReviews(await response.json());
    } catch (error) {
        console.error("Error loading reviews:", error);
        reviewSummary.textContent = "Could not load reviews.";
    }
}

// Sends the new review to the server, shows any error, then reloads the list
async function submitReview(event) {
    event.preventDefault();
    reviewMessage.textContent = "";

    try {
        const response = await fetch(REVIEWS_ENDPOINT, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                rating: parseInt(reviewRating.value, 10),
                comment: reviewComment.value
            })
        });
        const result = await response.json();

        if (!response.ok) {
            reviewMessage.textContent = result.error || "Could not post your review.";
            return;
        }

        reviewComment.value = "";
        loadReviews();
    } catch (error) {
        console.error("Error posting review:", error);
        reviewMessage.textContent = "Could not post your review.";
    }
}

// Only run on pages that contain the Reviews section
if (reviewSection) {
    reviewForm.addEventListener("submit", submitReview);
    loadReviews();
}