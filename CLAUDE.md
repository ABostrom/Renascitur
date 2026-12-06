# Renascitur: how the world is put together

This repo is Aaron's D&D (Dungeons & Dragons) world, Renascitur: eight years of lore kept as an Obsidian
wiki under `docs/`. The lore lives on `master`. The history engine (`feat/history-engine` and its
`ticket/*` branches) is a separate project: never change it from lore work, and never bring engine
files onto `master`.

Read this before adding or changing a note. Run the checker before every commit.

## The golden rule: ask, don't guess

When the text doesn't clearly say something (who leads a faction, which province a city is in,
whether two similar pages are one thing, which type a borderline note is), ask Aaron. A blank field
is fine. A plausible but invented fact is not, because it looks like canon once committed.

Mechanical things need no asking: dates from git, links implied by the folder a note sits in, a
template's empty headings, the same name spelled two ways.

## Types and where they live

Every note has `type:` in its frontmatter and starts from `templates/<Type>.md`.
`Realms/Renascita/` is shortened to `R/` below.

| Type | What it is | Folder |
|---|---|---|
| continent | a landmass | `R/Geography/<Continent>/<Continent>.md` |
| region | a province or region of a continent | `R/Geography/<Continent>/Provinces/<Region>.md` (or `Provinces/<Region>/<Region>.md` when it has sites of its own) |
| settlement | hamlet to great city, or a hold | `R/Geography/<Continent>/Cities/<Name>.md` (or `Cities/<Name>/<Name>.md` with a `Locations/` folder) |
| landmark | a site: building, ruin, district, shrine | `.../Cities/<City>/Locations/`, `.../Provinces/<Region>/`, `R/Geography/<Continent>/Locations/`, or a society's `Locations/` |
| range | mountains, ridge, single peak (`kind`) | `R/Geography/<Continent>/Mountains/` |
| waterway | river, lake, sea, coast, estuary (`kind`) | `R/Geography/<Continent>/Rivers/` |
| feature | forest, jungle, desert, swamp, plains, tundra, glacier, cavern, reef, volcano (`kind`) | `R/Geography/<Continent>/Features/` |
| faction | a nation, order, cult, guild, tribe or religion (`scale`) | `R/Societies/<Faction>/<Faction>.md`, or `R/Factions/<Cults\|Orders\|Organisations\|Religions>/` |
| house | a great house or noble family | `R/Societies/<Faction>/Great Houses/` |
| organisation | a body inside a faction | `R/Societies/<Faction>/Orders/` (or `Guilds/`) |
| character | a person | `R/Societies/<Faction>/Characters/`, or `R/Legendarium/Characters/` if they belong to no society |
| tradition | a craft, rite or custom | `R/Societies/<Faction>/Traditions/` |
| culture | a people as a culture | beside the faction it describes |
| race, language, deity, cosmic-force, era, event, myth, prophecy, chronicle, artifact, item, resource, technology, essay | see the template | `Races/`, `Languages/`, `Cosmology/`, `History/`, `R/Legendarium/` |

A country is its society note: the Firebrand Empire is `type: faction`, `scale: nation`. Land
belongs to it through `controlled_by` on regions and settlements.
A sovereign state inside another, like Monaco or Andorra, keeps its own `controlled_by` and names the
state around it in `enclave_of`. Magnus's Rest is the Flamebound's, in Ember Peaks, inside the Empire.

Islands sit in `R/Geography/Islands/<Island>/` and have no continent.

## Connections: always both ways

Hierarchy is held in frontmatter links. When you set the field on the child, add the child to the
parent's list in the same change. `scripts/check_vault.py` flags any pair that only goes one way.

| Child field | Parent list |
|---|---|
| settlement `province:` | region `settlements:` |
| region `continent:` | continent `provinces:` |
| settlement `continent:` | continent `cities:` |
| range `continent:` | continent `mountains:` |
| waterway `continent:` | continent `rivers:` |
| feature `continent:` | continent `features:` |
| feature `province:` | region `features:` |

These links are one-way by design, but always set them:

- **Landmark:** `inside:` its settlement, `province:` its region, `controlled_by:` its owner.
- **Character:** `affiliation:` the factions, houses or orders they belong to. Also set `house:`, `race:` and `location:`.
- **Organisation:** `parent_faction:`.
- **Tradition:** `society:`.
- **Faction:** `leadership:`, `seats_of_power:`, `allied_factions:`, `rival_factions:`.

The checker also confirms each field points at the right type, for example `province:` must be a region.

## Writing frontmatter

- Links are quoted: `continent: "[[Pyrosia]]"`. Lists go one item per line:
  ```yaml
  leadership:
    - "[[Kheros Medani]]"
  ```
- An empty scalar is `''`. An empty list is `[]`. Never fill a field just because the template has a
  default.
- `status:` is `stub` (name only), `draft` (being written) or `canon` (Aaron has settled it).
- `created:` is the day the note first appeared in git. `updated:` is today.
- Keep any extra keys a note already has (`timelines`, `aat-*` for the Timelines plugin, `aliases`,
  `tags`).

## Names and links

- Every note name is unique across the vault. Obsidian links by name, so two notes called
  `Eversoul Grove` break each other.
- Use straight apostrophes in file names (`Lion's Rest`, not `Lion’s Rest`).
- If a note is known by another name, put that name in `aliases:` and link to the real name with
  display text: `[[Magnus's Rest|Magnus' Rest]]`.
- Images go in `images/` at the repo root.

## Adding something: the routine

1. Check it doesn't already exist. Search names and aliases.
2. Copy the template into the right folder and fill only what the text, or Aaron, actually says.
3. Link it upward (continent, province, inside, affiliation...) and add it to each parent's list.
4. Link it sideways in the body, where it's mentioned.
5. Run `python scripts/check_vault.py --only "<its folder>"` and fix what it reports.
6. Commit as `feat(<area>): <what was added>`.

Example, a new town in Pyrosia: create `R/Geography/Pyrosia/Cities/<Town>.md` from
`templates/Settlement.md`. Set `continent: "[[Pyrosia]]"`, plus `province:` and `controlled_by:` if
known. Add `"[[<Town>]]"` to `cities:` on `Pyrosia.md` and to `settlements:` on its region.

## The checker

```
python scripts/check_vault.py              # everything
python scripts/check_vault.py --summary    # counts only
python scripts/check_vault.py --only Geography/Pyrosia
```

It reports untyped notes, unknown types, duplicate names, links to the wrong type of note, one-way
connections and broken links. Most broken body links are lore that hasn't been written yet: those are
a to-do list, not errors to delete. Its rules are the tables at the top of the script: update them
when a template gains a linking field.
