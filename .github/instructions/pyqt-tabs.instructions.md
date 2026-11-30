---
description: "Use when editing PyQt tab modules, tab wiring in main_window.py or menus.py, shared tab widgets, or pytest tab regression files. Covers BaseTabWidget patterns, sequence editor styling, and focused GUI test expectations."
name: "PyQt Tab Workflow"
applyTo: modules/*_tab.py, tests/test_*_tabs.py, utils/common_components.py, main_window.py, menus.py
---

# PyQt Tab Workflow

- Use [AGENTS.md](../AGENTS.md) for repo-wide architecture, commands, and FASTA semantics. Keep this file focused on tab and tab-test work.
- Prefer `BaseTabWidget` from [utils/common_components.py](../utils/common_components.py): file-processing tabs use `BaseTabWidget(..., "file")`; sequence-processing tabs use `BaseTabWidget(..., "sequence")`.
- For sequence `QTextEdit` widgets, use `apply_sequence_editor_style(...)` instead of ad hoc stylesheet snippets. Use `set_transparent_text_viewport(...)` for other editors that need a transparent viewport. The scoped rule lets the editor's context menu keep its own theme colors.
- For alignment previews, CLUSTAL-style blocks, or other column-aligned reports rendered in `QTextEdit`, disable line wrapping with `QTextEdit.LineWrapMode.NoWrap`; wrapped columns make scientific output unreadable.
- Use the shared QSS typography roles: `sectionTitle` / `QGroupBox` (15px), body (14px), and `hintLabel` / `mutedText` / `statusText` (13px). Sequence editors and logs use shared monospace rules; avoid local font-size overrides. Keep the feature name in the tab bar; do not repeat it as a heading above the page content.
- Keep all single-line inputs (including drag-and-drop file paths and editable combo boxes) in the shared 14px UI font, so their placeholders match. Reserve monospace for sequence/alignment editors, multi-line data panels and logs.
- Button styling uses `actionRole`: `primary` for execution, `secondary` for supporting actions, `quiet` (with a fine border) for Clear/Help, and `danger` for stopping work. Main-window tab setup supplies defaults for existing standard labels before parenting; set explicit roles for custom labels. Keep colors in QSS; exports remain secondary even if legacy `accentButton` is set.
- Use `unify_button_size` for text actions: 90px for one word, 140px for multiple words, 32px high; longer captions expand to fit. Main-window tab setup applies this to all existing buttons. Preserve icon-only toolbar sizing; avoid later local size overrides.
- For file-mode tabs, add `self.content_area.addStretch()` after the main controls so the shared log area stays anchored near the bottom.
- Reuse `validate_input_path(...)` and `validate_output_path(...)` from [utils/common_components.py](../utils/common_components.py) instead of open-coded validation.
- When adding or renaming a tab, update the tab module under `modules/`, the matching `open_*_tab()` method in [main_window.py](../main_window.py), and the corresponding `QAction` in [menus.py](../menus.py) together.
- Follow the nearby `MainWindow` behavior for tab reuse. Some features reuse a single tab instance, while others intentionally open a fresh tab each time.
- Source UI literals stay English; add Chinese translations to `resources/i18n/zh-CN/`. Use `tr_ui` / `tr_format` for late-bound text. Static option combos use `enable_combo_translation`; read their source values with `combo_value` and select with `set_combo_value`. Keep user-supplied identifiers untranslated. See [the language-pack guide](../../resources/i18n/README.md).
- For tests under `tests/test_*_tabs.py`, keep `QT_QPA_PLATFORM=offscreen`, prefer focused pytest selections first, and assert the user-visible behavior that matches the tab type:
- File-mode tabs: output artifacts plus log/status text.
- Sequence-mode tabs and window wiring: editor styling, menu labels, and single-instance tab behavior where applicable.
