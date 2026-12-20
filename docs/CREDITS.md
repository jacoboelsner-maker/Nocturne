# Credits and licences for third-party assets

Every asset here was free on Fab when added (2026-12-19) through Jacob's Fab account. CC BY items
must be credited in the released game's credits screen, so keep this list current. Check each
licence again before release (M8).

## In the parlor now

| Asset | Author | Licence | Used for | Link |
|---|---|---|---|---|
| Mid-Century Modern Armchair | Haytham918 | CC BY 4.0 | the two armchairs | https://www.fab.com/listings/692d9c83-27c6-4d20-8294-b871abe6d72c |
| Bovenkamp vintage chair 1950s | Ulucuvute | CC BY 4.0 | loungers (parlor corner, terrace) | https://www.fab.com/listings/2d83359d-6c7e-44b7-9e1b-7f2caa181a30 |
| Vintage Retro Sofa | Farkas Interactive | CC BY 4.0 | sofa (recoloured to ultramarine velvet) | https://www.fab.com/listings/7eba276b-4db7-4483-8b6b-7d67df87a966 |
| Modern Serving Cart | dimension Dazzle | CC BY 4.0 | drinks trolley (tinted walnut) | https://www.fab.com/listings/1c7db9f6-e7ff-4aff-b6d3-62155797a43c |
| Vintage desk lamp | dusan.lamos | CC BY 4.0 | writing desk lamp | https://www.fab.com/listings/382415ac-049e-463a-8ce6-1798d62b955c |
| Candlestick / Chandelier / Candle Holder | ArchViz69270 | CC BY 4.0 | candelabra on the radiogram | https://www.fab.com/listings/d619404f-c068-45bc-9550-91d894d588ed |
| Vintage Mid Century Wooden Radio | 4MWORKS | Fab Standard (free) | radio on the writing desk | https://www.fab.com/listings/65fb2a75-f2f6-4cff-b791-4d35c876a20b |
| Faceted Glass Decanter with Stopper | CG Art Studio | CC BY 4.0 | decanters on the trolley | https://www.fab.com/listings/0f6d287b-eb0a-4d32-9680-5b69c2ffa966 |
| Candle VFX | Vefects | Fab Standard (free) | candle flames | https://www.fab.com/listings/98e82577-7a94-4a30-b5b4-b5a2d6073061 |
| Procedural Sea Waves, Procedural Wind | Timofei Shukshin | Fab Standard (free) | terrace sound beds | https://www.fab.com/listings/2b11f781-970a-4c37-9ab2-90d16137555f |
| Free Shrubs Pack | Greenleaf Vision | Fab Standard (free) | lemon walk trees | https://www.fab.com/listings/7ca465ab-fb9c-4d6b-bddb-82c20f604657 |
| Mediterranean Vegetation: Plant Pack II | Project Nature | Fab Standard (free) | bushes in the terrace pots | https://www.fab.com/listings/757b4a6b-a933-4da4-b712-6870b72badd6 |
| Historic Mansion clock, Wooden Chair, Ceramic Flower Pot | Quixel Megascans | Fab Standard (free) | longcase clock, card chairs, terrace pots | fab.com |
| Megascans surfaces, Lemon, English Ivy | Quixel Megascans | Fab Standard (free) | walls, floors, stone, fruit, climber | fab.com |
| Inspection System Pro | Moonville | Fab Standard (free) | the examine view | fab.com |

## Installed, not placed yet

| Asset | Author | Licence | Note |
|---|---|---|---|
| Advanced Glass Material Pack | UB | Fab Standard (free) | for windows and the smoked mirror |
| Historic Mansion candelabra | Quixel Megascans | Fab Standard (free) | spare |
| Fancy Marble Coffee Table | DylanHayes | CC BY 4.0 | too ornate and heavy (104k triangles); likely unused |
| Potted Tree | DylanHayes | CC BY 4.0 | reads as bamboo, not citrus; likely unused |
| Megaplants Lavender | Quixel | Fab Standard (free) | unused |

Not installed: Mid Century Atomic Age 1960s Vintage Bookshelf (Skald) ships as a .rar the editor cannot unpack.
## Engine, software and services

Not assets, but the released game must name them too. "Ships" says whether it is inside the build today.

| Name | Owner | Licence | Used for | Ships | Notice |
|---|---|---|---|---|---|
| Unreal Engine 5.9 | Epic Games | Unreal Engine EULA | the engine | yes | Nocturne uses Unreal Engine. Unreal is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere. Unreal Engine, Copyright 1998-2026, Epic Games, Inc. All rights reserved. |
| MetaHuman | Epic Games | MetaHuman licence (Unreal Engine EULA) | Lucia, Nico and Enzo | not yet (M4) | Characters created with MetaHuman. |
| Python 3 | Python Software Foundation | PSF License | the conversation helper (`Helper/python`, decision D20) | yes | Python is copyright the Python Software Foundation. Its licence ships as Helper/licenses/Python-LICENSE.txt. |
| Anthropic Python SDK | Anthropic | Apache-2.0 | the Claude route of the player's own key (`Helper/site`) | yes | Copyright Anthropic, PBC. Apache License 2.0 (versions before 2.0 were MIT). Its licence files ship in Helper/licenses/anthropic. |
| Libraries the Anthropic SDK needs | their authors: annotated-types, anyio, docstring-parser, h11, httpcore2, httpx2, idna, jiter, opentelemetry-api, pydantic, pydantic_core, sniffio, truststore, typing-extensions, typing-inspection | MIT, BSD-3-Clause, Apache-2.0 or PSF-2.0 (each named in Helper/manifest.json) | loaded by the Anthropic SDK (`Helper/site`) | yes | Each library's own licence and notice files ship in Helper/licenses, one folder per library. The exact versions are listed in tools/release/helper_packages.json. |
