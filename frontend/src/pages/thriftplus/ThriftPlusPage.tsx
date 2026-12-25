import { Box, Tab, Tabs, Typography } from '@mui/material';
import { useSearchParams } from 'react-router-dom';
import CalculatorTab from './CalculatorTab';
import FloorStockTab from './FloorStockTab';
import MembersTab from './MembersTab';
import OverstockTab from './OverstockTab';
import OverviewTab from './OverviewTab';
import RegisterTab from './RegisterTab';
import RewardsTab from './RewardsTab';
import StaffTab from './StaffTab';

const TABS = ['members', 'staff', 'rewards', 'register', 'overview'] as const;
/**
 * On Retail > Archive since 2026-12-24 (navigation/retailArchive.ts): no overstock mark was ever made, the Calculator
 * cannot save on the 5 to 10% rule, and Floor stock was for launch. Each still opens by its address, and its own tab
 * shows while it is open.
 */
const ARCHIVED_TABS = ['overstock', 'calculator', 'floor'] as const;
type TabKey = (typeof TABS)[number] | (typeof ARCHIVED_TABS)[number];

const LABEL: Record<TabKey, string> = {
  members: 'Members', staff: 'Staff', rewards: 'ThriftBucks', register: 'Register', overview: 'Overview',
  overstock: 'Overstock', calculator: 'Calculator', floor: 'Floor stock',
};

/**
 * Thrift+ in Dash: member service (find, sign up, verify, member codes, second adult, revoke; Phase 1); the
 * reward engine's dry run (Phase 2); 18+ products and member returns (Phase 3). No physical card since
 * 2026-10-14 (owner): members show the member QR in the app or give their phone, so the card batches tab is gone.
 * Staff: every staff member's own membership, made, linked or merged (owner 2026-10-15). Superuser-only in the nav
 * until launch (10-20).
 */
export default function ThriftPlusPage() {
  const [params, setParams] = useSearchParams();
  const raw = params.get('tab');
  const asked = raw === 'families' ? 'overstock' : raw; // the Families tab became Overstock (10-19)
  const archived = ARCHIVED_TABS.find((key) => key === asked);
  const tab: TabKey = archived ?? TABS.find((key) => key === asked) ?? 'members';
  return (
    <Box>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, flexWrap: 'wrap' }}>
        <Typography variant="h5" component="h1" sx={{ fontWeight: 800, flex: 1 }}>Thrift+</Typography>
      </Box>
      <Tabs
        value={tab}
        onChange={(_, v: TabKey) => setParams(v === 'members' ? {} : { tab: v })}
        variant="scrollable"
        sx={{ mb: 2 }}
      >
        {[...TABS, ...(archived ? [archived] : [])].map((key) => (
          <Tab key={key} value={key} label={LABEL[key]} sx={{ textTransform: 'none' }} />
        ))}
      </Tabs>
      {tab === 'members' ? <MembersTab /> : null}
      {tab === 'staff' ? <StaffTab /> : null}
      {tab === 'rewards' ? <RewardsTab /> : null}
      {tab === 'overstock' ? <OverstockTab /> : null}
      {tab === 'calculator' ? <CalculatorTab /> : null}
      {tab === 'floor' ? <FloorStockTab /> : null}
      {tab === 'register' ? <RegisterTab /> : null}
      {tab === 'overview' ? <OverviewTab /> : null}
    </Box>
  );
}
