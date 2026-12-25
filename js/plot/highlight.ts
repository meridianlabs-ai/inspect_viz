import { Highlight } from 'https://cdn.jsdelivr.net/npm/@uwdata/mosaic-plot@0.16.2/+esm';
import {
    and,
    isAggregateExpression,
    max,
} from 'https://cdn.jsdelivr.net/npm/@uwdata/mosaic-sql@0.16.2/+esm';

/**
 * A highlight interactor that evaluates its selection predicate safely on
 * aggregated marks.
 *
 * Mosaic 0.16.2 adds the selection predicate as a plain SELECT expression even
 * when the mark query groups or aggregates rows. DuckDB then rejects the query
 * when the selection filters a column the mark does not group by ("column must
 * appear in the GROUP BY clause"). For aggregate queries we select an aggregate
 * of the predicate instead, so a group is highlighted if any of its rows
 * matches the selection.
 */
export class HighlightInteractor extends Highlight {
    async update(): Promise<void> {
        const { svg, nodes, channels, values, mark, selection } = this;
        if (!svg || !nodes || !values) return;

        const test = await predicateFunction(mark, selection);

        for (let i = 0; i < nodes.length; ++i) {
            const node = nodes[i];
            const base = values[i];
            const selected = test(getDatum(node));
            for (let j = 0; j < channels.length; ++j) {
                const [attr, value] = channels[j];
                node.setAttribute(attr, String(selected ? base[j] : value));
            }
        }
    }
}

/** Return the row index bound to a Plot-generated SVG element. */
function getDatum(node: Element): number {
    let el: Element = node;
    if (el.tagName === 'a' && el.children[0]) {
        el = el.children[0];
    }
    const data = (el as unknown as { __data__?: unknown }).__data__;
    return (Array.isArray(data) ? data[0] : data) as number;
}

async function predicateFunction(mark: any, selection: any): Promise<(index: number) => boolean> {
    const predicate = selection?.predicate(mark);
    if (!predicate || predicate.length === 0) {
        return () => true;
    }

    // set flag so we do not skip cross-filtered sources
    const filter = mark.filterBy?.predicate(mark, true);
    const query = mark.query(filter);
    (query.queries || [query]).forEach((q: any) => {
        const aggregate = { __: max(and(predicate)) };
        if (q._groupby.length) {
            q.select(aggregate);
        } else if (q._select.some((c: any) => isAggregateExpression(c.expr))) {
            q.setSelect(aggregate);
        } else {
            q.setSelect({ __: and(predicate) });
        }
    });

    const data = await mark.coordinator.query(query);
    const values = data.getChild?.('__');
    return !(data.numRows || data.length)
        ? () => false
        : values
          ? (i: number) => Boolean(values.at(i))
          : (i: number) => Boolean(data[i].__);
}

/**
 * Interactor directive for the `highlight` spec entry. Replaces the stock
 * Mosaic directive for the aggregate-mark defect described above.
 */
export function highlight({ by, ...channels }: { by: any; [key: string]: unknown }) {
    return (plot: any) => {
        const mark = plot.marks[plot.marks.length - 1];
        plot.addInteractor(new HighlightInteractor(mark, { selection: by, channels }));
    };
}
