## `source/` module — news-article pipeline

Handles the ingestion of articles (Jornada, Reforma, Proceso) and their conversion into curated notes with structured mentions.

---

## Scraping — access gotchas

**Cloudflare protects La Jornada with three independent controls.** All three must be satisfied or the 403 is permanent:

1. **TLS fingerprint** — only `curl_cffi` with `impersonate="chrome"` gets through; with `requests`/`urllib3` the 403 is unavoidable, whatever the User-Agent.
2. **IP reputation** — the EC2 IP (AWS datacenter) gets a 403 when direct, so `PROXY_KEY` (.env, DataImpulse, suffix `__cr.mx` = Mexico route) is indispensable in production. From a residential IP it gets in the way.
3. **Session continuity** — Cloudflare evaluates sessions, not requests: without shared cookies or a chained `Referer`, every URL falls back into the challenge.

`ScraperSession` (`scraper/scraper_base.py`) covers the third: one session per batch, created in `ManagerScraper.__init__` and propagated down to `ArticleScraper`. `get_content` receives it as `session=`; without it, it falls back to a thread-local one. `warmup_url` only applies to sources served as a website. Proceso stays off this path: it goes through `get_json_content` against PressReader.

🚫 **Never add backoff to the 403 retries.** It is a challenge that resolves on the second attempt within the same session, not a rate limit that waiting cures. The former `sleep(2**n)` cost 138 s per day and lost 6 of 8 sections; healthy is ~3.5 s per day.

A `407 NO_USER` = expired proxy credentials, not a code bug.

Diagnostics: `python source/scraper/scraper_access_test.py [YYYY/MM/DD]` (Jornada mode) or `... <url> [--proxy] [--xml]` (any other source).

**Reforma's `mapeo` come at a short scale.** The fractions in the section XML fall ~1.9 % short of the real print area of the PDF, on both axes and without translation: the left edge lands right, the right and bottom edges fall short. `MAPEO_SCALE` in `source/attachment/pdf_crop.py` corrects it. Same place: one folio can carry visually disjoint pieces (the article and an unrelated box), and the crop keeps only the connected component with the largest area.

---

## Attachment regeneration — gotchas

`python manage.py regenerate_note_files --mode reforma|backfill|all [--ids] [--limit] [--dry-run]` covers two disjoint sets of notes: Reforma notes whose only attachment is the auto-generated section front page (`reforma`, regenerated with `replace=True`) and notes with no attachment at all (`backfill`). It relies on `source/attachment/generate_attachment()`, so **it requires an `Article` linked to the note**: without one there is nowhere to get the folio or the date from, and the note is skipped with the reason reported (no content is invented).

**The generator does not reach most of the Reforma universe.** Of the notes whose only attachment is the auto-generated front page, more than half have no `Article` — they are manual captures or notes older than the scraping. Those are out of the command's reach by design; a manual capture with a Jornada or Reforma `link` can gain its `Article` with «Traer información del enlace» (`source/note_from_link.py`), and from there the command does reach it.

**The ones that do have an `Article` carry no `metadata["paginas"]`**: they all fall into `resolve_page_from_section()`, i.e. one section-XML download per note. That is the expensive path, and the one to budget for in the mass run, not the cheap one.

🚫 `--mode backfill` does not touch `Note.pages` (it uses `replace=False`, and `update_note_pages` only runs with `replace=True`). A backfilled note keeps its original `pages` —`None` included— even when the attachment does carry a page code.

**`jornada_html.trim_edges` blows up with `IndexError`** when the node contains only whitespace: after the `lstrip()` of the first string, BeautifulSoup removes the empty node and the following `find_all(string=True)` returns an empty list. Reproducible with article `2025/12/15/003n1pol`.

## Lifecycle of an article

```
ScrapedRecord        ← scraping batch (source + date range)
  └── Article[]      ← raw article with HTML, paragraphs and AI scoring

Article
  ├── criteria / certainty_degree          ← 1st-pass scoring (>100 passes)
  ├── second_criteria / second_certainty_degree ← 2nd-pass scoring (>100 passes)
  ├── pre_capture                          ← JSON with AI-extracted mentions (raw)
  └── pre_capture_meta                     ← per run: prompt name and version, model, token usage, date; null on runs older than the field

Article → Note                             ← editorial conversion
Note(link) → Article                       ← note by link: reverse path, the Note exists before the Article (`source/note_from_link.py`)
Note
  ├── pre_mentions    ← the pre_capture JSON hydrated to Django ids
  ├── frozen_pre_capture ← if True, blocks re-processing
  └── mentions[]      ← confirmed mentions (one per project in the note)

Mention (note × project)
  ├── status_check   ← answer to the project-status question (unanswered / same / changed / prior)
  ├── Impact[]
  ├── Participant[]  →  Actor
  └── Event[]
        └── Involved[]  →  Participant
```

Each pre-captured actor carries the AI's free-text `interest_text` (raw in `pre_capture`, per participant in `pre_mentions`) — semantics in the `ocs-entities` skill (`references/actor.md`). The project status itself is `Project.is_active`; `status_check` only records what the capturer answered — semantics in the `ocs-entities` skill (`references/project.md`).

---

## AI classification — a single path

The four flows inherit from `BaseCriteriaManager` (`source/criteria/__init__.py`) and are triggered with `build_criteria()`:

| Subclass | Triggered from |
|---|---|
| `FirstCriteriaManager`, `SecondCriteriaManager` | `api/api/views/scraping/views.py` |
| `PreCaptureManager` | article and note views |
| `ReclassifyLegalManager` | `manage.py reclassify_legal_events` |
| `First`/`Second`/`PreCaptureManager` via `note_from_link.run_gemini_chain` | the note-by-link thread: calls `build_gemini_request()` + `get_ai_criteria()` directly, only for the passes the article is missing (never overwrites what the batch computed) |

One trap: `first`/`second` emit the subtitle unnumbered because their schema bounds references to `ge=1` and a `[0]` breaks validation. `pdf_import/clean.py` and `source/link_match.py` (`LinkMatcher`, link → print-title matching) stay outside the contract on purpose.

The note-by-link thread (`pipeline_thread`) closes its connection with `connections.close_all()` in the `finally`; the commented-out `connection.close()` in `api/api/views/scraping/views.py` stays as is.

---

## AI-assisted pre-capture

The process is orchestrated by `source/criteria/pre_capture.py` (`PreCaptureManager`). The gate «`second_certainty_degree > 100` and no `Note` yet» belongs to the batch only (`get_articles_objects`, `recover_sections.classify`); the direct routes —`start_pre_capture`, `ArticleViewSet.select` and the note by link— run without it and on articles already linked. `get_ai_criteria` records an empty list from Gemini as `CriteriaError("No response AI service")`; only the note by link reads it as «no relevant mentions» (`is_empty_precapture`), the batch still treats it as an error.

The prompt in use is chosen by the `prompt_name` and `version` class attributes of `PreCaptureManager`; `make_gemini_request` (`source/criteria/__init__.py`) resolves them to `source/prompts/gemini_{prompt_name}_criteria_{version}.txt`. The Pydantic schemas that validate the output JSON are in `source/base_models.py` (`NoteBase`, `MentionBase`, and subclasses).

Hydration (`save_criteria_results`) turns free text from the AI JSON into Django IDs: states → `space_time.State`, municipalities → `space_time.Municipality`, impact types → `impact.ImpactType`, etc.

---

## Article scoring

`Article.sum_degrees()` weights the presence of features in paragraphs:

| Feature | Weight |
|---------|------|
| opponents | 13 |
| social_impacts | 18 |
| ecological_impacts | 24 |
| acts_of_violence | 21 |
| collective_actions | 20 |

---

## Legacy notes from PDF

Pre-scraping notes stored as PDF (they have a `Note`/`NoteFile` but no `Article` with content). `source/pdf_import/` rescues them in two idempotent phases: raw extraction (PyMuPDF → `Article.html_content`) and Gemini cleanup guided by the `Note` title (→ `Article.paragraphs`). Excludes La Jornada. Trigger: `python manage.py import_pdf_notes`. Schema: `PdfCleanResult`.

**The synthetic per-source `ScrapedRecord`** (`pdf_import/utils.py`, fixed range 2017-01-01..2023-05-31) satisfies the NOT NULL FK `Article.scraped` without a migration. It also hosts the articles from a day's listing with no batch that the note by link scrapes, with dates outside its range; `record_article` reclaims them when a real batch goes through that day, and `check_overlapping_records` excludes it so it never blocks a batch.

---

For conceptual definitions of the entities the pipeline produces (project, actor, impact, event, etc.), see the `ocs-entities` skill.
