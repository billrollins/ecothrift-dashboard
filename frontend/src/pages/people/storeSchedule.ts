/**
 * The Store schedule page's address (Dash Update #239): the week for everyone, read only. Managers build the week at
 * /people/schedule. Old links that land here: TimeClock's `?view=everyone`, and a staff login at /people/schedule.
 */
export const STORE_SCHEDULE_PATH = '/schedule';

/** An old link to the week inside Home's TimeClock tab (#137 to #239). */
export const isOldStoreScheduleLink = (params: URLSearchParams) => params.get('view') === 'everyone';
