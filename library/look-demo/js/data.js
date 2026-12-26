/* SAMPLE DATA for a made-up tailoring shop. Nothing here is a real person, price or booking. */
'use strict';
const _ = s => s;                                   // marks a word for js/words.js
const TODAY = new Date(2027, 0, 12, 13, 20);        // the sample's own "now", so every visit shows the same day

/* The map. u,v = the centre of a place on a wide screen, as shares of the window. On a tall screen they stand in two columns, in this order. */
const PLACES = [
  { id: 'calendar', icon: 'calendar', name: _('Calendar'), at: [.145, .2], z: .05, fig: () => '9', say: _('appointments today'), note: _('Next: 14:00, a fitting'), acts: [[_('Today'), 'calendar', { view: 'day' }], [_('Week'), 'calendar', { view: 'week' }], [_('Agenda'), 'calendar', { view: 'agenda' }]] },
  { id: 'orders', icon: 'counter', name: _('Orders'), at: [.145, .5], z: -.04, fig: () => String(ORDERS.length), say: _('open'), alert: () => count('late') + ' ' + t('late'), note: _('Two are due before five'), acts: [[_('Late'), 'orders', { filter: 'late' }], [_('Due today'), 'orders', { filter: 'today' }]] },
  { id: 'workshop', icon: 'workshop', name: _('Workshop'), at: [.145, .8], z: .02, fig: () => String(count('work')), say: _('being sewn'), note: _('6 h 20 of work left today'), acts: [[_('Being sewn'), 'orders', { filter: 'work' }]], go: ['orders', { filter: 'work' }] },
  { id: 'collecting', icon: 'collecting', name: _('Collecting'), at: [.385, .885], z: .06, fig: () => String(count('ready')), say: _('ready to collect'), note: _('Longest wait: 4 days'), acts: [[_('Ready'), 'orders', { filter: 'ready' }]], go: ['orders', { filter: 'ready' }] },
  { id: 'formula', icon: 'formula', name: _('Prices'), at: [.855, .2], z: -.03, fig: () => '18', say: _('formulas'), note: _('One price is waiting for a yes'), acts: [[_('Lined dress hem'), 'formula', {}], [_('Minutes'), 'minutes', {}]] },
  { id: 'money', icon: 'money', name: _('Money'), at: [.855, .5], z: .05, fig: () => money(1284, 0), gold: 1, say: _('taken today'), note: _('Up 12 % on last Tuesday'), acts: [[_('Takings chart'), 'money', {}]] },
  { id: 'team', icon: 'backstage', name: _('Team'), at: [.855, .8], z: -.02, fig: () => '3', say: _('working today'), note: _('Ada is on her break'), acts: [[_('Team'), 'team', {}]] },
  { id: 'assistant', icon: 'extras', name: _('Assistant'), at: [.615, .885], z: .03, fig: () => '1', say: _('change to approve'), note: _('Sample, not connected'), acts: [[_('Open'), 'assistant', {}]] },
  { id: 'holograms', icon: 'factors', name: _('Holograms'), at: [.385, .115], z: -.05, fig: () => '6', say: _('plug-ins'), note: _('Swap one and nothing else moves'), acts: [[_('Swap'), 'holograms', {}]] },
  { id: 'settings', icon: 'options', name: _('Settings'), at: [.615, .115], z: .04, fig: () => THEME_NAME(), say: _('theme'), note: _('Look, motion and languages'), acts: [[_('Theme'), 'settings', {}], [_('Language'), 'settings', {}]] }
];

/* Every tool, feature and setting. [name, icon, screen, params, children]. A name with no screen belongs to a product build. */
const MENU = [
  [_('Work'), 'counter', 0, 0, [
    [_('Calendar'), 'calendar', 0, 0, [[_('Day'), 'calendar', 'calendar', { view: 'day' }], [_('Week'), 'calendar', 'calendar', { view: 'week' }], [_('Month'), 'calendar', 'calendar', { view: 'month' }], [_('Agenda'), 'calendar', 'calendar', { view: 'agenda' }], [_('Blocked time'), 'lock', 0, 0, [[_('Lunch and breaks'), 'lock'], [_('Holidays'), 'lock'], [_('Closing days'), 'lock']]], [_('Opening hours'), 'info']]],
    [_('Orders'), 'counter', 0, 0, [[_('All orders'), 'counter', 'orders', { filter: 'all' }], [_('Due today'), 'calendar', 'orders', { filter: 'today' }], [_('Late'), 'info', 'orders', { filter: 'late' }], [_('Ready to collect'), 'collecting', 'orders', { filter: 'ready' }]]],
    [_('Workshop'), 'workshop', 'orders', { filter: 'work' }], [_('Collecting'), 'collecting', 'orders', { filter: 'ready' }], [_('Customers'), 'home'], [_('Messages'), 'edit'], [_('Deliveries'), 'arrow-right'], [_('Repairs'), 'hem-finish']]],
  [_('Prices'), 'formula', 0, 0, [
    [_('Formulas'), 'formula', 0, 0, [[_('Lined dress hem'), 'formula', 'formula', {}], [_('Create from scratch'), 'add'], [_('Start from a copy'), 'backstage'], [_('Time presets'), 'calendar', 0, 0, [[_('Unpicking'), 'minus'], [_('Pinning'), 'hem-finish'], [_('Stitching'), 'workshop']]]]],
    [_('Factors'), 'factors', 0, 0, [[_('Fabric'), 'fabric', 0, 0, [[_('Delicate'), 'fabric'], [_('Stretch'), 'width'], [_('Heavy'), 'lining']]], [_('Needed sooner'), 'arrow-up'], [_('Lining'), 'lining']]],
    [_('Rate per minute'), 'money', 'minutes', {}], [_('Smallest charge'), 'arrow-down'], [_('Tax'), 'money'], [_('Price list'), 'prices']]],
  [_('Money'), 'money', 0, 0, [[_('Takings'), 'money', 'money', {}], [_('Invoices'), 'edit'], [_('Deposits'), 'add'], [_('Refunds'), 'back'], [_('Currencies'), 'prices'], [_('Export'), 'arrow-down']]],
  [_('Team'), 'backstage', 0, 0, [[_('People'), 'backstage', 'team', {}], [_('Portraits'), 'info', 'team', {}], [_('Certificates'), 'check', 'team', {}], [_('Hours'), 'calendar'], [_('Who sees what'), 'lock'], [_('Pay'), 'money']]],
  [_('Settings'), 'options', 0, 0, [
    [_('Look'), 'options', 0, 0, [[_('Theme'), 'options', 0, 0, [[_('Dark'), 'check', '!theme', 'dark'], [_('Light'), 'check', '!theme', 'light'], [_('Follow my device'), 'check', '!theme', 'auto']]], [_('Icons'), 'edit', 0, 0, [[_('Clean line'), 'check', '!icons', 'line'], [_('Solid'), 'check', '!icons', 'solid']]], [_('Motion'), 'arrow-right', 'settings', {}], [_('Solid surfaces'), 'backstage', 'settings', {}]]],
    [_('Languages'), 'info', 'settings', {}], [_('Holograms'), 'factors', 'holograms', {}], [_('Business'), 'home'], [_('Brand and logo'), 'edit'], [_('Connections'), 'extras'], [_('Sign out'), 'sign-out']]],
  [_('This demonstration'), 'info', 0, 0, [[_('The map'), 'home', 'map', {}], [_('Four levels deep'), 'formula', 'metre', {}], [_('Small labels, before and after'), 'search', 'labels', {}], [_('Shared parts'), 'backstage', 'parts', {}], [_('Assistant'), 'extras', 'assistant', {}], [_('Takings chart'), 'money', 'money', {}]]]
];

const STAFF = [{ id: 'mia', name: 'Mia Hart', job: _('Fittings and dresses'), h: '6 h 15' }, { id: 'sam', name: 'Sam Oduya', job: _('Suits and coats'), h: '7 h 00' }, { id: 'ada', name: 'Ada Lind', job: _('Repairs and zips'), h: '5 h 30' }];

const STATES = { waiting: [_('Waiting'), 'more', 'quiet'], work: [_('Being sewn'), 'workshop', 'turq'], ready: [_('Ready'), 'check', 'green'], late: [_('Late'), 'info', 'red'] };
const ORDERS = (() => {
  const who = 'Rosa Bell,Tom Ferris,Ines Duarte,Kofi Mensah,Lena Voss,Omar Haddad,Priya Nair,Jack Moran,Yuki Tan,Clara Weiss,Ben Aldous,Nadia Karim,Hugo Blanc,Elif Kaya,Sean Doyle,Marta Nowak,Leo Conti,Amina Yusuf,Paul Reeve,Greta Holm,Ivan Petrov,Zoe Marsh,Ali Rahimi,Eva Lund'.split(',');
  const what = [[_('Lined dress hem'), 88.56], [_('Trouser hem'), 18], [_('New zip'), 24.5], [_('Jacket sleeves'), 46], [_('Take in waist'), 32], [_('Coat lining'), 120], [_('Curtain hem'), 54]];
  const st = ['work', 'ready', 'late', 'waiting', 'work', 'ready', 'work', 'waiting', 'ready', 'work', 'late', 'work'];
  return who.map((n, i) => ({ no: 2041 + i, who: n, what: what[i % 7][0], price: what[i % 7][1], state: st[i % 12], due: st[i % 12] === 'late' ? -1 - i % 3 : i % 5, staff: STAFF[i % 3].id }));
})();
const count = k => ORDERS.filter(o => k === 'all' ? 1 : k === 'today' ? o.due === 0 : o.state === k).length;

/* one day of the calendar: [staff, start, length, what, who or null when blocked] in hours */
const DAY = [['mia', 9, 1, _('Fitting'), 'Rosa Bell'], ['mia', 10.5, 1.5, _('Lined dress hem'), 'Lena Voss'], ['mia', 12.5, 1, _('Lunch'), null], ['mia', 14, 1, _('Fitting'), 'Priya Nair'], ['mia', 15.5, 2, _('Take in waist'), 'Clara Weiss'],
  ['sam', 9.5, 2, _('Jacket sleeves'), 'Tom Ferris'], ['sam', 12, 1, _('Lunch'), null], ['sam', 13, 1.5, _('Coat lining'), 'Omar Haddad'], ['sam', 15, 1, _('Fitting'), 'Jack Moran'], ['sam', 16.5, 1.5, _('Training'), null],
  ['ada', 9, 1.5, _('Delivery of cloth'), null], ['ada', 11, 1, _('New zip'), 'Ines Duarte'], ['ada', 13, .75, _('Lunch'), null], ['ada', 14, .75, _('Trouser hem'), 'Yuki Tan'], ['ada', 15.25, 1.25, _('Curtain hem'), 'Kofi Mensah']];
const blocks = {};
function dayOf(d) {                                  // the same day gives the same bookings on every visit
  const k = d.toDateString(), wd = d.getDay();
  if (!blocks[k]) blocks[k] = wd === 0 ? [] : d.toDateString() === TODAY.toDateString() ? DAY.slice() : DAY.filter((_, i) => (i * 7 + d.getDate() * 3 + wd) % 5 > (wd === 6 ? 2 : 1)).map(b => b.slice());
  return blocks[k];
}

/* the price, worked out once and read by every level */
const F = { hem: 2.4, setup: 6, press: 4, metre: [[_('Unpicking'), 2.5], [_('Pinning'), 2], [_('Stitching'), 4], [_('Finishing'), 1.5]], delicate: 25, rate: 1.5, rush: 20, tax: 20 };
function price() {
  const per = F.metre.reduce((a, m) => a + m[1], 0), along = F.hem * per, extra = (along + F.press) * F.delicate / 100, min = F.setup + along + F.press + extra;
  const work = min * F.rate, rush = work * F.rush / 100, net = work + rush, tax = net * F.tax / 100;
  return { per, along, extra, min, work, rush, net, tax, total: net + tax };
}
const TAKINGS = { cols: ['w1', 'w2', 'w3', 'w4', 'w5', 'w6'], rows: [_('Dresses'), _('Suits'), _('Repairs')], values: [[1320, 1480, 1260, 1710, 1890, 2140], [980, 1120, 1340, 1190, 1420, 1510], [610, 540, 720, 690, 760, 830]] };
