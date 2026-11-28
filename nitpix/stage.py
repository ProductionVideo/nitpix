"""One Mapping stage made of several imported model files (sources). Pure data, no Qt: the
Mapping screen adds and removes sources, nitpix/mapping.py assigns its objects and the view
draws it, through the same questions a single NormalizedScene answers (objects, object(key),
geometries, bounds).

- Every import is a Source with its own session id ("m1", "m2", ... never reused: a stage that
  replaces another continues its numbering, Stage(next_id=old.next_id)), so the same file name, path or object key in two sources cannot collide.
- Stage keys are "<source id>:<object key in its file>"; geometry ids are prefixed the same way.
  Neither display names nor list positions are identities.
- Objects keep their imported coordinates (metres, Y up, the file's own placement): nothing is
  centred, fitted, rescaled or packed per file, so separately exported screens line up as authored.
- Adding or removing a source composes only that source's objects; the geometry arrays are shared
  with the imported scene, never copied.

- Placement: an object can be moved along the world axes by an offset from where its file put it
  (metres; zero is "as imported"). Only the translation of its world matrix changes: rotation, scale,
  hierarchy, UVs and the shared geometry stay exactly as imported. `offsets` holds the committed
  offsets (what is saved); `preview` holds a drag's offsets, shown instead and never saved.

The ids and each source's recorded path and checksum are what the saved setup needs (nitpix/mapsave.py).
"""
from __future__ import annotations

import dataclasses
import os
from dataclasses import dataclass

from .scene import NormalizedScene, SceneObject

ZERO = (0.0, 0.0, 0.0)
MAX_OFFSET = 10000.0                  # metres either way, as the projector's position

SEP = ":"


def stage_key(sid: str, key: str) -> str:
    return f"{sid}{SEP}{key}"


def split_key(key: str) -> tuple[str, str]:
    """(source id, object key in its file). Source ids never contain SEP; object keys may."""
    sid, _, rest = key.partition(SEP)
    return sid, rest


@dataclass(frozen=True)
class Source:
    id: str                       # "m1": this import, in this stage
    scene: NormalizedScene
    objects: tuple                # the scene's objects with stage keys and geometry ids

    @property
    def path(self) -> str:
        return self.scene.source["path"]

    @property
    def origin(self) -> str:
        """Where the file came from (for showing and telling files apart); `path` is what was read,
        which for a model kept in the project is its copy there."""
        return self.scene.source.get("origin") or self.path

    @property
    def name(self) -> str:
        return os.path.basename(self.origin)


class Stage:
    def __init__(self, next_id: int = 1):
        self.sources: list[Source] = []
        self.objects: tuple = ()
        self.geometries: dict = {}
        self._by_key: dict = {}
        self._imported: dict = {}         # stage key -> the object as imported (its file's own placement)
        self._index: dict = {}            # stage key -> position in `objects`
        self.offsets: dict = {}           # stage key -> (dx, dy, dz): committed placements (non-zero only)
        self.preview: dict = {}           # stage key -> (dx, dy, dz): a drag under way, shown, never saved
        self._boxes: dict = {}            # stage key -> imported world-space box, made when first needed
        self._bounds = None               # with placements: cached, cleared when one changes
        self.next_id = next_id

    def __bool__(self):
        return bool(self.sources)

    # ---- questions (as NormalizedScene) -------------------------------------------------
    def object(self, key: str) -> SceneObject | None:
        return self._by_key.get(key)

    @property
    def bounds(self) -> tuple:
        """Around every object of every source, where it is now (placements included)."""
        if not self.sources:
            return ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
        if self._bounds is None:
            moved = {split_key(k)[0] for k in (*self.offsets, *self.preview)}
            bs = []
            for s in self.sources:
                if s.id not in moved:
                    bs.append(s.scene.bounds)             # as imported: the file's own box
                    continue
                for o in s.objects:
                    lo, hi = self.box(o.key)
                    if lo is not None:
                        bs.append((lo, hi))
            bs = bs or [((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))]
            self._bounds = (tuple(min(b[0][a] for b in bs) for a in range(3)), tuple(max(b[1][a] for b in bs) for a in range(3)))
        return self._bounds

    # ---- placement ----------------------------------------------------------------------
    def imported(self, key: str) -> SceneObject | None:
        """The object as its file placed it."""
        return self._imported.get(key)

    def offset(self, key: str) -> tuple:
        """Where it is shown, from where it was imported: a drag's preview, else the committed offset."""
        return self.preview.get(key) or self.offsets.get(key) or ZERO

    def box(self, key: str) -> tuple:
        """(min xyz, max xyz) of an object where it is now, or (None, None) without geometry."""
        b = self._boxes.get(key)
        if b is None:
            o = self._imported.get(key)
            b = _box(o, self.geometries) if o is not None else (None, None)
            self._boxes[key] = b
        if b[0] is None:
            return b
        d = self.offset(key)
        return tuple(b[0][a] + d[a] for a in range(3)), tuple(b[1][a] + d[a] for a in range(3))

    def place(self, offsets: dict) -> list:
        """Commit offsets {key: (dx, dy, dz)} (zero: back as imported). Keys not on the stage are ignored.
        Returns the keys whose placement changed."""
        changed = []
        for k, d in offsets.items():
            if k not in self._imported:
                continue
            d = check_offset(d)
            if d == ZERO:
                if self.offsets.pop(k, None) is not None:
                    changed.append(k)
            elif self.offsets.get(k) != d:
                self.offsets[k] = d
                changed.append(k)
        dropped = [k for k in self.preview if k in offsets]       # a preview the commit replaces: shown again too
        self.preview = {k: v for k, v in self.preview.items() if k not in offsets}
        return self._moved(sorted(set(changed) | set(dropped)))

    def show_preview(self, offsets: dict) -> list:
        """Show these offsets instead of the committed ones until end_preview(); nothing is committed."""
        keys = set(self.preview) | set(offsets)
        self.preview = {k: check_offset(d) for k, d in offsets.items() if k in self._imported}
        return self._moved(sorted(keys))

    def end_preview(self) -> list:
        keys = list(self.preview)
        self.preview = {}
        return self._moved(keys)

    def _moved(self, keys) -> list:
        """The objects at these keys again, from their imported selves and offsets: only the world
        matrix's translation changes; everything else, the geometry included, is the same object's."""
        keys = [k for k in keys if k in self._imported]
        if keys:
            objs = list(self.objects)
            for k in keys:
                o = _translated(self._imported[k], self.offset(k))
                objs[self._index[k]] = o
                self._by_key[k] = o
            self.objects = tuple(objs)
            self._bounds = None
        return keys

    @property
    def warnings(self) -> tuple:
        return tuple(f"{self.label(s)}: {w}" for s in self.sources for w in s.scene.warnings)

    def source(self, sid: str) -> Source | None:
        return next((s for s in self.sources if s.id == sid), None)

    def source_of(self, key: str) -> Source | None:
        return self.source(split_key(key)[0])

    def has_path(self, path: str) -> Source | None:
        """The source already read from this file (the same file by any spelling of its path)."""
        real = os.path.realpath(path)
        return next((s for s in self.sources if os.path.realpath(s.origin) == real), None)

    def label(self, src: Source) -> str:
        """The file name, with as many parent folders as it takes to tell apart sources with the
        same name: "centre.obj", or "venue A/screen.obj" and "venue B/screen.obj"."""
        parts = _parts(src.origin)
        others = [_parts(s.origin) for s in self.sources if s is not src]
        n = 1
        while n < len(parts) and any(o[-n:] == parts[-n:] for o in others):
            n += 1
        return "/".join(parts[-n:])

    # ---- changes ------------------------------------------------------------------------
    def add(self, scene: NormalizedScene, sid: str | None = None) -> Source:
        """A new source; `sid` restores a saved one (later new ids continue after it)."""
        if sid is None:
            sid = f"m{self.next_id}"
            self.next_id += 1
        else:
            if self.source(sid) is not None:
                raise ValueError(f"source {sid} is already on the stage")
            if sid[1:].isdigit():
                self.next_id = max(self.next_id, int(sid[1:]) + 1)
        objs = tuple(dataclasses.replace(o, key=stage_key(sid, o.key), geometries=tuple(stage_key(sid, g) for g in o.geometries))
                     for o in scene.objects)
        src = Source(sid, scene, objs)
        self.sources.append(src)
        self._index.update((o.key, len(self.objects) + i) for i, o in enumerate(objs))
        self._imported.update((o.key, o) for o in objs)
        self.objects = self.objects + objs
        self._bounds = None
        self.geometries.update((stage_key(sid, gid), g) for gid, g in scene.geometries.items())
        self._by_key.update((o.key, o) for o in objs)
        return src

    def remove(self, sid: str) -> Source | None:
        """Take a source and its objects off the stage. The file itself is never touched."""
        src = self.source(sid)
        if src is None:
            return None
        self.sources.remove(src)
        prefix = sid + SEP
        self.objects = tuple(o for o in self.objects if not o.key.startswith(prefix))
        for gid in src.scene.geometries:
            self.geometries.pop(stage_key(sid, gid), None)
        for o in src.objects:
            self._by_key.pop(o.key, None)
            self._imported.pop(o.key, None)
            self._boxes.pop(o.key, None)
            self.offsets.pop(o.key, None)
            self.preview.pop(o.key, None)
        self._index = {o.key: i for i, o in enumerate(self.objects)}
        self._bounds = None
        return src


def _parts(path: str) -> list[str]:
    return [p for p in os.path.normpath(path).split(os.sep) if p]


def check_offset(d) -> tuple:
    """Three finite numbers within MAX_OFFSET metres, as floats; ValueError otherwise."""
    d = tuple(float(c) for c in d)
    if len(d) != 3 or not all(c == c and abs(c) <= MAX_OFFSET for c in d):
        raise ValueError(f"a placement is three numbers within {MAX_OFFSET:g} m")
    return tuple(0.0 if c == 0 else c for c in d)           # no -0.0


def _translated(o: SceneObject, d: tuple) -> SceneObject:
    if d == ZERO:
        return o
    w = list(o.world)
    w[12], w[13], w[14] = w[12] + d[0], w[13] + d[1], w[14] + d[2]   # column-major: the translation column
    return dataclasses.replace(o, world=tuple(w))


def _box(o: SceneObject, geometries: dict) -> tuple:
    """An imported object's world-space box: its geometry's corners through its world matrix."""
    from .scene import _bounds
    lo, hi = _bounds([o], geometries)
    return (None, None) if lo == hi == (0.0, 0.0, 0.0) and not any(geometries[g].positions for g in o.geometries) else (lo, hi)
