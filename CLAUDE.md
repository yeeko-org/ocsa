# OCSA — monorepo

Observatorio de Conflictos Socioambientales (Universidad Iberoamericana): data on socio-environmental conflicts, mega-projects, actors, impacts and events in Mexico from 2017 to present, built from newspaper articles (La Jornada, Reforma, Proceso).

Event types: violence against activists · collective actions · legal resources (against/in favor of projects). Impact types: social · environmental.

## Structure

| Path | What it is |
|---|---|
| `api/` | Django + DRF over PostgreSQL — see [api/CLAUDE.md](api/CLAUDE.md) |
| `nuxt/` | Nuxt + Vuetify front (editorial dashboard and public map) — see [nuxt/CLAUDE.md](nuxt/CLAUDE.md) |
| `docs/` | Submodule of the **private** repo `yeeko-org/ocsa-docs` — the monorepo's private half. Holds the documenter graph (ADRs, tasks, records) **and** a private vault that is not part of the graph: the `deploy` skill (`skills/`), the age key for `api/utils/data_private/*.age` (`keys/`), and the doc-path checker (`scripts/`). Vault lives here because it's the only private repo in a public monorepo (docs `adr-0020`) |
| `.claude/skills/` | Skills for the whole monorepo, both sides |

`docs/` needs access to the private repo. Without it the directory stays empty and `.claude/skills/deploy` is a dangling symlink — that is expected. With access: `git submodule update --init`.

## Commits

Prefix `[api]` or `[nuxt]` when the commit touches one side only; no prefix when it is cross-cutting (root files, submodule, skills).

The `docs/` pointer rides inside the code commit that motivated the docs change, at most once per branch — never as a stand-alone «docs: puntero» commit, except at merge with `main` if the branch left docs progress unpinned.

## Testing

Unit suites on the api and nuxt sides, plus re-runnable diagnostics that hit real services and cost money. See [TESTING.md](TESTING.md) before running any.

## Scheduling

Whether work is covered by a budget never decides if or when it is scheduled, and is not asked.

## Writing for the clients

Any text addressed to the OCSA clients is written in non-technical language by default; technical detail goes only as a complement, when needed.
