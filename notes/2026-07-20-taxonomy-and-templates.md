# Taxonomy & Templates — Stage 1 + 2 (2026-07-20)

Companion note to the abandoned `notes/refactor-design.md` / `working-model.md` (still on branch
`refactor/typed-vault-initial-pass`, not merged, kept only for reference). This is a fresh attempt
on a clean branch (`refactor/typed-vault-v2`, forked from `master`), done in small verified stages
after the first attempt created more mess than it fixed (duplicate content, unresolved broken
links, frontmatter fields that were never actually filled in).

## What's done

**Stage 1 — hygiene** (3 commits): fixed the `[[soul]]` case-mismatch (100 broken links, one
alias), fixed 5 broken path-style wikilinks (`docs/` prefix bug + one stale folder-rename
reference), normalized 5 curly-apostrophe filenames/folders to straight quotes across all
referencing links.

**Stage 2 — templates**: all 26 templates rewritten in `templates/`, each checked against real
existing files of that type before being finalized (not designed on paper first). Real files
sampled: Aelar Amakiir (character), House Cannith (house), Weavers of Agony (faction), Leonin
race + Leonin language, The Second Age + Founding of the Pride of Sunreach (era/event), Aeloria
(settlement), Vecna's Prophecy (prophecy).

## Taxonomy (26 types, 6 groups)

- Geography (6): continent, region, settlement, landmark, waterway, range
- People/groups (6): character, race, culture, faction, house, organisation
- Time/history (5): era, event, myth, chronicle, prophecy
- Things (4): artifact, item, resource, technology
- Concepts (4): deity, cosmic-force, tradition, language
- Meta (1): essay
- (`index` is not a type — it's a Dataview dashboard convention for `_meta/`, no template needed)

## Key design decisions

1. **`faction` absorbs the old Societies/ vs Factions/ folder split** via a `scale:` field
   (`nation | order | cult | guild | tribe | religion`). Firebrand Empire and the Weavers of
   Agony cult are both `type: faction`, distinguished by `scale`, not by which folder they live
   in. This is the mechanism for eventually flattening `Realms/Renascita/Societies/` and
   `Realms/Renascita/Factions/` into one place.
2. **Hierarchy lives in fields, not folders.** `continent`, `region`, `inside` (for landmarks
   nested in a city), `affiliation`, `parent_faction`, `seat_city` etc. are explicit frontmatter
   references. A settlement doesn't need to live under `Geography/<Continent>/Cities/` to know
   which continent it's on.
3. **`obsidian-timelines` plugin compatibility preserved.** 35 real files already use
   `aat-event-start-date` / `aat-event-end-date` / `aat-render-enabled` / `timelines`
   frontmatter (the installed `obsidian-timelines` community plugin, config confirmed in
   `docs/.obsidian/community-plugins.json`). The `era` and `event` templates keep these fields
   as first-class, not silently dropped in favor of a from-scratch schema — that would have
   broken 35 real notes' calendar rendering.
4. **`race` keeps the real `aat-race-tier` field** with its existing controlled vocabulary
   (`elder | distinct | variant | mortal-descendant | engineered | aberrant`, confirmed via
   `grep` across 28 real files) rather than inventing a new field name.
5. **`house` mirrors House Cannith's actual hand-authored structure** (Domain / Leadership /
   Headquarters / Political Alignment / Overview) instead of the generic Lineage/Significant
   events/Current status shape from the abandoned attempt, which didn't match anything real.

## Known content debt found (not fixed yet, needs a decision, not a script)

- **Eversoul Grove** genuinely exists twice with different, non-overlapping content:
  `Geography/Mokoweri/Locations/Eversoul Grove.md` (volcanic valley, Solaran-descendant guardian
  spirit) and `Geography/Qethusiyya/Provinces/Al-Ramal/Eversoul Grove.md` (arid desert, gateway
  to Solara). Confirmed pre-existing on `master`, not something the old refactor branch created.
  Needs Aaron's call: two distinct places that happen to share a name, or one should be renamed/
  merged/retired.
- **Blackiron Collective**: `Societies/The Blackiron Collective/The Blackiron Collective.md` is
  an empty stub; `Story/Blackiron Collective/Trial by Steel.md` has real session content. Not
  actually conflicting (one's a reference stub, one's a story), just needs the reference page
  filled in eventually.
- 104 other broken wikilink targets remain, mostly genuine unwritten content (Rexaris, Pyrethane,
  Gnome, Celestial Flame, Yunara, etc.) rather than mechanical fixes — tracked as backlog, not
  addressed in this pass.

## Not started yet (stage 3+)

Section-by-section frontmatter migration (Geography → Societies/Factions → Characters → History
→ Cosmology/Concepts → Things → Story), each its own reviewed commit — deliberately not batched
into one sweep this time. Folder flattening is deferred until migration proves the schema holds.
