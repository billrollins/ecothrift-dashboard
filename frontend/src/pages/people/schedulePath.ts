/**
 * The schedule's one address (Dash Update #239): every staff login opens it; whoever the API lets edit builds the week
 * there. Old links that land on it: `/schedule` and TimeClock's `?view=everyone`.
 */
export const SCHEDULE_PATH = '/people/schedule';

/** An old link to the week inside Home's TimeClock tab (#137 to #239). */
export const isOldScheduleLink = (params: URLSearchParams) => params.get('view') === 'everyone';
