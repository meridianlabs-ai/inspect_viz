import { Spec } from 'https://cdn.jsdelivr.net/npm/@uwdata/mosaic-spec@0.16.2/+esm';
import { visitPlot } from '../util/spec';

export const applyAggExpressions = (spec: Spec) => {
    // The Mosaic spec parser handles `sql` expressions but not `agg` ones. It detects
    // aggregate functions within `sql`, so pass `agg` channels along as `sql`.

    visitPlot(spec, (plot: Object) => {
        if ('plot' in plot && Array.isArray(plot.plot)) {
            for (const mark of plot.plot) {
                for (const [channel, value] of Object.entries<any>(mark)) {
                    if (typeof value?.agg === 'string') {
                        const { agg, ...options } = value;
                        mark[channel] = { sql: agg, ...options };
                    }
                }
            }
        }
    });
};
