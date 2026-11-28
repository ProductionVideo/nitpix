"""Moving imported objects in the Mapping Surfaces tab (nitpix/stage.py placement, nitpix/ui/placement.py):
offsets from the imported placement along the world axes, previewed while dragging, one Undo per change,
saved with the Mapping setup."""
import os as _os, tempfile as _tempfile; _os.environ.setdefault("NITPIX_STATE_DIR", _tempfile.mkdtemp(prefix="nitpix state "))  # keep the real recent list untouched
import copy
import math
import os
import unittest
from unittest import mock

from tests import test_mapsetup as _setups                # its helpers, not its tests (a TestCase imported by name runs here)
from tests.test_mapsetup import FIX, HAS, pump

if HAS:
    from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
    from PySide6.QtGui import QKeyEvent, QMouseEvent
    from PySide6.QtTest import QTest
    from nitpix import mapsave
    from nitpix.scene import load_scene
    from nitpix.stage import MAX_OFFSET, ZERO, Stage, check_offset


def rot_scale(w):
    return tuple(w[:12])                       # the columns that are not the translation


@unittest.skipUnless(HAS, "needs PySide6 and assimp-py")
class Offsets(unittest.TestCase):
    def setUp(self):
        self.st = Stage()
        self.src = self.st.add(load_scene(os.path.join(FIX, "stage.fbx")))
        self.key = {o.display: o.key for o in self.src.objects}

    def test_only_the_translation_moves_and_geometry_is_shared(self):
        st, k = self.st, self.key["Panel 1"] if "Panel 1" in self.key else self.key["Panel_1"]
        other = next(o.key for o in self.src.objects if o.key != k and o.geometries and
                     st.geometries[o.geometries[0]] is st.geometries[st.object(k).geometries[0]])
        before, other_before = st.object(k), st.object(other)
        st.place({k: (1.5, -2.0, 0.25)})
        moved = st.object(k)
        self.assertEqual(rot_scale(moved.world), rot_scale(before.world))          # the file's rotation and scale
        self.assertEqual([round(moved.world[12 + i] - before.world[12 + i], 9) for i in range(3)], [1.5, -2.0, 0.25])
        self.assertEqual((moved.geometries, moved.fingerprint, moved.uv_sets), (before.geometries, before.fingerprint, before.uv_sets))
        self.assertIs(st.geometries[moved.geometries[0]], st.geometries[other_before.geometries[0]])   # one mesh, not a copy
        self.assertIs(st.object(other), other_before)                               # the instance sharing it stays put
        self.assertIs(st.imported(k), before)
        st.place({k: ZERO})
        self.assertEqual(st.object(k).world, before.world)
        self.assertEqual(st.offsets, {})

    def test_preview_is_shown_never_committed(self):
        st, k = self.st, self.key["Badge"]
        w0 = st.object(k).world
        st.show_preview({k: (0, 3, 0)})
        self.assertEqual((st.offsets, st.offset(k)), ({}, (0.0, 3.0, 0.0)))
        self.assertGreaterEqual(st.bounds[1][1], 3.0)
        st.end_preview()
        self.assertEqual(st.object(k).world, w0)
        st.place({k: (0, 1, 0)})
        st.show_preview({k: (0, 9, 0)})
        st.place({k: (0, 1, 0)})                                                    # committing again ends the preview
        self.assertEqual((st.offset(k), st.preview), ((0.0, 1.0, 0.0), {}))

    def test_bounds_follow_and_removal_forgets(self):
        st, k = self.st, self.key["Badge"]
        b0 = st.bounds
        st.place({k: (0, 100, 0)})
        self.assertAlmostEqual(st.bounds[1][1], b0[1][1] + 100 - (b0[1][1] - st.box(k)[1][1] + 100 - 100), delta=100)
        self.assertGreater(st.bounds[1][1], 99)
        st.place({k: ZERO})
        self.assertEqual(st.bounds, b0)
        st.place({k: (1, 0, 0)})
        st.remove(self.src.id)
        self.assertEqual((st.offsets, st.preview), ({}, {}))

    def test_bad_offsets_are_refused(self):
        for bad in ((math.nan, 0, 0), (0, MAX_OFFSET * 2, 0), (1, 2)):
            with self.assertRaises(ValueError):
                check_offset(bad)
        self.assertEqual(self.st.place({"m9:Nowhere": (1, 0, 0)}), [])            # not on the stage: ignored


@unittest.skipUnless(HAS, "needs PySide6 and assimp-py")
class Format(unittest.TestCase):
    def doc(self, **more):
        d = {"version": mapsave.VERSION, "resources": {"r1": {"path": "models/a/x.obj", "name": "x.obj", "sha256": "0" * 64, "size": 1}},
             "sources": [{"id": "m1", "resource": "r1"}], "next_id": 2, "assignments": {}, "clip": None, "tab": "surfaces",
             "camera": None, "projectors": []}
        d.update(more)
        return d

    def test_saved_placements_and_older_setups(self):
        got = mapsave.validate(self.doc(placements={"m1:Screen": [0.5, 0, -1], "m1:Floor": [0, 0, 0]}))
        self.assertEqual(got["placements"], {"m1:Screen": [0.5, 0.0, -1.0]})          # zero: as imported, not stored
        old = self.doc(version=3)
        self.assertEqual(mapsave.validate(old)["placements"], {})                    # before placements: as imported
        for bad in ({"m7:Screen": [1, 0, 0]}, {"m1:Screen": [1, 0]}, {"m1:Screen": [1e9, 0, 0]}, {"m1:Screen": ["1", 0, 0]}):
            with self.assertRaises(mapsave.SetupError):
                mapsave.validate(self.doc(placements=bad))


@unittest.skipUnless(HAS, "needs PySide6 and assimp-py")
class Screen(unittest.TestCase):
    """A project, a Mapping screen and the stage.fbx fixture (test_mapsetup's helpers, not its tests)."""
    _R = _setups.Retained
    setUpClass = classmethod(_R.setUpClass.__func__)
    setUp, tearDown, P, open, wait, close, saved = _R.setUp, _R.tearDown, _R.P, _R.open, _R.wait, _R.close, _R.saved

    def staged(self, folder="p.nitpix"):
        ms, session = self.open(os.path.join(self.tmp, folder))
        ms.add_models([self.P("stage.fbx")])
        self.wait(ms)
        self.keys = {o.display: o.key for o in ms.stage.objects}
        return ms, session

    def drag(self, spin, dx, mods=None):
        line = spin.lineEdit()
        c = line.rect().center()
        QTest.mousePress(line, Qt.MouseButton.LeftButton, pos=c)
        p = c + QPoint(dx, 0)
        self.app.sendEvent(line, QMouseEvent(QEvent.Type.MouseMove, QPointF(p), QPointF(line.mapToGlobal(p)), Qt.MouseButton.NoButton,
                                             Qt.MouseButton.LeftButton, mods or Qt.KeyboardModifier.NoModifier))
        return line, c

    def test_number_drag_previews_one_undo_escape_cancels_reset(self):
        ms, session = self.staged()
        k = self.keys["Centre"]
        ms.select([k])
        pp = ms.place_panel
        self.assertTrue(all(s.isEnabled() for s in pp.spins))
        self.assertEqual(pp.scope.text(), "moves this object")
        clip_loads = []
        ms.view.load = lambda *a: clip_loads.append(a)                             # geometry moves never reload the clip
        index = ms.editor.stack.index()
        line, c = self.drag(pp.spins[0], 30)
        self.assertEqual(ms.stage.offset(k)[0], 0.03)                              # 30 px at 0.001 m: shown...
        self.assertEqual(ms.stage.offsets, {})                                     # ...not committed
        ms.saver.changed()
        ms.flush()
        self.assertEqual(self.saved(session).get("placements"), {})                # a preview is never saved
        QTest.mouseRelease(line, Qt.MouseButton.LeftButton, pos=c)
        self.assertEqual((ms.editor.stack.index(), ms.stage.offsets), (index + 1, {k: (0.03, 0.0, 0.0)}))
        ms.flush()
        self.assertEqual(self.saved(session)["placements"], {k: [0.03, 0.0, 0.0]})
        line, c = self.drag(pp.spins[1], 50, Qt.KeyboardModifier.ShiftModifier)    # fine: a tenth as far
        self.assertAlmostEqual(ms.stage.offset(k)[1], 0.005)
        QTest.keyClick(pp.spins[1], Qt.Key.Key_Escape)                             # where a keyboard's Escape goes
        QTest.mouseRelease(line, Qt.MouseButton.LeftButton, pos=c)
        self.assertEqual((ms.stage.offsets, ms.stage.preview, ms.editor.stack.index()), ({k: (0.03, 0.0, 0.0)}, {}, index + 1))
        self.assertAlmostEqual(pp.spins[1].value(), 0.0)
        pp.spins[2].setValue(-1.25)                                                # typed
        self.assertEqual(ms.stage.offsets[k], (0.03, 0.0, -1.25))
        ms.place_panel.reset_btn.click()
        self.assertEqual(ms.stage.offsets, {})
        self.assertEqual(ms.stage.object(k).world, ms.stage.imported(k).world)
        ms.undo()
        self.assertEqual(ms.stage.offsets[k], (0.03, 0.0, -1.25))
        self.assertEqual(clip_loads, [])

    def test_several_objects_move_together_mixed_and_typed(self):
        ms, _session = self.staged()
        left, right, truss = self.keys["Left"], self.keys["Right"], self.keys["Truss"]    # Truss has no UVs: it moves too
        ms.select([left])
        ms.place_panel.spins[0].setValue(1.0)
        ms.select([left, right, truss])
        pp = ms.place_panel
        self.assertEqual(pp.scope.text(), "moves 3 objects together")
        self.assertEqual((pp.spins[0].text(), pp.spins[1].text()), ("mixed", "0.000 m"))
        pp.spins[0].stepBy(10)                                                     # mixed: a move by 0.1 m for all
        self.assertEqual([ms.stage.offset(k)[0] for k in (left, right, truss)], [1.1, 0.1, 0.1])
        ms.placer.preview((0.0, 0.5, 0.0))                                         # a move arrow dragged up
        ms.placer.commit("y")
        self.assertEqual([ms.stage.offset(k)[1] for k in (left, right, truss)], [0.5, 0.5, 0.5])
        self.assertEqual(pp.spins[1].value(), 0.5)
        pp.spins[0].lineEdit().setText("2")                                        # typed on a mixed axis: the same offset for each
        pp.spins[0].interpretText()
        self.assertEqual({ms.stage.offset(k)[0] for k in (left, right, truss)}, {2.0})
        self.assertFalse(pp.spins[0].mixed)
        ms.undo()
        ms.undo()
        self.assertEqual([ms.stage.offset(k) for k in (left, right, truss)], [(1.1, 0.0, 0.0), (0.1, 0.0, 0.0), (0.1, 0.0, 0.0)])

    def test_move_arrows_drag_the_selection_and_escape_cancels(self):
        ms, _session = self.staged()
        k = self.keys["Badge"]
        ms.select([k])
        v, index = ms.view, ms.editor.stack.index()
        self.assertTrue(v.gizmo)
        a, b = v.arrow_on_screen("y")
        mid = (a + b) / 2
        ev = lambda kind, pos, btn=Qt.MouseButton.LeftButton: QMouseEvent(kind, pos, v.mapToGlobal(pos), btn,
                                                                           btn if kind != QEvent.Type.MouseButtonRelease else Qt.MouseButton.NoButton,
                                                                           Qt.KeyboardModifier.NoModifier)
        self.assertTrue(ms.tool.press(ev(QEvent.Type.MouseButtonPress, mid)))
        ms.tool.move(ev(QEvent.Type.MouseMove, mid + QPointF(0, -40)))         # up the screen: up the Y arrow
        self.assertGreater(ms.stage.offset(k)[1], 0)
        self.assertEqual(ms.stage.offsets, {})                                     # a preview
        ms.handle_key(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier))
        self.assertEqual((ms.stage.offset(k), ms.editor.stack.index()), (ZERO, index))
        ms.tool.press(ev(QEvent.Type.MouseButtonPress, mid))
        ms.tool.move(ev(QEvent.Type.MouseMove, mid + QPointF(0, -40)))
        ms.tool.release(ev(QEvent.Type.MouseButtonRelease, mid + QPointF(0, -40)))
        y = ms.stage.offsets[k][1]
        self.assertGreater(y, 0)
        self.assertEqual(ms.editor.stack.index(), index + 1)                        # one step for the whole drag
        self.assertAlmostEqual(ms.place_panel.spins[1].value(), round(y, 3))

    def test_one_history_for_placements_and_the_projector(self):
        ms, _session = self.staged()
        k = self.keys["Badge"]
        ms.select([k])
        ms.place_panel.spins[1].setValue(0.5)
        ms.tabs.setCurrentIndex(1)
        ms.add_projector()
        ms.tabs.setCurrentIndex(0)
        cmd_z = lambda shift=False: ms.handle_key(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier
                                                            | (Qt.KeyboardModifier.ShiftModifier if shift else Qt.KeyboardModifier.NoModifier)))
        self.assertTrue(cmd_z())                                                   # ⌘Z in Surfaces: the newest edit (the projector)
        self.assertIsNone(ms.projector)
        self.assertEqual(ms.stage.offset(k), (0.0, 0.5, 0.0))
        cmd_z()
        self.assertEqual(ms.stage.offset(k), ZERO)
        cmd_z(shift=True)
        cmd_z(shift=True)
        self.assertEqual((ms.stage.offset(k), ms.projector is not None), ((0.0, 0.5, 0.0), True))

    def test_undo_follows_the_shared_history_whatever_is_selected(self):
        ms, _session = self.staged()
        k = self.keys["Badge"]
        pp, prj = ms.place_panel, ms.proj_panel
        self.assertFalse(pp.undo_btn.isEnabled())
        self.assertIn("Nothing to undo", pp.undo_btn.toolTip())
        ms.select([k])
        pp.spins[0].setValue(0.25)
        ms.select([])                                                              # nothing selected: editing off, history on
        self.assertFalse(any(s.isEnabled() for s in pp.spins) or pp.reset_btn.isEnabled())
        self.assertTrue(pp.undo_btn.isEnabled())
        self.assertIn("Move X", pp.undo_btn.toolTip())
        ms.tabs.setCurrentIndex(1)
        ms.add_projector()
        ms.remove_projector()
        for b in (pp.undo_btn, prj.undo_empty):                                    # both tabs name the newest command
            self.assertIn("Remove projector", b.toolTip())
        click = lambda b: QTest.mouseClick(b, Qt.MouseButton.LeftButton)
        ms.tabs.setCurrentIndex(0)
        click(pp.undo_btn)                                                         # the button = ⌘Z: the projector comes back
        self.assertIsNotNone(ms.projector)
        self.assertIn("Add projector", pp.undo_btn.toolTip())
        self.assertIn("Remove projector", pp.redo_btn.toolTip())
        click(pp.undo_btn)
        click(pp.undo_btn)
        self.assertEqual(ms.stage.offset(k), ZERO)
        self.assertFalse(pp.undo_btn.isEnabled())
        self.assertIn("Nothing to undo", prj.undo_btn.toolTip())                    # never a stale command
        self.assertTrue(pp.redo_btn.isEnabled())
        ms.reset_project()                                                         # a new project: an empty history, said so
        self.assertFalse(pp.redo_btn.isEnabled() or prj.undo_empty.isVisible())
        self.assertIn("Nothing to redo", pp.redo_btn.toolTip())

    def test_saved_restored_held_while_missing_and_dropped_mid_drag(self):
        folder = os.path.join(self.tmp, "r.nitpix")
        ms, session = self.staged("r.nitpix")
        k = self.keys["Centre"]
        ms.select([k])
        ms.place_panel.spins[0].setValue(2.0)
        ms.select([self.keys["Badge"]])
        ms.placer.preview((0.0, 5.0, 0.0))                                         # dragging when the project closes
        self.close(ms, session)
        self.assertEqual(ms.stage.offsets, {})
        ms2, session2 = self.open(folder, new=False)
        k2 = next(o.key for o in ms2.stage.objects if o.display == "Centre")
        self.assertEqual(k2, k)                                                    # the same identity after reopening
        self.assertEqual(ms2.stage.offsets, {k: (2.0, 0.0, 0.0)})                  # the preview was never saved
        self.assertEqual(ms2.view._world[k][2].world[12], ms2.stage.imported(k).world[12] + 2.0)
        doc = self.saved(session2)
        copy_path = os.path.join(folder, doc["resources"][doc["sources"][0]["resource"]]["path"])
        self.close(ms2, session2)
        os.rename(copy_path, copy_path + ".away")                                  # the kept model is missing next time
        ms3, session3 = self.open(folder, new=False)
        self.assertIn(k.partition(":")[0], ms3.missing)
        ms3.saver.changed()
        ms3.flush()
        self.assertEqual(self.saved(session3)["placements"], {k: [2.0, 0.0, 0.0]})  # held, saved again, not dropped
        self.close(ms3, session3)
        os.rename(copy_path + ".away", copy_path)
        ms4, session4 = self.open(folder, new=False)
        self.assertEqual(ms4.stage.offsets, {k: (2.0, 0.0, 0.0)})

    def test_an_older_setup_opens_as_imported(self):
        folder = os.path.join(self.tmp, "o.nitpix")
        ms, session = self.staged("o.nitpix")
        ms.flush()
        doc = copy.deepcopy(self.saved(session))
        doc["version"] = 3
        doc.pop("placements", None)
        session.project.set_meta(mapsave.KEY, doc)
        self.close(ms, session)
        ms2, _s2 = self.open(folder, new=False)
        self.assertEqual(ms2.stage.offsets, {})
        self.assertTrue(all(ms2.stage.object(o.key) is ms2.stage.imported(o.key) for o in ms2.stage.objects))

    def test_a_failed_save_keeps_the_placement_and_retries(self):
        ms, session = self.staged()
        k = self.keys["Wall"]
        ms.select([k])
        ms.flush()
        with mock.patch.object(session.project, "set_meta", side_effect=OSError("disk full")):
            ms.place_panel.spins[2].setValue(-0.5)
            self.assertFalse(ms.flush())
            self.assertEqual(ms.saver.state, "error")
        self.assertEqual(ms.stage.offsets, {k: (0.0, 0.0, -0.5)})
        ms.retry_btn.click()
        self.assertEqual(self.saved(session)["placements"], {k: [0.0, 0.0, -0.5]})

    def test_framing_and_arrows_follow_the_moved_object(self):
        ms, _session = self.staged()
        k = self.keys["Badge"]
        ms.select([k])
        lo0, hi0 = ms.stage.box(k)
        ms.place_panel.spins[0].setValue(40.0)
        ms.frame_selected()
        self.assertAlmostEqual(ms.view.cam_target.x(), (lo0[0] + hi0[0]) / 2 + 40.0, places=3)
        self.assertAlmostEqual(ms.view.gizmo_origin[0], (lo0[0] + hi0[0]) / 2 + 40.0, places=3)
        ms.frame_all()
        self.assertGreaterEqual(ms.stage.bounds[1][0], hi0[0] + 40.0 - 1e-6)
        self.assertTrue(ms.view.gizmo)                                             # arrows on the selection in Surfaces
        ms.tabs.setCurrentIndex(1)
        self.assertFalse(ms.view.gizmo)                                            # no projector: none in Projectors


if __name__ == "__main__":
    unittest.main()
