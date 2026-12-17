---

description: "Task list for Feature 003 - Product Review AI Studio"
---

# Tasks: Product Review AI Studio (Review Affiliate)

- [x] T001 Add `product_review_projects` table to `muse2api/db.py` per `data-model.md`
- [x] T002 Implement `ProductReviewService` (analyze, styles, script, rewrite dialogue, scene image, merge video + TTS + SRT) in `muse2api/services/product_review.py`
- [x] T003 Implement `/studio/api/gemini/product/*` and `/studio/api/product/merge-videos` routes in `muse2api/api/routes/product_review.py` and register in `muse2api/app.py`
- [x] T004 Build `Review Affiliate` view (`view-product-review`) in `muse2api/web/studio.html` and `muse2api/web/js/studio.js`
- [x] T005 Add integration tests in `tests/integration/test_product_review_api.py` and run `pytest tests/ -v`
