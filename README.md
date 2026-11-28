# nitpix

Delivery QC for video, audio, stills and image sequences, reviewed frame by frame on the source media, and a preview of that media on the stage it is made for. A desktop app for macOS (64-bit Windows and Linux are kept possible).

![Mapping, Surfaces tab: a generated stage with a curved LED wall and two side screens, all showing one clip through their own UVs](docs/images/surfaces.jpg)
*Mapping: the project's clip on an imported stage, each screen through its own UVs, while it plays.*

- **QC a delivery.** Scan files against a delivery spec (codec, raster, frame rate, colour tags, loudness, alpha and more) and detect black, freeze, flash, silence and clipping. Confirm or dismiss every finding on the exact frame, add notes and sign off.
- **Play the source itself.** Embedded libmpv plays ProRes, DNxHR, NotchLC, HAP and EXR/DPX sequences directly: no proxies, no transcode. Optionally hand an asset to IINA.
- **See it on the stage.** Import OBJ and FBX models, put the clip on their surfaces through their own UVs, and move objects into place.
- **Preview one projector.** Place and aim one virtual projector on screen; nearer surfaces block it. A geometric preview: no output to real projectors, no brightness or colour calibration.
- **Report.** Export CSV, JSON or PDF reports with every check, decision and note.

Source media and model files are only ever **read**. A project's work (results, decisions, notes, reports, the Mapping setup) is written inside its project folder; app preferences and the recent-projects list are kept per user, outside projects.

---

## Install (macOS)

Paste this into Terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/ProductionVideo/nitpix/main/install.sh | bash
```

It downloads the latest release, puts nitpix in Applications and opens it. Run the same line again to update; the in-app updater installs the same way. A copy installed like this is not marked as a browser download, so macOS usually opens it without the "unidentified developer" prompt, though that can vary with your macOS version and security settings.

Or download `nitpix-<version>.dmg` from the latest GitHub release and drag nitpix to Applications. nitpix is ad-hoc signed, not Developer ID signed or notarised, so macOS is likely to stop the first launch of a browser-downloaded copy: allow it in **System Settings ▸ Privacy & Security ▸ Open Anyway** (older macOS: right-click ▸ Open). Developer ID signing and notarisation are planned, not done yet.

Either way the app is self-contained (ffmpeg, ffprobe, libmpv and Qt are inside) and built for Apple Silicon.

## A closer look

![Review: a clip with measured problems and a detection awaiting a decision, its position marked on the timeline](docs/images/review.jpg)
*Review: measured results and automated detections, each confirmed or dismissed on the frame, with audio and luma lanes under the picture.*

![Mapping, Surfaces tab: one side screen selected, with move arrows in the view and its position offset in the inspector](docs/images/positioning.jpg)
*Moving a surface: drag the arrows or the X / Y / Z numbers. Offsets are in metres from where the model file put it; 0 is as imported.*

![Mapping, Projectors tab: one projector casting the clip onto the cyc, with the screens in front casting shadows](docs/images/projectors.jpg)
*One virtual projector: throw ratio, native raster and aim; surfaces in front of others cast shadows. A geometric preview on screen, not output to a real projector.*

The screenshots come from the packaged app, on a generated project (`tools/make_showcase.py`): generated geometry and media, nothing from a real show.

## Getting media in

Drop files or folders anywhere on the window, or on the nitpix icon in the Dock, and they scan straight away; with no project open, nitpix starts one named after what you dropped. Drops made during a scan queue and start when it finishes. A dropped `.nitpix` folder opens that project. **Add media** still offers the full dialog (re-check unchanged files, pick an image sequence by one frame).

Press **?** (or "? Shortcuts" in the sidebar) on any screen for the keys and power moves that apply there.

### Updates

nitpix checks GitHub for a newer release when it starts (at most once a day, quietly when offline) and offers to install it in place and relaunch (the packaged app) or download it; Help ▸ Check for Updates… and Settings ▸ Updates do the same on demand, and the automatic check can be switched off there. It only reads the public releases list, and nothing is installed until you choose Install.

## Running

```bash
uv sync                       # Python 3.14 + PySide6 + python-mpv + reportlab into .venv
brew install ffmpeg mpv       # ffmpeg/ffprobe for scanning, libmpv for playback
.venv/bin/nitpix              # or double-click "nitpix.command"; `python -m nitpix` also works
.venv/bin/nitpix --web        # the legacy browser UI
.venv/bin/nitpix --selfcheck  # what this installation found: ffmpeg, ffprobe, libmpv, and a decode test
```

### Packaged app (macOS)

```bash
tools/build_mac.sh            # -> dist/nitpix.app and dist/nitpix-<version>.dmg (drag-to-Applications installer)
```

The app carries PySide6, libmpv with its codecs, ffmpeg and ffprobe, so the installer has no dependencies to resolve. Running from source, the app checks for ffmpeg, ffprobe and libmpv at start-up and offers to install the missing ones with Homebrew (also under Settings ▸ Tools).

The bundle needs nothing installed on the target Mac. It is ad-hoc signed, which is enough to run on the machine that built it; on other machines macOS may stop its first launch until it is allowed in Privacy & Security (a Developer ID signature and notarisation would avoid that). `dist/nitpix.app/Contents/MacOS/nitpix --selfcheck` reports what the bundle contains. Library sources for the build can be overridden with `NITPIX_LIBMPV` and `NITPIX_FFMPEG_BIN`.

### Experimental builds

To try a development branch while still using the released app:

```bash
NITPIX_VARIANT=exp tools/build_mac.sh                 # -> dist-exp/nitpix-exp.app ("nitpix (experimental)")
NITPIX_VARIANT=exp NITPIX_DMG=1 tools/build_mac.sh    # ...and dist-exp/nitpix-exp-<version>-<commit>.dmg
NITPIX_VARIANT=exp NITPIX_DIST=~/nitpix-experimental/x tools/build_mac.sh   # somewhere else
NITPIX_VARIANT=exp .venv/bin/nitpix                   # the same, run from source
```

What an experimental build keeps separate:

- **Preferences:** window, rail and update choices.
- **Recent projects:** kept in `~/.nitpix-exp` instead of `~/.nitpix`.
- **Updates:** it never checks for or installs them; the release remains the one that updates.
- **File associations:** it never becomes the app that opens projects or media.
- **Build output:** it never writes to `dist/`.

`--selfcheck` reports which build an app is (`"build"`).

**It does not separate projects.** Opening a project in an experimental build edits that project's data (notes, review status, settings, scans), exactly as the release would. The same applies to the demo project in `~/nitpix Projects/demo`. Try experimental builds on a throwaway project, or a copy of one.

### Mapping

Mapping shows a project's media on an imported stage model while it plays, so you can check how content lands on screens. Open a project and choose **Mapping** in the sidebar, between Review and Specs. Number keys follow the sidebar: 1 Dashboard, 2 Media, 3 Review, 4 Mapping, 5 Specs, 6 Reports, 7 Settings.

To use it:

1. Choose the **Clip** at the top: any video, image sequence or still in the project. Every assigned object shows that one clip, on one shared clock.
2. **Add models…** reads one or more OBJ or FBX files into the stage. Several files form one stage: each keeps the position, orientation and scale it was exported with (nothing is centred or fitted per file), so separately exported screens and a venue model line up as they do in the show file. Files are read one at a time in a separate process, so the window and playback carry on. Each file appears as soon as it is read. Adding never changes what is already on the stage: its objects, assignments, the clip, the playback position and the camera stay. Only the first file into an empty stage frames the view.
   - **If a file cannot be used,** the others are still added. A note above the list, and the toast, name each file and the reason. A file that is already on the stage is not added again.
   - **Cancel** stops the file being read and any still waiting. Files already added stay.
   - **Replace stage…** swaps the whole stage for other files. The current stage stays until they have been read, then is replaced once with every file that could be used. If none could be used, or you cancel, the stage is unchanged.
   - **Remove** takes one file's objects (and their assignments) off the stage. Use the button under the list when the selection comes from one file, or right-click the file's row. The file on disk is never changed.
3. Find objects in the list, grouped by model file (two files with the same name show their folder too). Clicking a file's row selects its objects. **Filter objects** matches names and paths (Esc clears it), and **Select shown** selects everything the filter shows. ⌘/⇧-click selects several. Filtering never changes the selection or assignments; the panel says when part of the selection is hidden.
4. The panel below the list says what is selected, how much of it already shows the clip, and which clip **Apply clip to N selected** will use. **Clear clip** returns the selected objects to neutral (they stay on the stage), and **Apply to all N with UVs** assigns every object that can show media.
5. Pick which of the objects' own UV sets to use. For objects already showing the clip the change applies at once. If the chosen set runs outside the image, the panel says how much of the surface is, or would be, neutral; its tooltip has the exact ranges.
6. **Move objects into place** with **Position offset** under the list: X, Y and Z are metres along the world axes (X right, Y up, Z towards the Front view) from where the model file put the object, so 0 is as imported. Type a value, drag a number sideways (⇧ fine, ⌘ coarse), use its arrows, or drag the coloured arrows on the selection in the view: a drag is a preview until you let go, Esc cancels, and each change is one Undo step. With several objects selected they all move by the same amount, keeping their layout; an axis where their offsets differ reads *mixed*, and typing a value there gives them all that same offset (equal offsets, so objects imported in different places stay apart). Objects without UVs move too. **Reset placement** puts the selection back as imported. Only the position changes: the file's rotation, scale, UVs and the model file itself are untouched.
7. Use the usual transport keys (Space, ← →, ⇧← ⇧→, Home, End) and the timeline. Drag to orbit, right-drag or ⇧-drag to pan, scroll to zoom: the hint under the view goes once you have used it. **F** (Frame all) fits the whole stage in view; **Reset view** also returns to the front.

Rules and current limits:

- **Assignment is per object,** including all of its material slots. A stage exported as one object with screens as material slots must be split into objects before export.
- **Outside UV 0–1 is always neutral grey.** UVs are used as authored: they are never normalised, rescaled or wrapped. Only export noise within 0.0001 of the edge counts as on the image, which is under half a texel of the largest preview, so it never leaves a grey fringe. Objects without UVs stay grey and are never given generated coordinates.
- **Warnings are for assigned objects.** An assigned object is flagged with the share of its surface that shows neutral in the UV set it uses. Every object's exact UV ranges are in its tooltip, assigned or not. Many stage models have UVs made for a repeating material rather than for media: most of such a surface stays grey, and choosing another UV set (where the model has one) is the fix, not a setting here.
- **Faces seen from behind are dark grey** and never show media.
- **Preview resolution:** media over 3840 px on the long side is downscaled for this spatial preview; QC still plays it at full size.
- **Colours are display-referred:** the same picture as the QC player, but unlit and shown as an 8-bit preview. This is not an LED processor simulation.
- **One playback session at a time:** moving between QC and Mapping hands over the position, and only one of them plays.
- **Kept with the project:** see *Saved with the project* below.
- **Scenes containing lines or points** (splines, guides) are refused with an explanation. Export surfaces only.
- **Out of scope:** UV offset/scale, separate media per object, animation, lighting/PBR, calibration, and output.

#### Saved with the project

Mapping keeps its setup in the project, so closing and reopening (or copying the project folder to another Mac) brings it back.

- **Model files are copied into the project** as they are added, to `<project>.nitpix/models/<id>/`. The id comes from the file's contents, so two different `screen.obj` files never overwrite each other, and the same file added twice is stored once. OBJ material libraries (`mtllib`) in the model's own folder are copied beside it. A library that is missing, or outside that folder, is named in the import note. Textures are not copied: Mapping does not draw them. Your original files are only ever read. Where each one came from is recorded, but nothing needs it again.
- **The setup is saved** shortly after each change: the files on the stage, in order, with their ids; UV assignments and UV sets; object positions; the clip; the tab; the projector; and the camera. Object positions are kept by the file's id and the object's place in it (never by name or list row); a drag is saved only once you let go. A drag or a run of edits is one save. A last save happens when you close the project or quit. The top bar says **Saved in project**, **Saving…** or **Not saved**. When a save fails (a locked or read-only project, a full disk), the reason is shown with **Retry save**. Your setup stays as it is in the window, and the last saved one is untouched.
- **Reopening restores it.** The first time you open Mapping in a project, its kept model files are read again in the background, as when adding them, and the saved clip comes back too. Imports that fail or are cancelled never change what is saved. Nothing is saved while a restore is under way.
- **When a kept model is missing or has changed,** it is listed as *missing* with the reason, and its saved assignments and object positions are held back, not dropped. Right-click it to relink it to a file, try again, or take it off the stage. They come back only if the new file is the same model (same contents). Otherwise it is added without them, and the note says why.
- **Setups from 0.8.1 and earlier** open with every object as imported. A setup saved by this version can't be read by older ones, which set it aside rather than lose its object positions.
- **A saved setup that cannot be read** (from a newer nitpix, or damaged) is left as it is: Mapping starts empty and says so. Anything you then set up is saved beside it; the unreadable copy is set aside, not overwritten.
- **Removing a file** takes it off the stage and out of the saved setup. Its copy stays in `models/`, and the original is never touched. Unused copies are not cleaned up automatically.
- **Clips are not copied.** They stay where they are, as for QC, and a moved or missing clip is reported the usual way. A project folder copied to another Mac brings its models with it, not its media.

#### Projectors

The **Projectors** tab, beside **Surfaces**, previews one virtual projector. It casts the current clip onto every surface of the stage, whether or not it has UVs, and nearer surfaces block it. The tab you are on decides what the view shows: **Surfaces** shows the UV assignments, **Projectors** shows the projector's picture (never both; the label under the view says which). Switching tabs keeps the clip, frame, playback, camera, stage and UV assignments. The stage's object list stays above the inspector in both tabs.

Setting one up:

1. **Find the surface.** Select it in the list and use **Frame selected**, or the view buttons over the stage: **Front** (from +Z), **Side** (from +X) and **Top** (from above, upstage at the top) are true orthographic views, and **Persp** returns to the perspective orbit view. Orbiting from one returns to perspective; panning and zooming keep it.
2. **Place the projector.** **Add projector** puts one where the view's camera is, aimed where it looks (throw ratio 1.5 : 1, 1920 × 1080). Drag one of the coloured arrows on it to move it along X, Y or Z: the position shows while you drag, Esc or another button cancels, and releasing is one edit. Or type **Body** X Y Z (metres, Y up). Moving keeps its orientation (the target moves with it) unless **Keep aim when moving** is on. **Place at view** moves it to the view's camera, aimed where the view looks, and keeps its lens settings; **Match view** also sets the throw ratio so its image fills the view.
3. **Aim it.** **Pick target**, then move over the stage: a marker follows the nearest surface under the pointer, with its name, its distance from the projector and whether something nearer blocks the projector's line to it. Click to aim there (its position and roll stay); empty space changes nothing; a drag still orbits; Esc cancels.
4. **Size the image.** **Throw ratio** is distance ÷ image width: at 6 m, 1.5 : 1 gives a 4 m wide image, and a 1920 × 1080 **native raster** makes it 2.25 m high. The angle is shown, derived from it. The raster is the beam's shape and never follows the clip; **Content** says how the clip sits in it (**Fit** keeps its shape, and the bars beside or above it project nothing; **Stretch** fills the raster). The inspector shows the distance to the target, the image's size there and its size per pixel. Those are for a flat surface square to the beam at that distance; where the middle of the beam actually meets a surface is shown separately. **Roll** turns the image about the aim. **Grid** draws a framing grid over the projected clip (not saved).
5. **Inspect.** **Look through** shows the stage from the projector, with a banner; navigation is paused until you **Exit** (or Esc), and your view comes back exactly as it was. **Frustum** draws the beam's edges and image outline: an overlay that lights and blocks nothing, like the projector's body, target marker and arrows.
6. **Undo.** Every committed change (a number, a drag, an aim, add or remove) is one step: **Undo** / **Redo** in the inspector, or ⌘Z / ⇧⌘Z while no text field has the keys. Projector edits and object moves share one history, so Undo takes back the latest of either, in either tab. The history starts afresh with each project.

Numbers apply on Enter, on leaving the field (clicking the view counts) or on an arrow step, never under the scroll wheel. Enter or Escape hands the keys back to the view, so Space plays again; while you type in a number, Space and number keys stay in the field.

How the preview works and its limits:

- **Geometry only.** A pinhole projector: no lens shift, keystone, brightness, colour, focus, blending or calibration. The picture is the same display-referred preview as Surfaces, laid over the surface's grey by its alpha.
- **Orientation:** roll counts from a level reference: with roll 0 the image's top stays towards +Y, so the horizon stays level whatever the pan and tilt. Aimed exactly straight down, the top points to −Z (upstage), so a floor projection reads correctly from the audience; exactly straight up, to +Z. Near vertical (within 20°) the level reference turns quickly with the aim, so picking or typing a new target there sets the roll instead, keeping the image the way it was: a small aim change never flips it. Elsewhere aiming keeps the roll as it is. A target at the projector's position is refused with an explanation.
- **Single-sided:** a surface is lit only on its front (by its winding) when that side faces the projector, like the media in Surfaces. Every surface blocks light from either side. Surfaces behind the projector, outside its image, or nearer than 1/10,000 of its farthest reach are not lit.
- **Occlusion** comes from a visibility map 2048 pixels along the image's longer side (bounded by the graphics card's limit both ways) of the nearest surface along each projector ray; its size is in the image numbers' tooltip. It is rebuilt only when the stage, the pose, roll, throw ratio or raster change; moving the camera, changing the clip and playing reuse it. Shadow edges are one map pixel wide: about 2.6 mm at 10 m with a 30° wide image, and proportionally more at longer throws or wider angles. To avoid surfaces shadowing themselves, a surface counts as lit up to about 1.5 map pixels behind the nearest one (more at grazing angles). So an occluder closer to a surface than that, for example 1 cm in front of a wall 40 m away, may not shadow it.
- **Picking** asks the graphics card for the nearest surface along one ray, a few times a second at most and only while picking. "Blocked" means something is nearer the projector along the line to that one point, not that the whole image is clear or covered.
- **Setups saved by earlier test builds** open with the same picture: an angle becomes a throw ratio, an aspect a raster marked "inferred from an earlier preview", and a projector aimed within 0.5° of vertical gets the roll that matches its old orientation. The next save writes the new format, which an older nitpix sets aside rather than misreads.
- **One projector, one clip,** for now. No catalogue of real projectors, lens shift or presets, lumens or coverage: the 3840-pixel preview limit is the preview's, not a projector's.
- Large stages draw as slowly in this tab as in Surfaces.

What works and what does not, as tested (generated fixtures, plus a survey of 372 show-file OBJ/FBX models on one Mac in October 2026):

| | |
|---|---|
| **Works** | OBJ and FBX (binary, Blender and common DCC exports), metres or centimetres, Y or Z up; objects in a hierarchy, instances, duplicate names, mirrored objects; several UV sets per object. Stages up to a few thousand objects stay interactive (5,000 objects, 1M triangles: about 30 frames/s on an M2 Max) |
| **Works, with a note** | OBJ files that also contain lines or points (SketchUp edges, Blender loose edges): the lines are ignored and the import says how many. UVs outside 0–1: those parts are neutral grey, and assigned objects say how much |
| **Imports, but shows little or no media** | Objects without UVs (about one model in six in the survey); UVs made for a repeating material or world-scaled rather than laid out for the media (about one in eight was mostly outside the image). The model needs a UV set for the media |
| **Refused, with a reason** | FBX containing lines or points; files of lines or points only; damaged or empty files; FBX the importer cannot read (it names the FBX version) |
| **Slow** | Stages of tens of thousands of objects: each object is drawn separately, so 20,000 objects run at about 8 frames/s and a 135,000-object venue model at about 1 frame/s (it also needed 14 GB). Export the screens you need, or join meshes that share a surface |
| **Not supported** | Rotating or scaling objects in nitpix (moving them is supported; export rotation and scale where they belong); adding one file twice; assigning per material slot; UV offset, scale, repeat or fitting; more than one projector; lens shift, presets or projector data; other formats (glTF, USD, 3DS, Alembic) |

`tests/fixtures/scenes/` has small generated stages to try it with (`stage.fbx`, `stage_cm_zup.fbx`, `stage.obj`). They include three screens, a floor, a truss without UVs, instances, duplicate names, a mirrored panel and UVs that run past 0–1. `uvedge.fbx` has UVs at and past the image's edge, tiled UVs and an object with two different UV sets. `parts/` is one stage exported as separate files: a centre screen (OBJ), side screens placed by their FBX node transforms (one authored in centimetres, Z up), a venue, and two `screen.obj` files in different folders. Add them together to try a composed stage. `projector/` (from `tools/scenes/make_projector_fixtures.py`) has stages without any UVs for the projector: a wall with a nearer occluder, a square facing away, a plaque 5 cm proud of the wall, a surface behind the projector, and a curved surface.

### Renamed from LHS-QC Review

Projects are `.nitpix` folders now; older `.lhsqc` folders still open. The recent-projects list is carried over on first launch. Environment variables are `NITPIX_*` (were `LHSQC_*`). IINfo sidecars written by the old name are still recognised. The built-in spec ids (e.g. `lhs_hd_prores_25`) are unchanged so saved projects keep their spec. Delivery specs were called presets before 0.5.5; only the name changed.

The desktop app is `nitpix/ui/`: a PySide6 window whose review screen renders the source media on libmpv (`nitpix/ui/mpvwidget.py`). Frame maths are shared with the rest of the app: frame *n* starts at *n* / rate, exact seeks aim a quarter-frame early, positions are read back as round(time × rate). Verified frame-exact on bar-coded clips at 25, 23.976 and 29.97 from both the decoded frame and the pixels drawn. libmpv is found by `nitpix/libmpv.py` (set `NITPIX_LIBMPV` to a specific library); without it the review screen falls back to ffmpeg frame grabs.

The sidebar shows icons with labels and collapses to an icon strip (the chevron at its top; remembered between runs). Keyboard: Space and the arrow keys drive the player from anywhere on the review screen (a just-clicked button, the tabs, the metadata tree); only text fields keep them, and the go-to field hands them back while it is empty. Space on a finished clip plays it again from the start. Dragging on the timeline shows exact frames as fast as the decoder delivers them; while the picture is catching up with the pointer, the timecode is dimmed and already shows the frame you are going to (notes, bookmarks and in/out points use that frame). Dragging during playback keeps playing. New projects default to the built-in show-content spec: NotchLC 1080p25 in MOV, Rec.709 / gamma 2.4, alpha required (it exposes IMAG), stereo 48 kHz PCM, PNG stills with alpha at 1920×1080. ‹ Markers › (or [ and ]) jumps between findings and notes on the timeline. Start timecode is reported but only checked when a spec asks for it ("Timecode track: Required", or a specific start timecode). Profiles only apply to codecs that have them, so a ProRes 4444 profile in a spec does not fail NotchLC; NotchLC's colour tags are reported as information, since the decoder's RGB/sRGB tags are fixed defaults rather than metadata. Image sequences come in through Add media: choose the folder that holds the frames, or any one frame of it ("Choose image sequence…"); frames named `name.####.ext` become one asset. The window sizes itself to the screen and remembers its last position; long names and paths elide and the transport controls wrap, so the layout holds down to about 1040 × 640. Specs are edited natively (pickers for codecs, colour, rates and limits; typed values are matched through the vocabulary). Still to come: the Windows build.

## First run

1. **Install** with the command under *Install (macOS)*, or run from source (*Running*).
2. **IINA** (optional, for "Open in IINA"): <https://iina.io> or `brew install --cask iina`. Launch it once after installing.
3. **Load the demo.** On the start screen, click **Load demo delivery**. It generates about 400 MB of test media with planted faults (around 2 minutes) and scans it.

## How the app talks to IINA

**What IINA supports, and how each item is used:**

| Need | IINA support | How it's used |
|---|---|---|
| Open a file from another app | Yes: `iina-cli` in `IINA.app/Contents/MacOS` | Launched with the file, or an `mf://` list for sequences |
| Pass player options | Yes: any mpv option as `--mpv-<name>=<value>` | `start`, `keep-open`, `hr-seek`, `pause`, `mf-fps`, `input-ipc-server` |
| Control and read back position | Yes, via mpv's JSON IPC socket (`input-ipc-server`) | `time-pos`, `pause`, `duration`, `estimated-frame-number`, `seek … absolute+exact`, `frame-step`, `frame-back-step`, A-B loop, OSD text |
| Timecode | **No**: IINA has no source-timecode concept | The app computes all timecode from ffprobe metadata (NDF and DF) |
| `iina://` URL scheme | Restricted in IINA 1.4.3 and 1.4.4 (security fixes) | Not used |
| EXR/DPX sequence playback | Depends on IINA's bundled FFmpeg | Best effort. The built-in viewer is the fallback |

**Two connection modes** (Settings ▸ IINA):

- **Per session** (default). Each "Open in IINA" passes a fresh `--mpv-input-ipc-server=/tmp/nitpix-….sock`.
- **Fixed socket**. Use this if the app reports that IINA opened the file but no control socket appeared. In IINA ▸ Settings ▸ Advanced, enable advanced settings and add the mpv option `input-ipc-server` = `/tmp/iina-qc.sock`. Restart IINA, then pick *Fixed path* in this app. The app then loads files into IINA through the socket.

**Browser player.** Press <kbd>p</kbd> (or *Player* on the viewer) to play a video or image sequence in the app itself. Browsers can't decode ProRes (outside Safari), DNxHR, NotchLC, HAP or EXR/DPX, so the first time you do this ffmpeg makes an H.264 proxy in the project cache: about 5–6× realtime on Apple Silicon, so a 10-minute UHD file takes around 2 minutes. The proxy keeps the asset's exact frame rate with frame *n* at *n* / rate, and holds the previous frame over sequence gaps, so the playhead, timecode, stepping, notes and the in/out loop all line up with the source. It is a viewing copy: 1920 px wide at most, 4:2:0, no alpha, first audio track only. Judge colour and detail in the frame viewer, and measurements always come from the source.

**Built-in frame viewer.** This is always available. Every frame or timecode is rendered exactly by ffmpeg into the project cache. You can review, take notes and decide on findings without IINA. The viewer is also used on non-Mac machines.

## Which checks need external tools

| Check | Tool | Kind |
|---|---|---|
| Zero-byte, readability, container, codec/profile, resolution, fps/VFR, duration, PAR/DAR, rotation/orientation, field order, timecode, colour primaries/transfer/matrix/range, bit depth, chroma, alpha, audio codec/rate/channels/layout | `ffprobe` | measured |
| Full-decode integrity (decoder errors, truncation) | `ffmpeg` | measured |
| Integrated loudness, LRA, true peak (EBU R128 / BS.1770) | `ffmpeg ebur128` | measured |
| Sample peak, clipping, dead or dropped-out channels, on every audio stream | `ffmpeg astats` (0.5 s windows) | detected |
| Silence, including a track that is silent throughout | `ffmpeg silencedetect` | detected |
| Black, frozen picture | `ffmpeg blackdetect`, `freezedetect` | detected |
| Flash or stray frames | `ffmpeg signalstats` mean luma per frame | detected |
| Sequence grouping, gaps, duplicate numbers, padding | none (filename parsing) | measured |
| Per-frame header, truncation, dimensions (PNG, DPX, EXR, TIFF, JPEG) | none (built-in readers) | measured |
| Repeated (identical) sequence frames | none (sampled BLAKE2 hash) | detected |
| Delivery-spec comparison | none (rules engine + spec) | measured |

Every result is shown as one of three kinds:

- **Measured:** read from the file.
- **Detected:** a heuristic, shown with a confidence level and kept as "awaiting decision" until a reviewer marks it Pass, Issue, Warning or N/A.
- **Observed:** a reviewer's own note or bookmark.

Reports keep the three apart.

## Workflow

1. **Add media.** Use *Add media*, then *Choose folders…* (native macOS picker), *Browse here*, or paste paths.
   - Folders are scanned recursively.
   - Sequences are grouped by `name.####.ext`.
   - Re-scanning skips files that haven't changed.
2. **Watch the batch.** The progress bar shows the current files, ETA, and Pause / Resume / Cancel.
   - Pause freezes running ffmpeg processes.
   - Cancel kills them and returns their files to *pending*.
   - Re-scan later to pick up where you left off.
   - Markers made in IINA with the [IINfo](https://github.com/ProductionVideo/IINfo) plugin are added to each asset as notes (see below).
3. **Triage.** Use the Dashboard and the Media list's filters for result, type, format, resolution, fps, duration, review status and "has unconfirmed detections". Search `check:content.black` lists assets with that problem.
4. **Review an asset.** Press <kbd>e</kbd> to open it in IINA at the current frame. The playhead, timecode, in/out points (sent to IINA as an A-B loop), notes and bookmarks all stay tied to that asset.
5. **Decide.** Mark each finding Pass, Issue, Warning or N/A (<kbd>1</kbd>–<kbd>4</kbd>) and add notes. Then set the asset to Approved, Approved with notes, or Rejected.
6. **Report.** Under Reports, export PDF, CSV or JSON for all assets, the current filter, or the selection. Record a batch sign-off.

Press <kbd>?</kbd> in the app for all keyboard shortcuts.

### IINfo markers

[IINfo](https://github.com/ProductionVideo/IINfo) is an IINA plugin for marking QC issues while you watch (<kbd>⌥⇧M</kbd>). Each scan reads its markers for every video and audio file, from `<file>.iinfo.json` beside the media and from IINfo's own data folder, and adds new ones as notes credited to "IINfo". Markers saved for a different render of the file (a different size) are skipped. A marker you delete here is not imported again.

**Sync with IINfo** on an asset's Notes tab goes the other way. It writes `<file>.iinfo.json` beside the media, so IINfo shows your nitpix notes on its timeline in IINA. The file keeps every IINfo marker, including those in IINfo's data folder, which IINfo stops showing once a sidecar exists. Edits to imported notes are written back to the original marker. Nothing is written beside media until you press the button.

## Specs and settings

- **Spec fields** are pickers built from the values ffprobe reports, with an "+ other" box for anything not listed. Typed values are matched loosely ("ProRes 422 HQ", "Rec.709", "23.98", "48k", "PQ"), stored in canonical form, and flagged if not recognised. Invalid numbers, timecodes and regexes are rejected when you save.
- **Delivery specs** cover video, audio and image-sequence rules. Six are built in, including HD ProRes 25p EBU R128, UHD ProRes 4444 for LED or playback, Web H.264 at −14 LUFS, social vertical, and VFX EXR starting at frame 1001. Duplicate a built-in to customise it.
- **Switching specs** re-evaluates stored measurements instantly, with no re-decode.
- **Analysis thresholds** (black, freeze, flash, silence, clipping, dead channel, sequence outliers), a decode time limit and parallel workers are set per project.

## Project data

```
ClientX.nitpix/
  project.db   SQLite: assets, metadata, raw detections, findings, decisions, notes, presets, settings
  cache/       frame grabs, browser proxies, IINA launch log, sequence lists (safe to delete)
  exports/     CSV / JSON / PDF reports
```

Reopen a project from the start screen, by opening the `.nitpix` folder with nitpix, or from source with `.venv/bin/nitpix path/to/project.nitpix`.

## Known limitations

- **IINA was tested against IINA 1.5.0** (`tests/test_iina_live.py`), covering open-at-frame, exact seek, frame stepping and image sequences at 25, 23.976 and 29.97 fps. The bridge works around four IINA behaviours: iina-cli treats a redirected stdin as piped media (so the app passes `--no-stdin`); IINA unpauses about 0.4 s after a file loads; IINA percent-encodes `mf://` paths that contain spaces; and every iina-cli launch is a new IINA process, so the app reuses the open window. If that window has been closed but IINA left its player running (idle, with no window), the app quits that player and opens a new window. Older IINA versions have not been checked. *Fixed socket* mode and `Extra iina-cli arguments` remain as fallbacks.
- **Gaps in sequences played in IINA** are filled by holding the previous frame, so frame indices stay aligned with the app.
- **EXR in the frame viewer** gets a simple sRGB transfer. There is no OCIO or ACES view transform. HDR (PQ/HLG) frames are not tone-mapped.
- **NotchLC** is decoded by ffmpeg (and plays in IINA). Three things are specific to it:
  - **Colour.** ffmpeg tags NotchLC with an RGB matrix, but the decoded planes are YCbCr. Converted as BT.601 full range, frames match disguise's own NotchLC decoder to within one code value; BT.709 is off by up to 8. The frame viewer and browser proxies use BT.601. IINA (mpv) reads it as BT.709 and converts sRGB to display gamma, so use the frame viewer, not IINA, to judge NotchLC colour.
  - **Alpha.** The decoder always outputs an alpha plane, even for NotchLC RGB. The scan measures the plane over every frame, and reports "fully opaque" when it carries no transparency. This applies to any format with alpha.
  - **Timecode.** NotchLC exports usually have none; the timecode check warns and 00:00:00:00 is assumed.
- **Only the first video stream is analysed.** Every audio stream gets silence, clipping, drop-out and loudness checks, and findings name the stream (`Audio #2: …`) when there is more than one. The loudness and true-peak rules in a spec apply to the first audio stream; the others are reported, and true peak above 0 dBTP (or the spec's limit) is flagged on any stream. Multi-mono MXF tracks are not merged into one programme for loudness.
- **Black, freeze, flash, clipping and drop-out detection are heuristics.** Hard cuts can look like flashes. Static graphics look like freezes. Clipping is only claimed when a full-scale window is flat-topped (astats `Flat_factor` ≥ 1, i.e. runs of identical samples at the peak); a clean tone or a brick-wall limited master at −0.1 dBFS reads exactly 0 and is not flagged. Audio decoded from lossy sources often has short flat-topped runs that may be inaudible. That is why every detection needs a reviewer decision.
- **Sequences get no content analysis.** Checks are header, filename and sampled-hash based. Image sequences have no frame rate, so the playback fps comes from Settings.
- **Interlace detection** relies on the file's field-order flag. There is no `idet` analysis.
- **Drop-frame timecode** is supported for 29.97 and 59.94. 23.976 uses 24-frame counting, as is standard.
- **Format support** is whatever your FFmpeg build decodes. ProRes RAW, BRAW and R3D are not supported.
- **One reviewer per project at a time.** A project on a shared drive is fine, but not edited simultaneously.
- **The browser UI** (`nitpix --web`, served on `127.0.0.1` only) is the original interface and is no longer developed; the desktop app is the supported one. The browser player's proxies (see below) belong to it.

## Developing

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover tests   # full suite, about 5 min; needs ffmpeg
NITPIX_LIVE_PLAYER=1 .venv/bin/python -m unittest tests.test_scrub_live tests.test_mapping_live   # real libmpv in windows
NITPIX_LIVE_IINA=1 .venv/bin/python -m unittest tests.test_iina_live -v   # real IINA on a Mac (opens windows)
.venv/bin/python tools/make_demo.py /tmp/demo        # regenerate demo media
NITPIX_ALLOW_NON_MAC=1 .venv/bin/nitpix --web        # the IINA bridge on Linux with tools/dev/fake-iina-cli + mpv
```

Code map:

- `nitpix/discovery.py`: walking folders and grouping sequences
- `nitpix/probe.py`: ffprobe
- `nitpix/analysis.py`: ffmpeg detectors
- `nitpix/sequences.py`: per-frame checks
- `nitpix/checks.py`: rules, reasons, presets
- `nitpix/vocab.py`: preset vocabulary (options, aliases, matching, preset validation)
- `nitpix/scanner.py`: jobs, pause/resume
- `nitpix/iina.py`: IINA bridge (optional extra)
- `nitpix/libmpv.py`, `nitpix/playlist.py`: finding libmpv; playable targets (mf:// lists for sequences)
- `nitpix/service.py`: operations shared by the desktop app and the web server (lists, decisions, notes, dashboard, presets, sign-off)
- `nitpix/ui/`: desktop app (app, review, media, presets, timeline, mpvwidget, widgets, theme)
- `nitpix/iinfo.py`: IINfo marker import and sidecar export
- `nitpix/proxy.py`: browser playback proxies
- `nitpix/frames.py`: frame viewer
- `nitpix/reports.py`: reports
- `nitpix/server.py`: API
- `nitpix/web/`: UI

Tests:

- `tests/test_iina.py` drives the bridge against `tests/fakeiina.py`, a stand-in for iina-cli and IINA that speaks mpv IPC and reproduces the IINA behaviours listed under Known limitations. It runs on any OS.
- `tests/test_iina_live.py` runs the same checks against real IINA. Each clip encodes its frame number as bars, so every seek and step is verified from a screenshot.
- `tests/test_frames.py` checks that built-in viewer grabs are frame-exact, including deep into 23.976 clips.
- `tests/test_analysis.py` runs the real ffmpeg detectors on clips with defects at known times: black, freeze, a silent gap, multiple audio streams, and clipping (a clean −0.1 dBFS tone and a limited master must not be flagged; a clipped burst must be, on the right channel).
- `tests/test_proxy.py` builds proxies from clips whose frames encode their own number (ProRes 4444 with alpha at 29.97, a PNG sequence with a missing frame) and checks every proxy frame, plus the HTTP Range requests the player makes.
- `nitpix/demo.py`: the demo delivery generator (also `tools/make_demo.py`); `nitpix/selfcheck.py`: `--selfcheck`
- `build/nitpix.spec`, `tools/build_mac.sh`, `tools/make_icon.py`: packaging
- `tests/test_service.py` covers the shared service layer; `tests/test_ui.py` builds the desktop screens offscreen without libmpv and drives the review flow by keyboard (run with `.venv/bin/python`).
- `tests/test_iinfo.py` covers IINfo's file fingerprint (checked against IINfo's own JavaScript), frame mapping at NTSC rates, merge rules and round trips.
- `tests/test_vocab.py`, `test_checks.py`, `test_store.py`, `test_server.py` and `test_web.py` cover preset matching, rules, settings, the API (including a real scan end to end) and the UI/vocabulary contract.

Fonts are Inter (the desktop app), Inter Tight (PDF reports and the legacy web UI) and IBM Plex Mono, all under the SIL Open Font License; the licences are in `nitpix/web/fonts`.

## Release checks

Before a release, on the Mac that builds it. None of this touches your installed nitpix, its preferences or your projects.

1. Tests: the full suite and the live player tests (*Developing*). Test runs keep their preferences in temporary INI files and their recent list in a temporary folder.
2. Build somewhere new: `NITPIX_DIST=/tmp/rc tools/build_mac.sh`. The script verifies the variant with a clean-environment `--selfcheck` (decoder, scene importer). Then `codesign -v --deep /tmp/rc/nitpix.app` and `hdiutil verify /tmp/rc/nitpix-<version>.dmg`.
3. The packaged app, with throwaway preferences and state and a throwaway project holding two video clips:
   ```bash
   NITPIX_PREFS_DIR=/tmp/rc/prefs NITPIX_STATE_DIR=/tmp/rc/state \
   NITPIX_SCREENSHOT=/tmp/rc/shot.png NITPIX_SCREENSHOT_STAGE=tests/fixtures/scenes/stage.fbx \
   NITPIX_SCREENSHOT_SLOW=<a large OBJ> NITPIX_SCREENSHOT_BAD=<a damaged FBX> \
   NITPIX_SCREENSHOT_PARTS=tests/fixtures/scenes/parts \
   /tmp/rc/nitpix.app/Contents/MacOS/nitpix /tmp/rc/check.nitpix
   ```
   It walks Mapping (sidebar, Space on the clip selector, add / cancel / restart, damaged file added and as a replacement, filter and apply, clear, UV set, camera while playing, adding model files while playing and removing one, the Projectors tab while playing (add and set a projector, look through it, typing in a number, Space after Enter, back to Surfaces), scrub and step, clip change, QC and back, close and reopen the project, quit while playing) and prints PASS / FAIL per step, with player errors and event-loop stalls. Pass the project as the only argument: macOS opens command-line paths as documents.
4. By hand, on a real keyboard and mouse: Space with the clip list focused after choosing a clip; typing in a projector number then Enter, then Space; orbit, pan (right-drag and ⇧-drag) and pinch/scroll zoom on a trackpad; audio follows the screen you are on.
5. Publish (`gh release create vX.Y.Z dist/nitpix-X.Y.Z.dmg`), then check that the in-app update check offers it and that `install.sh` with `NITPIX_INSTALL_DIR=<scratch> NITPIX_NO_OPEN=1` installs it.

## Licence

nitpix is free software under the MIT licence (see `LICENSE`). It is built by people who QC media for a living and shaped by what breaks in real deliveries; issues with sample files and pull requests are welcome, see `CONTRIBUTING.md`.
