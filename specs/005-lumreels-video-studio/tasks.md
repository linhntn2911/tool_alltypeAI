# Tasks: Video AI Studio (LumReels)

**Input**: `specs/005-lumreels-video-studio/spec.md`, `plan.md`, `data-model.md`

- [x] **T001** Update `.specify/feature.json` and Spec Kit docs (`spec.md`, `plan.md`, `data-model.md`, `tasks.md`)
- [x] **T002** Add `lumreels_jobs` table to `muse2api/db.py`
- [x] **T003** Implement `LumReelsService` in `muse2api/services/lumreels.py` loading `data/video_ai_styles.json` (77 styles, 9 categories), toolchain check, voice preview, and async 4-step pipeline
- [x] **T004** Implement FastAPI routes in `muse2api/api/routes/lumreels.py` and register in `muse2api/app.py`
- [x] **T005** Update `muse2api/web/studio.html` and `muse2api/web/js/studio.js` for `#view-video-ai-studio` matching Light Mode design and 12 screenshots without hardcoding styles
- [x] **T006** Add integration tests in `tests/integration/test_lumreels_api.py` and run `pytest tests/ -v`
