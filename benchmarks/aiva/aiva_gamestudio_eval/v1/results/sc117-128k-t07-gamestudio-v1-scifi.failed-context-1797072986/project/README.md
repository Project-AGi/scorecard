# EMBERLINE: Kiln Nine

An original industrial sci-fi JRPG vertical slice for Unity, built entirely from
primitives, procedural materials and synthesised audio. No downloaded assets, no
Asset Store packages, no external fonts, meshes, textures or sounds.

## Story
The Veska Combine owns the district of Cinder Row: a neon-lit industrial street,
the Kiln Nine reactor, and the flooded slums called the Sump. Salvage crews keep
vanishing near the reactor. Find SELA VURN, restart the coolant pumps, and put the
MARROW-DRIVE KILN WARDEN back down. Destroying the WARDEN completes the contract
and triggers the win screen.

## Party
- ROOK SALVAINE - hazard-orange breaker in a stack rig with a huge pile driver. Tank and heavy damage.
- NIM ASHVARE - fluxwright in a teal halo coat with a levitating coil staff. Magic and support.
- BEX KARRO - sump runner in magenta with an oversized cleaver and grapple. Fast strikes and buffs.

## Controls
| Key | Action |
|---|---|
| W A S D or arrows | Move (camera relative) |
| Left Shift | Sprint |
| E, Enter, Space | Interact with NPC, shop, rest pod, pumps, pickups; advance dialogue |
| M | Party status, gear, cores, inventory menu |
| Tab | Cycle party leader |
| Escape | Pause menu, close panel, save and load |
| 1-5 | Battle command selection and party targeting |
| Arrow keys in battle | Scroll command and target lists |
| Mouse | Menu buttons, battle commands and targets |

## How to build
1. Open the project in Unity 6000.0.65f1.
2. Run the menu item Assets > Build Emberline Scene, or call
   Emberline.EditorTools.SceneBuilder.Build() from code. It constructs the whole
   world procedurally from cubes, cylinders, spheres and planes: Cinder Row with the
   OKONJO EXCHANGE item shop and the EMBERLINE rest pod, the Kiln Nine reactor with
   stacks, gantry and pipework, the Sump shanties and coolant pumps, the battle
   arena, lighting, fog, steam, pickups, NPCs and the Game singleton.
3. Press Play.

Command line:
Unity -batchmode -projectPath . -executeMethod Emberline.EditorTools.SceneBuilder.Build

## Systems
- Free-roam exploration with a follow camera in the Sump and reactor approach, and a
  composed district camera over Cinder Row. Movement reads clearly via rim light,
  shadow and collision blocks.
- ATB gauges with a visible turn order. Commands: ATTACK, FLUX, ITEM, DEFEND, FLEE.
- Enemy AI with distinct behaviour per type: Sump Crawler self-repairs, Slag Hound
  double-rushes the lowest-HP hero, Combine Enforcer casts flux bolts and mends
  allies, and the Marrow-Drive Kiln Warden boss alternates party-wide scalding
  blasts, ally repair and heavy single hits.
- Damage numbers in the combat log, screen shake, hit flashes and synthesised impact audio.
- Victory grants XP and credits with level-ups and stat gains; defeat revives the
  party at the rest pod with a credit loss.
- Fluxcores: socketable orbs with three sockets per member. Socketing or pulling a
  core changes which abilities that member can use in battle.
- Item shop with buy and sell wired into the shared inventory; world pickups.
- Rest pod: pay credits for a full party heal plus a save slate. Save and load
  persist party levels, XP, HP and MP, gear, cores, inventory, credits, quest stage
  and exact position. SaveData.RoundTrip(slot) verifies a full write and read cycle.
- Quest chain: accept from FOREMAN KAIN, restart both Sump coolant pumps, return to
  SELA VURN, destroy the WARDEN, then report for the win screen.
- Framed UI throughout: dialogue boxes with speaker names, framed menus, framed
  battle command windows, HUD party bars and an objective line.

## Original asset pipeline
All visuals are primitive geometry plus procedurally generated textures and materials
(Emberline.ProcTex). All audio is synthesised at runtime (Emberline.ProcAudio):
ambient drone bed, UI blips, confirm and back stings, impact hits and victory or
defeat stings. Nothing is imported from outside the project.
