from pathlib import Path

import pandas as pd
from inspect_viz import Data, Selection
from inspect_viz.interactor import toggle_x
from inspect_viz.layout import vconcat
from inspect_viz.mark import bar_x, cell
from inspect_viz.plot import plot, write_html
from inspect_viz.transform import count
from playwright.sync_api import expect, sync_playwright


def test_cell_toggle_filters_linked_chart(tmp_path: Path) -> None:
    data = Data.from_dataframe(
        pd.DataFrame(
            {
                "group": ["a", "a", "a", "b", "b", "c"],
                "kind": ["x", "y", "y", "x", "y", "x"],
            }
        )
    )
    selection = Selection.crossfilter()
    dashboard = vconcat(
        plot(cell(data, x="group", y="kind", fill=count()), toggle_x(selection)),
        plot(bar_x(data, x=count(), y="kind", filter_by=selection), x_domain=[0, 3]),
    )
    path = tmp_path / "cell-toggle.html"
    write_html(path, dashboard)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page()
            page.goto(path.as_uri())
            selector = 'g[aria-label="bar"] rect'
            bars = page.locator(selector)
            expect(bars).to_have_count(2, timeout=20_000)
            before = bars.evaluate_all(
                "bars => bars.map(bar => +bar.getAttribute('width'))"
            )
            assert before[0] > 0 and before[0] == before[1]

            # Group a contains one x and two y out of three of each overall.
            first_cell = page.locator('g[aria-label="cell"] rect').first
            first_cell.click()
            page.wait_for_function(
                """({ selector, before }) => {
                    const bars = document.querySelectorAll(selector);
                    return bars.length === 2 && [...bars].every((bar, index) =>
                        Math.abs(+bar.getAttribute('width') - before[index] * (index + 1) / 3) < 0.5
                    );
                }""",
                arg={"selector": selector, "before": before},
                timeout=10_000,
            )
        finally:
            browser.close()
