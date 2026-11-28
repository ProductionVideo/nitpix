"""Moving the selected objects in the Mapping Surfaces tab: the Position fields and what they and the view's
move arrows do (nitpix/ui/projedit.py ViewportTool draws and drags the arrows).

A placement is an offset along the world axes from where the object's file put it, in metres: zero is
"as imported", and only the object's translation changes (nitpix/stage.py). The fields show the
selection's offset; when the selected objects are offset differently an axis reads "mixed".

- Typing a value gives every selected object that same offset (equal offsets, not equal world positions:
  objects imported in different places stay in different places).
- Dragging a field sideways or a move arrow moves every selected object by the same amount, so their
  layout is kept; it is a preview until released, one Undo step after; Escape cancels.
- The field arrows (or the arrow keys) step every selected object by the same amount.
- Reset placement puts the selected objects back where their files placed them.

Every committed change is one PlaceEdit on the Mapping screen's undo stack, the same one the projector
uses, so Undo always takes back the most recent of either. Previews are never saved.
"""
from __future__ import annotations

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QUndoCommand, QValidator
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..stage import MAX_OFFSET, ZERO
from .projectors import NUMBER_HELP, _Spin, history_tips
from .review import btn
from .widgets import ElideLabel

AXES = "XYZ"
MIXED = "mixed"
WHERE = ("An offset, not a world position: how far the object is moved along the world axes (X right, Y up, Z towards "
         "the Front view) from where its model file placed it. 0 restores the original position. The model file is never "
         "changed. (A projector's Body and Target are world positions.)")
GUIDE = "Metres from imported placement; 0 restores the original position."
NONE = "Select objects in the list or the view to move them."


class PlaceEdit(QUndoCommand):
    """A placement change, as the offsets before and after for the objects it moved."""
    def __init__(self, apply, before: dict, after: dict, text: str):
        super().__init__(text)
        self.apply, self.before, self.after = apply, before, after

    def redo(self):
        self.apply(self.after)

    def undo(self):
        self.apply(self.before)


class _PosSpin(_Spin):
    """An offset field that can say "mixed": its steps are then moves by that much, not a value."""
    stepped = Signal(float)

    mixed = False                       # a class default: Qt asks for text while the box is being built

    def __init__(self):
        super().__init__(-MAX_OFFSET, MAX_OFFSET, 3, 0.01, " m")

    def set_mixed(self, on):
        self.mixed = on
        self.lineEdit().setText(self.textFromValue(self.value()))

    def textFromValue(self, v):
        return MIXED if self.mixed else super().textFromValue(v)

    def validate(self, text, pos):
        if self.mixed and text == MIXED:
            return QValidator.State.Acceptable, text, pos
        return super().validate(text, pos)

    def valueFromText(self, text):
        return self.value() if text == MIXED else super().valueFromText(text)

    def stepBy(self, steps):
        if self.mixed:
            self.stepped.emit(steps * self.singleStep())
        else:
            super().stepBy(steps)

    def stepEnabled(self):
        return self.StepEnabledFlag.StepUpEnabled | self.StepEnabledFlag.StepDownEnabled if self.mixed else super().stepEnabled()


class PlacementPanel(QWidget):
    """The Position section of the Surfaces inspector. It only reflects the state and asks."""
    typed = Signal(int, float)          # axis, the offset typed for every selected object
    stepped = Signal(int, float)        # axis, move every selected object by this much
    drag_started = Signal()
    dragged = Signal(int, float)        # axis, how far the drag has moved them (from where it started)
    drag_finished = Signal(bool)        # accepted (released) or cancelled
    reset_requested = Signal()
    undo_requested = Signal()
    redo_requested = Signal()
    done_editing = Signal()

    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 6, 0, 0)
        lay.setSpacing(6)
        top = QHBoxLayout()
        head = QLabel("POSITION OFFSET")
        head.setProperty("faint", True)
        head.setStyleSheet("font-weight: 600; letter-spacing: 1px;")
        head.setToolTip(WHERE)
        top.addWidget(head)
        self.scope = ElideLabel("")
        self.scope.setProperty("faint", True)
        top.addWidget(self.scope, 1)
        self.undo_btn = btn("Undo", "", self.undo_requested.emit, ghost=True)
        self.redo_btn = btn("Redo", "", self.redo_requested.emit, ghost=True)
        top.addWidget(self.undo_btn)
        top.addWidget(self.redo_btn)
        lay.addLayout(top)
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(4)
        self.spins = []
        for c, (axis, word) in enumerate(zip(AXES, ("right", "up", "to front"))):
            h = QLabel(f"{axis}  {word}")
            h.setProperty("faint", True)
            h.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(h, 0, c)
            s = _PosSpin()
            s.setToolTip(f"Offset along world {axis}, in metres from where the model file placed the object. Typing gives "
                         "every selected object this same offset; dragging or the arrows move them all by the same amount, "
                         f"so their layout is kept. {NUMBER_HELP}")
            s.setAccessibleName(f"Position offset {axis}")
            s.enable_dragging()
            s.drag_started.connect(lambda c=c: self._drag_start(c))
            s.dragged.connect(lambda v, c=c: self.dragged.emit(c, v - self._drag_from))
            s.drag_finished.connect(self.drag_finished.emit)
            s.valueChanged.connect(lambda v, c=c: self.typed.emit(c, v))
            s.stepped.connect(lambda d, c=c: self.stepped.emit(c, d))
            s.done.connect(self.done_editing.emit)
            grid.addWidget(s, 1, c)
            grid.setColumnStretch(c, 1)
            self.spins.append(s)
        lay.addLayout(grid)
        bottom = QHBoxLayout()
        self.note = QLabel(NONE)
        self.note.setProperty("faint", True)
        self.note.setWordWrap(True)
        self.note.setToolTip(WHERE)
        bottom.addWidget(self.note, 1)
        self.reset_btn = btn("Reset placement", "Offsets back to 0: the selected objects return to where their model files placed "
                             "them. One Undo step. (Reset view only moves the camera.)",
                             self.reset_requested.emit, ghost=True)
        bottom.addWidget(self.reset_btn)
        lay.addLayout(bottom)
        self._drag_from = 0.0
        self.show_history({})

    def _drag_start(self, c):
        self._drag_from = self.spins[c].value()
        self.drag_started.emit()

    def show_state(self, n: int, offsets: list, undo: dict | None = None):
        """`n` objects selected and their offsets. The editing controls need a selection; Undo and Redo
        follow the shared history only (`undo`: can_undo, can_redo, undo_text, redo_text)."""
        on = n > 0
        self.scope.setText("" if not on else ("moves this object" if n == 1 else f"moves {n} objects together"))
        self.note.setText(GUIDE if on else NONE)
        for c, s in enumerate(self.spins):
            vals = {round(d[c], 6) for d in offsets} or {0.0}
            mixed = len(vals) > 1
            s.blockSignals(True)
            s.set_mixed(False)
            s.setValue(0.0 if mixed else vals.pop())
            s.set_mixed(mixed)
            s.blockSignals(False)
            s.setEnabled(on)
        moved = any(d != ZERO for d in offsets)
        self.reset_btn.setEnabled(moved)
        if undo is not None:
            self.show_history(undo)

    def show_history(self, undo: dict):
        """Undo / Redo from the shared placement and projector history, whatever is selected."""
        tips = history_tips(undo)
        for b, ok, tip in ((self.undo_btn, undo.get("can_undo"), tips[0]), (self.redo_btn, undo.get("can_redo"), tips[1])):
            b.setEnabled(bool(ok))
            b.setToolTip(tip)


class Placer(QObject):
    """What a placement does to the stage, the view and the undo stack, for the Mapping screen. Also the
    view tool's placement delegate (origin, preview, commit, cancel) for the move arrows."""
    placed = Signal(list)               # keys whose shown placement changed (committed, previewed, undone)

    def __init__(self, screen):
        super().__init__(screen)
        self.s = screen
        self._base = None               # a gesture under way: {key: committed offset} of what it moves

    # ---- committed changes -------------------------------------------------------------
    def apply(self, offsets: dict):
        """Commit offsets (an edit, its undo or redo): stage, view, then save."""
        stage = self.s.stage
        keys = stage.place(offsets)
        if keys:
            self.s.view.update_placement(keys)
            self.placed.emit(keys)
            self.s.saver.changed()

    def edit(self, after: dict, text: str) -> bool:
        """One undoable change to these keys' offsets. False when nothing would change."""
        stage = self.s.stage
        after = {k: tuple(v) for k, v in after.items() if stage.imported(k) is not None}
        before = {k: stage.offsets.get(k, ZERO) for k in after}
        if all(before[k] == after[k] for k in after):
            return False
        self.s.editor.stack.push(PlaceEdit(self.apply, before, after, text))
        self.s.editor.changed.emit()             # the Undo buttons' text
        return True

    def keys(self) -> list:
        stage = self.s.stage
        return [k for k in self.s.selected_keys() if stage and stage.imported(k) is not None]

    def typed(self, axis, value):
        ks = self.keys()
        after = {}
        for k in ks:
            d = list(self.s.stage.offsets.get(k, ZERO))
            d[axis] = value
            after[k] = tuple(d)
        self.edit(after, f"Move {AXES[axis]}" if len(ks) == 1 else f"Move {len(ks)} objects {AXES[axis]}")

    def step(self, axis, delta):
        ks = self.keys()
        after = {}
        for k in ks:
            d = list(self.s.stage.offsets.get(k, ZERO))
            d[axis] = max(-MAX_OFFSET, min(MAX_OFFSET, d[axis] + delta))
            after[k] = tuple(d)
        self.edit(after, f"Move {AXES[axis]}")

    def reset(self):
        ks = self.keys()
        if self.edit({k: ZERO for k in ks}, "Reset placement"):
            self.s.status.emit(f"Back where the model file placed {'it' if len(ks) == 1 else f'them ({len(ks)} objects)'}.", False)

    # ---- gestures (number drags and the move arrows) ------------------------------------
    def begin(self):
        ks = self.keys()
        self._base = {k: self.s.stage.offsets.get(k, ZERO) for k in ks} if ks else None

    def preview(self, delta):
        """Show every object of the gesture moved by `delta` (x, y, z) from where it started; nothing is committed."""
        if self._base is None:
            self.begin()
            if self._base is None:
                return
        shown = {k: tuple(max(-MAX_OFFSET, min(MAX_OFFSET, d[i] + delta[i])) for i in range(3)) for k, d in self._base.items()}
        keys = self.s.stage.show_preview(shown)
        self.s.view.update_placement(keys)
        self.placed.emit(keys)

    def commit(self, axis: str = "") -> str:
        """The gesture's preview becomes one undoable edit. Returns what to say."""
        base, self._base = self._base, None
        if base is None:
            return ""
        after = {k: self.s.stage.preview.get(k, base[k]) for k in base}
        self.s.view.update_placement(self.s.stage.end_preview())
        if not self.edit(after, f"Move {axis.upper()}".strip() if len(base) == 1 else f"Move {len(base)} objects"):
            self.placed.emit(list(base))
            return ""
        return f"Moved {self.s._object_name(next(iter(base)))}" if len(base) == 1 else f"Moved {len(base)} objects together"

    def cancel(self):
        """Back to the committed placement; nothing changes."""
        self._base = None
        keys = self.s.stage.end_preview() if self.s.stage else []
        if keys:
            self.s.view.update_placement(keys)
            self.placed.emit(keys)

    def drag(self, axis, delta):
        d = [0.0, 0.0, 0.0]
        d[axis] = delta
        self.preview(tuple(d))

    def finish(self, accept):
        if accept:
            text = self.commit()
            if text:
                self.s.status.emit(text, False)
        else:
            self.cancel()

    def origin(self):
        """The middle of the selected objects where they are shown now (the move arrows' place), or None."""
        stage = self.s.stage
        if not stage:
            return None
        lo, hi = [float("inf")] * 3, [float("-inf")] * 3
        for k in (self._base or {k: None for k in self.keys()}):
            a, b = stage.box(k)
            if a is None:
                continue
            lo = [min(lo[i], a[i]) for i in range(3)]
            hi = [max(hi[i], b[i]) for i in range(3)]
        return None if lo[0] == float("inf") else tuple((lo[i] + hi[i]) / 2 for i in range(3))
