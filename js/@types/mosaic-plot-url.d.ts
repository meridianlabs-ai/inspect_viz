declare module 'https://cdn.jsdelivr.net/npm/@uwdata/mosaic-plot@0.16.2/+esm' {
    export class Highlight {
        mark: any;
        selection: any;
        channels: [string, unknown][];
        svg?: SVGSVGElement;
        nodes?: NodeListOf<Element>;
        values?: (string | null)[][];
        constructor(mark: any, options: { selection: any; channels?: Record<string, unknown> });
        init(svg: SVGSVGElement): Promise<void>;
        update(): Promise<void>;
    }
}
