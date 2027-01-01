# Changelog

## [0.4.5](https://github.com/meridianlabs-ai/inspect_viz/compare/0.4.4...0.4.5) (2027-01-01)


### Security

* publish releases only from the release workflow's checked outputs ([#110](https://github.com/meridianlabs-ai/inspect_viz/issues/110)) ([cde88d8](https://github.com/meridianlabs-ai/inspect_viz/commit/cde88d886c8eea36911e78c819dfcd871d16d086))


### Bug Fixes

* handle samples without usage in scores_by_limit_df() ([#131](https://github.com/meridianlabs-ai/inspect_viz/issues/131)) ([3f6f33c](https://github.com/meridianlabs-ai/inspect_viz/commit/3f6f33c7655159cf01f1e6e62b731707e00fcff9))

## [0.4.4](https://github.com/meridianlabs-ai/inspect_viz/compare/0.4.3...0.4.4) (2026-12-29)


### Bug Fixes

* make transform.lead() emit a lead transform instead of lag ([#119](https://github.com/meridianlabs-ai/inspect_viz/issues/119)) ([ac17c1a](https://github.com/meridianlabs-ai/inspect_viz/commit/ac17c1acb50d1f3a23e0cfe97b4ebce81ec35865))
* place each task on the same radar axis for every model ([#120](https://github.com/meridianlabs-ai/inspect_viz/issues/120)) ([3f4d811](https://github.com/meridianlabs-ai/inspect_viz/commit/3f4d811ee9153c473b47cf17076c65a5e99af82f))
* restore options when options_context() exits ([#118](https://github.com/meridianlabs-ai/inspect_viz/issues/118)) ([205f000](https://github.com/meridianlabs-ai/inspect_viz/commit/205f000e7f595cce19cdb0605db3626f28f90011))

## [0.4.3](https://github.com/meridianlabs-ai/inspect_viz/compare/0.4.2...0.4.3) (2026-12-01)


### Bug Fixes

* mount plot tooltips on document.body so one widget can't hide or distort them ([#50](https://github.com/meridianlabs-ai/inspect_viz/issues/50)) ([85003af](https://github.com/meridianlabs-ai/inspect_viz/commit/85003afdcfb49ffad3d21a20cf06ccd6a4f9740e))

## [0.4.2](https://github.com/meridianlabs-ai/inspect_viz/compare/v0.4.1...0.4.2) (2026-10-16)


### Features

* HtmlPage renders several components on one page with one runtime ([#46](https://github.com/meridianlabs-ai/inspect_viz/issues/46)) ([5186103](https://github.com/meridianlabs-ai/inspect_viz/commit/5186103200dc2681e513efdcda77f5c1d330a974))
* require Python 3.11 and test on Python 3.14 ([#45](https://github.com/meridianlabs-ai/inspect_viz/issues/45)) ([f209305](https://github.com/meridianlabs-ai/inspect_viz/commit/f20930578b681d231a2b175fa4c96a44ba434de2))


### Bug Fixes

* to_html embeds only the tables the component reads ([#40](https://github.com/meridianlabs-ai/inspect_viz/issues/40)) ([8e7a215](https://github.com/meridianlabs-ai/inspect_viz/commit/8e7a215d4c670419163e595cf8257a6bd1f73339))

## [0.4.1](https://github.com/meridianlabs-ai/inspect_viz/compare/v0.4.0...v0.4.1) (2026-07-09)


### Documentation

* fix typo in model_info ([11e2618](https://github.com/meridianlabs-ai/inspect_viz/commit/11e26183075e182fa6052d79552f2b86a5435713))
* fix typo in model_info & args for prepare ([4495df5](https://github.com/meridianlabs-ai/inspect_viz/commit/4495df5527c853dc365ebca8021847d06ddea6be))

## 0.4.0 (April 19, 2026)

- Quarto: Write plot data to content-addressed `site_data/immutable/*.arrow` assets and fetch via the browser Cache API.
- Quarto: Bypass the ~3.5 MB ipywidgets loader in favor of a small inline bootstrap.
- Quarto: Placeholder loading shimmer so that plots occupy their full size even before loading.
- Quarto: Optional `js+png` output mode embeds static PNG fallback for each plot so plots are visible immediately.

## 0.3.5 (December 5, 2025)

- Views: Take view functions out of beta.

## 0.3.4 (October 27, 2025)

- Radar: Fill selected polygons only, correct quadrant angles for labels, default to `task_name`.

## 0.3.3 (October 27, 2025)

- Views: Add `scores_radar`, `scores_radar_by_task`, and `scores_radar_by_metric` views.
- Views: Improvements to `scores_by_limit`.
- Plots: Improve heatmap defaults.
- Marks: Position radar labels using pixel offset with angle-quadrant awareness.
- Packaging: Export `__version__`.

## 0.3.2 (August 16, 2025)

- Views: Add `samples_heatmap` view.
- Views: Add custom legend support to all views; add `title` and `marks` to `scores_by_limit`.
- Legend: Improved appearance for `top` / `bottom` frame anchors.
- Compatibility: Adapt correctly to JupyterLab themes.

## 0.3.1 (August 12, 2025)

- Views: Add `scores_by_limit` view.
- Plots: Add `orientation` option to heatmap; allow container to grow to content.
- Marks: Improved support for date-based regression lines.
- Legend: Various improvements; remove bottom margin.
- Quarto: Format detection updated for Quarto 1.8.
- Testing: Add test suite and build workflow.

## 0.3.0 (August 3, 2025)

- Views: Add `scores_by_factor` view.
- Views: Rename `scores_with_baseline` to `scores_by_model`.
- Views: Add `title` and `marks` arguments to built-in views.
- Plots: PNG output with `"auto"` detection for Quarto.
- Plots: Dashboard layout support.
- Marks: Add `baseline` mark; `rule_y` no longer requires data.
- Tooltips: Support boolean value filtering; pass user channels through.
- Tool calls: Add log-link support.
- Transforms: More flexible `ci_bounds` with distinct channels for lower and upper bounds.
- Docs: Add citation, Twitter card, and `llms.txt`.

## 0.2.8 (July 25, 2025)

- Views: Add frontier support to `scores_timeline`.
- Views: `scores_timeline` supports data transformed with `model_info`.
- Plots: Heatmap accepts `Legend` directly; add sorting option.
- Plots: Switch built-in views to use `model_display_name`.
- Marks: Text collision handling, opt-in per plot.
- Tooltips: Dismiss on scroll; improved initialization; set min-width.
- Legend: Allow `False` to disable legend on any view.
- Docs: Add data preparation documentation.

## 0.2.7 (July 18, 2025)

- Views: Fix color domain for `scores_timeline`.
- Tables: Tweak column width behavior.

## 0.2.6 (July 18, 2025)

- Packaging: Improve publish workflow.

## 0.2.5 (July 18, 2025)

Initial release.
