interface ToggleSurface {
    querySelectorAll(selector: string): NodeListOf<Element>;
    addEventListener(type: string, listener: EventListener, capture?: boolean): void;
}

interface TogglePlot {
    marks: { type: string }[];
    interactors: { init(svg: ToggleSurface): void }[];
}

type ToggleFactory = (options: Record<string, unknown>) => (plot: TogglePlot) => void;

export function cellToggleOverrides(api: Record<string, unknown>) {
    return Object.fromEntries(
        ['toggle', 'toggleX', 'toggleY', 'toggleZ', 'toggleColor'].map(name => {
            const toggle = api[name] as ToggleFactory;
            const factory: ToggleFactory = options => {
                const addToggle = toggle(options);
                return plot => {
                    const mark = plot.marks.at(-1);
                    addToggle(plot);
                    if (!mark || !['cell', 'cellX', 'cellY'].includes(mark.type)) {
                        return;
                    }

                    const interactor = plot.interactors[plot.interactors.length - 1];
                    const init = interactor.init.bind(interactor);
                    // Observable Plot's sticky tip stops pointerdown on the SVG.
                    // Let Mosaic select the cell in capture before the tip runs.
                    interactor.init = svg => {
                        init({
                            querySelectorAll: svg.querySelectorAll.bind(svg),
                            addEventListener: (type, listener) =>
                                svg.addEventListener(type, listener, type === 'pointerdown'),
                        });
                    };
                };
            };
            return [name, factory];
        })
    );
}
