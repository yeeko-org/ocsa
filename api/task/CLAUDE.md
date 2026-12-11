# `task/` — data-entry staff activity and hours worked

Measures how much each user works on the platform without anyone logging a workday: the app stores activity traces (clicks in the dashboard, scraping blocks, tasks outside the platform) and from them derives *spend groups* (`spend_groups`), continuous work intervals whose sum is the day's hours. It feeds the front's `dashboard/activity` view, used to monitor and pay the data-entry team's work.

## Data model (`models.py`)

- **`ClickHistory`** — one row per relevant interaction with a record: `user`, `date_start` (`auto_now_add`; it is the only timestamp, there is no end), `action` (`opened` / `created` / `updated` / `mention_child`) and four optional, mutually exclusive FKs that say what was acted on: `note`, `article`, `project`, `location`. Clicks are never deleted: those four FKs are `SET_NULL` and, when the record is deleted, a `pre_delete` signal (`signals.py`) leaves its trace in `deleted_origin` (model, id, label, date; for locations, also their project); `user` is `PROTECT`. A migration that deletes with historical models does not fire the signal and must write the trace itself.
- **`OfflineTask`** — work declared by hand that leaves no trace on the platform: `date_start`, `date_end`, `activity_type` (`OFFLINE_TYPES`: reunión semanal, reunión, capacitación, otro), optional `name`, M2M `users` (one task can cover several people) and `user_added`.
- **`ScrapedRecord`** — third input, lives in `api/source/models.py::ScrapedRecord`: each scraping block has real `user`, `date_start` and `date_end`.

Clicks are not created by the front: the server writes them from `ClickHistoryMixin` (`api/api/views/common_views.py::ClickHistoryMixin`), which each ViewSet enables by declaring `click_actions`. Today only `ArticleViewSet` (`opened`), `NoteViewSet` (`opened`, `updated`), `ProjectViewSet` (`opened`, `created`, `updated`) and mention creations, which are attributed to the parent note with the `mention_child` action. The short list is intentional: every extra action inflates the hours.

## How hours are derived

A click is an instant, not an interval, so time is rebuilt in two steps: first each activity gets a *padded* duration, then the overlapping ones are merged.

**1. Padding** (`api/api/views/task/serializers.py:19`). `ActivitySerializer` exposes `real_start = date_start − pad_before` and `real_end = date_end + pad_after`, with the `reals` pair (minutes) different per activity type:

| Activity | `reals` (before, after) | `date_end` |
|---|---|---|
| `ScrapedRecord` (`activity_type: "task"`) | 5, 10 | the block's real one |
| `ClickHistory` (`"click"`) | 3, 8 | nonexistent → `date_start + 5 s` |
| `OfflineTask` (`"offline"`) | 8, 12 | the declared one |

The padding is the working hypothesis: a click assumes 3 minutes of work before and 8 after. The gap tolerance comes from there; it is not declared as a threshold anywhere but **emerges from the sum of neighboring paddings**: two clicks merge if they are less than 8 + 3 = 11 minutes apart; between a scrape and a click the tolerance is 10 + 3 = 13; between two offline tasks, 20.

**2. Merge** (`activity.py`, `BuildSpendGroups`). With activities sorted by ascending `real_start` (`api/api/views/task/__init__.py:73`), a single pass: if the next one's `real_start` exceeds the open group's `end`, it closes the group and opens another; otherwise it extends `end` to the maximum. Each closed group stores `start`, `end` and `seconds`. The result is disjoint intervals, and the sum of their `seconds` is the hours worked.

Consequences when using these numbers:

- Every isolated session costs the full padding — a lone click is worth 11 min 5 s. With scattered activity the metric overestimates; with dense activity it converges to real time.
- `seconds` uses `timedelta.seconds` (`activity.py:13`), which drops the days: a group longer than 24 h would be miscounted. It does not happen today, but it is a limitation, not a decision.
- `clean_activities` deletes `real_start`/`real_end` before responding: the front receives the activities with their original times and the groups already computed, never the padded ones.
- `rebuild_spend_groups` (a second merge pass over the already formed groups) is written but disabled; with sorted input it is redundant.

## Endpoints

- `GET /activity/?days_ago=60&user=<id>` → `ActivityView` (`api/api/views/task/__init__.py:45`): returns `{activities, spend_groups}` for the authenticated user, joining the three sources filtered by `date_start >= now − days_ago`. The `user` parameter is honored only if the requester `is_staff`.
- `offline_task/` → `OfflineTaskViewSet`, creation and editing of offline tasks (sets `user_added` to the request's user).
- `ClickHistoryViewSet` exists in the same file but **is not registered** in `api/api/urls.py`: clicks are not created through the API.

## Front-end consumption

`nuxt/components/dashboard/activity/`, mounted in `nuxt/pages/dashboard/activity.vue`; `activities` and `spend_groups` live in the main store (`nuxt/store/index.js`, action `fetchActivities`).

- `ActivityHolder.vue` builds the calendar. The day is not the calendar day: each activity and each group is assigned by subtracting 5 hours from its start (`start.subtract(5, 'hours')`), so the workday runs from 05:00 to 05:00 of the next day and a late night of work counts toward the previous day. The day's hours are `sum(group.seconds) / 3600` — the front recomputes nothing, it only sums what the API returned — and it accumulates hours per week, closing on Sunday.
- `ActivityViz.vue` draws each day as a d3 timeline from 04:50 to 05:10 of the next day: the `spend_groups` as a background band and the activities in three lanes by type (offline, click, task), colored by subtype (`offline_type`) or by touched model (`model`).
- `OfflineEdit.vue` is the dialog for declaring offline tasks on a calendar day.
