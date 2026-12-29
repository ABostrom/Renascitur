# Renascitur: how the world is put together

This repo is Aaron's D&D (Dungeons & Dragons) world, Renascitur: eight years of lore kept as an Obsidian
wiki under `docs/`. The lore lives on `master`. The history engine (`feat/history-engine` and its
`ticket/*` branches) is a separate project: never change it from lore work, and never bring engine
files onto `master`.

On Aaron's PC the lore lives in `Documents\Renascitur-Lore` (a clone on `master`; open this one in
Obsidian) and the engine in `Documents\Renascitur`. The lore clone's `origin` is that engine folder.

Read this before adding or changing a note. Run the checker before every commit.

## The golden rule: ask, don't guess

When the text doesn't clearly say something (who leads a faction, which province a city is in,
whether two similar pages are one thing, which components a borderline note has), ask Aaron. A blank field
is fine. A plausible but invented fact is not, because it looks like canon once committed.

Mechanical things need no asking: dates from git, links implied by the folder a note sits in, a
template's empty headings, the same name spelled two ways.

## Components and where notes live

A note is built from components. `components:` in its frontmatter lists them, and each component
is a template in `templates/` that brings its own fields. Most notes have one component. A note can
have several when it is several things at once:

```yaml
components: [region, feature]   # Aurora Forest: a province that is also a forest
```

The first component decides which folder the note is filed in. Fields are the union of the
components' fields. Where two components both use `kind`, give it a list (`kind: [peak, volcano]`).
To add a component in Obsidian, insert its template into the note: Obsidian merges the properties.
Afterwards, check that `components:` lists both.

Never make two notes with the same name for one thing that plays two roles. Give the one note both
components instead.

`Realms/Renascita/` is shortened to `R/` below.

| Component | What it is | Folder, when it comes first |
|---|---|---|
| realm | a plane of existence: Renascita, Elementis, Infernum... (`parent_realm` for Elementis Aqua and the like) | `Realms/<Realm>/<Realm>.md` |
| continent | a landmass | `R/Geography/<Continent>/<Continent>.md` |
| region | a province or region of a continent | `R/Geography/<Continent>/Provinces/<Region>.md` (or `Provinces/<Region>/<Region>.md` when it has sites of its own) |
| settlement | hamlet to great city, or a hold | `R/Geography/<Continent>/Cities/<Name>.md` (or `Cities/<Name>/<Name>.md` with a `Locations/` folder) |
| landmark | a site: building, ruin, district, shrine | `.../Cities/<City>/Locations/`, `.../Provinces/<Region>/`, `R/Geography/<Continent>/Locations/`, or a society's `Locations/` |
| shop | added to a landmark that sells things: `components: [landmark, shop]` (`kind`, `renown`, `prices`, `stock`, `short_of`, `supplied_by`) | with its landmark |
| range | mountains, ridge, single peak (`kind`) | `R/Geography/<Continent>/Mountains/` |
| waterway | river, lake, sea, coast, estuary (`kind`) | `R/Geography/<Continent>/Rivers/` |
| feature | forest, jungle, desert, swamp, plains, tundra, glacier, cavern, reef, volcano (`kind`) | `R/Geography/<Continent>/Features/` |
| faction | a nation, order, cult, guild, tribe or religion (`scale` says which) | `R/Societies/<Faction>/<Faction>.md`, whatever its scale |
| house | a great house, noble family or clan | `R/Societies/<Faction>/Great Houses/` (or `Clans/`) |
| organisation | a body inside a faction | `R/Societies/<Faction>/Orders/` (or `Guilds/`) |
| character | a person | `R/Societies/<Faction>/Characters/`, or `R/Legendarium/Characters/` if they belong to no society |
| celestial | a sun, black sun, moon, star, constellation or remnant in the sky (`kind`, `remembers`) | `R/Sky/` (constellations in `R/Sky/Constellations/`) |
| title | a title that passes between holders: Forgeborn Prime, Emperor (`holders` in order) | beside what it belongs to |
| tradition | a craft, rite or custom | `R/Societies/<Faction>/Traditions/` |
| item | a thing somebody can hold: `owner` or `location` says where it is, `rules` which book item it plays like (its history: `maker`, `bearers`, `seen_at`, `lost_in`, `sought_by`) | `R/Legendarium/Items/` |
| monster | a creature with a lair, a past and a weakness (`rules` is the book stat block it plays by, `challenge`) | `R/Legendarium/Monsters/` |
| book-creature | a book's stat block, on the PC only (`scripts/creatures.py`) | `docs/Rulebooks/Creatures/`, which Git ignores |
| account | what somebody says about a note, which may not be so (`about`, `kind`, `told_by`) | `Story/Rumours/` |
| campaign | a campaign's premise, theme and arc (`setting`, `leads_to`, `follows`; `party_level` and `party_size`, which encounters go by) | `Story/<Campaign>/<Campaign>.md` |
| handout | something the players are given in play: a letter, notice, map or contract (`campaign`, `from`, `reveals`) | `Story/<Campaign>/Handouts/` |
| session | a plan for one session of a campaign, and notes after play (`campaign`, `session`, `played_on`) | `Story/<Campaign>/Sessions/` |
| scene | a standalone piece of play a session can use: an arrival, encounter or trial (`location`, `npcs`, `factions`) | `Story/<Campaign or setting>/` |
| culture | a people as a culture (`professions` are its own trades) | beside the faction it describes |
| profession | a trade or office people hold (`shared` when every culture has it, `cultures`, `work`, `serves`) | `R/Societies/Professions/` |
| race, language, deity, cosmic-force, era, event, myth, prophecy, chronicle, artifact, resource, technology, essay | see the template | `Races/`, `Languages/`, `Cosmology/`, `History/`, `R/Legendarium/` |

A country is its society note: the Firebrand Empire is `components: [faction]`, `scale: nation`. Land
belongs to it through `controlled_by` on regions and settlements.
A sovereign state inside another, like Monaco or Andorra, keeps its own `controlled_by` and names the
state around it in `enclave_of`. Magnus's Rest is the Flamebound's, in Ember Peaks, inside the Empire.

Islands sit in `R/Geography/Islands/<Island>/` and have no continent.

## Connections: always both ways

Hierarchy is held in frontmatter links. When you set the field on the child, add the child to the
parent's list in the same change. `scripts/check_vault.py` flags any pair that only goes one way.

| Child component and field | Parent component and list |
|---|---|
| settlement `province:` | region `settlements:` |
| region `continent:` | continent `provinces:` |
| settlement `continent:` | continent `cities:` |
| range `continent:` | continent `mountains:` |
| waterway `continent:` | continent `rivers:` |
| feature `continent:` | continent `features:` |
| feature `province:` | region `features:` |
| character `titles:` | title `holders:` |
| celestial `paired_with:` | celestial `paired_with:` |
| cosmic-force `part_of:` | cosmic-force `members:` |
| profession `cultures:` | culture `professions:` |
| tradition `professions:` | profession `traditions:` |
| profession `form_of:` | profession `forms:` |

These links are one-way by design, but always set them:

- **Landmark:** `inside:` its settlement, `province:` its region, `controlled_by:` its owner.
- **Character:** `affiliation:` the factions, houses or orders they belong to. Also set `house:`, `race:` and `location:`.
- **Organisation:** `parent_faction:`.
- **Tradition:** `society:`.
- **Faction:** `leadership:`, `seats_of_power:`, `allied_factions:`, `rival_factions:`.

The checker also confirms each field points at the right kind of note: `province:` must point at a note
with the region component, for example. Connection rules apply to each component a note has.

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
2. Copy the template for its first component into the right folder, insert any others, and fill only what the text, or Aaron, actually says.
3. Link it upward (continent, province, inside, affiliation...) and add it to each parent's list.
4. Link it sideways in the body, where it's mentioned.
5. Run `python scripts/check_vault.py --only "<its folder>"` and fix what it reports.
6. Submit with `python scripts/submit.py -m "feat(<area>): <what was added>"`.

Example, a new town in Pyrosia: create `R/Geography/Pyrosia/Cities/<Town>.md` from
`templates/Settlement.md`. Set `continent: "[[Pyrosia]]"`, plus `province:` and `controlled_by:` if
known. Add `"[[<Town>]]"` to `cities:` on `Pyrosia.md` and to `settlements:` on its region.

## Characters: roles, kin and the generator pack

- `role` is a neutral key (`head`, `ruler`, `priest`, `steward`, `captain`) and `role_of` links what it
  is held over. The wording (Reeve, Kadkhuda, Sultana...) comes from `.lorewright/roles.toml`, by
  culture and by what the role is of. Don't write titles into `role`.
- Kin are links and go both ways: `spouse` with `spouse`, `parents` with `children`, `friends` and
  `rivals` with themselves. The checker flags one-way pairs.
- An aim is what somebody is set on now (`aim`, `aim_about`), with whoever is in the way in `blocked_by`
  (their `blocks` answers it). `wants` are what they have always wanted.
- `.lorewright/` holds the generator pack (generators, pipelines, lists, name grammars). Generated
  notes are data only; the gaps a run reports (`lorewright gen village --each region`) are lore
  still to be settled, so ask Aaron rather than filling them in.

### The generator pack

`lorewright gen <name> --from "<note>"` drafts; `--seed` picks another, `--lock` writes the notes.

| Start from | Generators |
|---|---|
| a region | `history`, `ruin`, `village`, `town`, `road` (travellers and a wayside), `wayside`, `company`, `religion`, `tradition`, `legend`, `omen`, `job` |
| a settlement | `history`, `person`, `household`, `family`, `tavern`, `building`, `local-faction`, `religion`, `company`, `tradition`, `legend`, `omen`, `villain`, `job`, `weapon`, `keepsake`, `shop` (its keeper, priced stock, special pieces, customers and perhaps a secret), and `tensions` (two rival factions, a faith, a family, a rumour and a job at once) |
| a faction, house or order | `member`, `history` |
| an event | `history` (what came of it) |
| a ruin | `ruin` (fills in only what it leaves blank: who built it, what ended it, what was lost there), `history` |
| a god | `religion` |
| a character | `weapon`, `keepsake`, and `shop` (the shop they keep) |
| a shop | `ware` (one more special piece), `shop-secret` |

Any of a region, settlement, landmark, faction, house, organisation or character also starts `magic-item` and
`hoard` (coins, gems, art, potions, a few magic items and what is said of the best). An item or a character starts `rumour`, and an item `rumours`.
`encounter` starts from any of those too, or a feature or range. `monster` starts from a region, settlement, landmark, feature, range or scene.

With `--at x,y` in place of `--from`, a run uses the nearest town or the region at that point on the map.
Locking in there also pins the first note on the map, which is right for a village and wrong for a
person: start people, faiths and rumours from the town's note.

- A religion is a faction with `scale: religion` (or `cult`). It prays to a god the world already has, or to
  none. A local faction is an organisation in `Guilds/`. Gods, ages, races and languages have no
  generator on purpose: those are decided, not rolled.
- `publish: false` keeps a note off the public site. Villains, hidden cults and their members get it.
- A callout stays off the public site only when its title is exactly `Behind the screen`. Anything after those words
  (`Behind the screen: open threads`) publishes it. Put a heading in bold on the first line inside instead.
- The lists are also tables to roll on or choose from by hand, in `docs/Story/Tables/`.
  `scripts/table_notes.py` writes those notes from the lists (a step of `submit.py`): edit the list.
- A people decides nearly everything: `lists/cultures.toml` says which factions and places count as
  which people, and lists end in it (`customs-thraysian`, `trades-dwarven`). `holds.toml` sorts the four
  dwarven holds and `bodies.toml` the kinds of faction `member` takes its posts from
  (`posts-khadiyat`). A new faction needs adding to these. List files are lower case.
- Started from a place or person that is there, a run adds only what is missing: `existing` on a stage says how to
  find what is there. The `aims` stage gives some of the people made an aim against a real neighbour.
- `threads/` says what counts as unsettled round a place (blocked aims, rivals, an inn nobody keeps).
  `lorewright gen threads --from "<town>"` lists them, each with the command that makes a job of it.
- To add an entry, edit the list. A list ending in a people, a trade or a terrain is joined to the
  plain one; it needn't exist.
- Names come from `names/`, one grammar a people. `mokoweri-places`, `arcturian-places` and
  `velkhar-places` name places only: how those peoples name themselves isn't settled, so their people
  come out unnamed and can't be locked in until someone names them.
- A person's `culture` links to its note. So does a `profession` that has one: only everyday trades (Smith, Weaver)
  and the ones a people is known for (Yaeger, Bone Carver) get a note, written `"[[Smith]]"` in the `trades-`,
  `road-` and `posts-` lists. The rest are plain words. Don't make a note for a trade with nothing to say of it.
- A regular trade under a people's or a place's own significant name has `form_of:` that trade: Reef-pilot is a
  Sailor, Earth Mother a Healer. Fill it only where the lore or Aaron says so.
- How one people goes about a trade is a tradition, not another profession: Stormforging has `professions:`
  Smith, and a Stormbound smith has it as their `craft`.
- Shops: a town is never given a kind of shop it has, and somebody living there with the right trade and no
  shop becomes the keeper before anyone new is made. What a keeper hides is a scene in `Story/Secrets/`,
  which is never public; a secret master's hidden piece is an item with `publish: false`. Never put the
  secret in the shop's or the keeper's own note. Prices in lists are for a fair shop: `{8-12*} sp` is rolled, and
  `*` makes it follow the shop's `prices`.
- **Magic items.** Common to rare ones are the books' own, by name. Very rare and above are this world's: a new name,
  look and past, with `rules` naming the book item they play like. The rarer, the longer the past. `scripts/magic_items.py
  --from <5etools folder>` writes the lists (`magic-items-*`), and the rules as notes in `docs/Rulebooks/`, which Git
  ignores. **Never commit rules text**: this repo is public. `rules` is plain text, not a link, because only the PC has the note.
- **Hoards.** `hoard` makes an item note in `R/Legendarium/Hoards/`, never public, that lists its treasure in `stock` and its
  magic items in `found_with`. `challenge` (0 to 4, 5 to 10, 11 to 16, 17 and up) scales all of it: rolled from how great the
  place or holder is, or given with `--pin "treasure.0.challenge=11 to 16"`. Stones and art are worth what the books say
  (`gems-<gp>`, `art-<gp>`). Each people has its own in `art-low-`, `art-high-` and `hoard-in-`, and each hold its stones
  (`gems-<gp>-<hold>`). What a piece shows or was taken from is a note linked to the place (`art-tie-`).
- **Encounters.** `encounter` makes a scene in `Story/Encounters/` for a party: `--pin encounter.0.party_level=9`, `party_size`
  and `difficulty` (low, moderate, high), or a campaign's own `party_level` and `party_size`. Who is there comes from the notes,
  the first that answers: a ruin's `dangers`, a villain's `scheme`, a faction at odds with whoever rules, then what lives in that
  country (`_country`, by people). `drawn_from` says which. `body-creatures.toml` says what each faction
  sends: a new faction needs adding. Never more than two creatures to a character, or one at levels 1 and 2 (`_crowd`). The XP to spend is the free SRD 5.2's.
- **History.** `history` makes two or three events, what came of them, and the marks they left: ruins, lost things, and people who still
  want them, often with a rival. `ruin` does the same for one ruin, new or already written. Events go in `docs/History/<Age>/`, dated by
  `.lorewright/calendar.toml`: the present is 4A 256, the Third Age has an order and no years, and `start` on the Fourth Age only places it
  after the Second. `kind`, `over`, `outcome`, `cost` and `remembered` say what happened; who was right is never said.
  - One-way links: `ruined_in` (ruin to event), `marked_by` (character to event), `lost_in` (item to event). `caused_by` always; `caused` on the earlier event only when the same run made it.
  - How somebody tells it is an account in `Story/Tellings/` (`claim`, `date` if they put it at another time), never public, always `unsettled`:
    which telling is true is Aaron's to decide.
  - Nothing that is there in 4A 256 is said to have ended. What isn't a ruin comes through whatever happens to it, and a place can be lost for a
    while (`downfall`: taken, burned or left) only with the `recovery` that follows in the same run. `lists/never-falls.toml` names the major
    places that are never lost at all, nor anything inside them. A house that still stands is never the family that fell. Endings are in
    `event-outcomes-end` and the `end-event` names, for ruins only: keep them out of the other lists.
  - Great Houses are kept out of anything before 4A 100, but for the two older than the Empire, House Silverhand and House Lyrandar
    (`lists/older-houses.toml`). Those also get events in the Third Age, in cities that fell in the Schism (`lists/old-coast.toml`). The Empire's
    cities were built after the Schism: nothing happens in them before 4A 100, except in Old Westgate, which is older. Only holds, Khalgar and ruins otherwise
    get events in the Third Age. An event nobody has placed gets nothing lost or ruined.
  - The lists are `event-*`, `lost-things*`, `builders-*` and `tellings-*`; `threads/ruin-past` and `threads/lost` find what is still open.
- In a generator, `cases` are tried in alphabetical order, so `"*"` comes before a word: put the general case in `else`. Only `*` is a wildcard.
- **Monsters.** From challenge 11 the strongest creature is this world's own: a `monster` note, never public, whose name and past
  say nothing of the book. It always has a hoard (from `treasure`); a hard
  fight mostly does, and few others: `--pin encounter.0._hoard=yes` gives one anyway. Aberrations are the common threat; slaads and dinosaurs
  are only in Mokoweri. `scripts/creatures.py --from <5etools folder>` writes the stat blocks in `docs/Rulebooks/Creatures/`
  (add `--lists` to rewrite the `creature*` lists: names, challenge, sort, terrain, book and page, **never rules text**).
- `hidden_fields: [curse, location]` on a note keeps those fields off the public site. The repo still shows them.
- A rumour's `kind` is true, out of date, mistaken or a lie, by what the item's own note says. `unsettled` means the
  item's note doesn't say who has it or where it is: that is Aaron's to decide.
- Bands go in the society's `Companies/`; items in `R/Legendarium/Items/`.
- After editing: `lorewright gen check`, then a few runs from different peoples.

## Writing stories

Before writing or revising a story, scene or any narrative passage, read `scripts/prose/SKILL.md`. Its
`appraise.py` points at weak sentences among their neighbours, and at rhythm, tempo and tension across paragraphs.

## Reasoning about connections (Lorewright CLI)

Before working out how notes relate by reading them one by one, ask the CLI (`lorewright`, or
`lorewright-cli.exe` on the PC; add `--json` for short machine answers):

`lorewright commands` lists every command (`--json` for usage, options and examples), and
`lorewright <command> --help` explains one. The Lorewright skill in `.claude/skills/lorewright/`
(and `.agents/skills/lorewright/` for other agents) has the rules and recipes; refresh it with
`lorewright agents --write` after Lorewright updates.

- `ties <note>`: every link out and in, by field, plus worked-out kin.
- `refs <note> [--depth 2] [--where q | --view v]`: who links to it, by field, with the sentence
  behind each text mention; `--depth` follows the references back. The quickest way to find what
  the vault says about something.
- `around <note> --depth 2 [--where q | --view v]`: everything within n links, by distance and
  trait (e.g. `around Vecna --depth 2 --where character`).
- `chains <a> <b>`: the ways two notes are linked, shortest first, quoting each text link.
- `relation <a> <b>` / `kin <note>`: blood and marriage, from `parents`, `children`, `spouse`.
- `path <a> <b> [--via fields]`: the shortest chain of links between two notes.
- `sides <faction> [<faction>]` and `tensions`: who stands where, and ties across rival sides.
- `titles [note]`: how each role reads.
- `context <note>`, `get <note> --fields a,b`, `query '<expr>' --select a,b`: narrow reads.
- `claims <note>`, `lies`, `believes <holder>`, `who-knows <Note#^id>`: the knowledge format (truths,
  lies, beliefs; see Lorewright's docs/Knowledge.md).

Other tools on the same CLI, all from Lorewright's plugins (`lorewright plugins` lists them):

- `handouts` / `handout <note>`: the handout notes, and one written out for the players with the GM's
  parts kept off.
- `export <json|foundry> --out <dir>`: notes for a game engine or Foundry VTT. Public by default,
  with the wiki's hiding rules.
- `sync`: one safe git round (pull behind a safety ref, commit only the files named, push), the same
  as the app's Sync. Lore changes still go in through `scripts/submit.py` (below).
- `check --profile`: how long each checker rule takes.

## The map

`maps/renascita.json` holds where every place is on the world map (`images/maps/renascita-map.jpg`):
a point for a settlement or landmark, a line for a river or range, an area for a region, continent or
feature. Coordinates are fractions of the image, x from the left and y from the top. Keys are note names.

- **Placing things:** in Lorewright, Map, then Edit map. Drag a place to move it; open a river, range or
  region to drag its corners (click the dot mid-side to add one, Delete removes one); a note not yet on
  the map gets "Place it as a point / line / area". Save writes `maps/renascita.json` and redraws the
  moved notes' maps. The older `maps/editor.html` still works (Chrome or Edge; "New place" puts a name
  on the map that has no note yet; run `python scripts/map_index.py` after adding notes).
- **Reading it:** `python scripts/map_sync.py` reports what's placed, which region each place sits in,
  which regions each river crosses, and where the map and the notes disagree. `--near "<note>"` lists
  the nearest places. `--render out.jpg` draws the map with every feature labelled: look at it before
  saying where anything is. `--write` fills an empty `province:` or `continent:` from the map.
- **In Obsidian:** `python scripts/map_sync.py --obsidian` rewrites `docs/World Map.md`, a Leaflet
  plugin map with a pin for every placed note.
- Where the map and a note disagree, ask Aaron. Never move a place on the map to match a guess.
- Every name `map_sync.py` reports as having no note yet needs a note: make it from the right template.

## Submitting: the pipeline

`python scripts/submit.py -m "<message>"` is how changes go in. It runs every step in
`scripts/steps/`, stage by stage (build, views, report, check, submit): it redraws the World Map and
the map at the top of each placed note, reports where the map and the notes disagree, runs the
checker, and commits. `--push` pushes too, `--no-commit` stops before committing, `--list` shows the
steps, and `--only`/`--skip` pick steps by name.

The map work is Lorewright's cook step: `15_cook.py` runs `lorewright build` (place maps, World Map,
map report) when it finds Lorewright's CLI (`$LOREWRIGHT`, PATH, or the Windows app's
`%LOCALAPPDATA%\Lorewright\current\lorewright-cli.exe`), and the Python map steps then skip. Without
Lorewright the Python steps run as before.

A step is one small file. To add a tool to the pipeline, copy `scripts/steps/_example.py` (it lists
what a step gets) and set its `STAGE` and `ORDER`. Set `ENABLED = False` to switch a step off.
Never edit the `%% map: start %%` blocks on notes or the images in `images/maps/places/`: the
place-maps step rewrites them from `maps/renascita.json`.

## The checker

```
python scripts/check_vault.py              # everything
python scripts/check_vault.py --summary    # counts only
python scripts/check_vault.py --only Geography/Pyrosia
```

On GitHub, `.github/workflows/vault-check.yml` runs `check_vault.py --github` on every push to
`master` and every pull request. Errors fail the check and are marked on the file; body links to
unwritten notes are only warnings. Keep the vault green before pushing.

It reports notes without components, unknown components, duplicate names, links to the wrong kind of
note, one-way connections and broken links. Most broken body links are lore that hasn't been written yet: those are
a to-do list, not errors to delete. Its rules are the tables at the top of the script: update them
when a template gains a linking field.
