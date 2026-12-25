import { Suspense, useCallback, useEffect, useState } from 'react';
import { Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  AppBar,
  Box,
  ButtonBase,
  Drawer as MuiDrawer,
  IconButton,
  Toolbar,
  Typography,
  useMediaQuery,
  useTheme,
  Divider,
} from '@mui/material';
import MenuIcon from '@mui/icons-material/Menu';
import { useQuery } from '@tanstack/react-query';
import { useAuth } from '../../contexts/AuthContext';
import { LoadingScreen } from '../feedback/LoadingScreen';
import { AppErrorBoundary } from '../feedback/AppErrorBoundary';
import { ObjectModalProvider } from '../objects/ObjectModal';
import { VIEW_AS_BAND_VAR } from '../viewAs/ViewAsBanner';
import { Sidebar, SIDEBAR_WIDTH } from './Sidebar';
import { PhoneTabBar } from './PhoneTabBar';
import { PhoneShellContext } from './phoneShell';
import { phoneShellTitle, showsPhoneTabBar } from './phoneFirstRoutes';
import { getAppVersion } from '../../api/core.api';
import { useRememberPage } from '../dashFixes/rememberPage';
import logo from '../../assets/eco-thrift-logo-color.svg';
import logoIcon from '../../assets/eco-thrift-mark-color.svg';
import { dashboardPalette } from '../dashboard/dashboardCardStyles';
import { dutyColors } from '../duty/tokens';
import { RESTORATION_BENCH_PATH } from '../../pages/restoration/restorationRoutes';
import { ClockPill } from './ClockPill';
import { RotationPrompt } from '../routines/RotationPrompt';
import { TOP_BAR_SLOT_ID, TopBarBannerHost } from './TopBarBanners';
import { PAGE_HEAD_SLOT_ID } from './PageHead';
import { NotificationBell } from './NotificationBell';
import { ReportSomethingButton } from './ReportSomethingButton';
import { AccountMenu } from './AccountMenu';
import { useDashboardTab } from '../../navigation/dashboardTabs';
import { hasRunner } from '../../pages/routines/todayRunner';
import { PrintServerButton } from '../printing/PrintServerButton';
import { PhonePrintStationRunner } from '../printing/PhonePrintStationRunner';
import { KitPageContext } from '../page/kitSignal';
import { pageTitleFor } from '../../navigation/pageRegistry';
import { SCHEDULE_PATH } from '../../pages/people/schedulePath';

const DASHBOARD_BACKDROP = dashboardPalette.backdrop;

/** The View as band's height (0 when not viewing): the shell starts below it. */
const BAND = `var(${VIEW_AS_BAND_VAR}, 0px)`;

export default function MainLayout() {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('md'));
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user } = useAuth();
  const lang = user?.language === 'es' ? 'es' : 'en';
  const navigate = useNavigate();
  const location = useLocation();
  // Pages built with the kit (PageShell) mark themselves; while one is on screen the top bar names the page (#134).
  const [kitPages, setKitPages] = useState(0);
  const markKitPage = useCallback((delta: 1 | -1) => setKitPages((n) => Math.max(0, n + delta)), []);
  // The Dashboard is two tabs: Store (the olive numbers page) and My day (what /today was).
  const dashboardTab = useDashboardTab();
  const isDashboardPath = location.pathname === '/dashboard';
  const isDashboard = isDashboardPath && dashboardTab === 'store';
  // The other Home tabs (HR, Routines, Calendar, Messages, Profile) draw the same Home band edge to edge.
  const isHomeTab = isDashboardPath && dashboardTab !== 'store' && dashboardTab !== 'myday';
  const isToday = (isDashboardPath && dashboardTab === 'myday')
    || location.pathname === '/today' || location.pathname.startsWith('/today/');
  // A routine open (on the Routines tab since #137) draws its own pane edge to edge, like the runner always did.
  const isTodayRunner = (isToday || isDashboardPath) && hasRunner(new URLSearchParams(location.search));
  const isRestoration = location.pathname.startsWith('/restoration');
  const isRestorationBench = location.pathname === RESTORATION_BENCH_PATH;
  const isFieldMobile = isMobile && location.pathname.startsWith('/pos/deliveries/field');
  // Routines and its Admin control room draw their own panes edge to edge.
  const isRoutines = location.pathname.startsWith('/routines') || location.pathname.startsWith('/admin/routines');
  const isRetailQa = location.pathname.startsWith('/admin/retail-qa');
  // Signage (#129): the store map takes the full height under the top bar; the page lays itself out edge to edge.
  const isSignage = location.pathname.startsWith('/facilities/signage');
  // Schedule (#239): seven days need the whole window, so the page draws its own lean gutters.
  const isSchedule = location.pathname.startsWith(SCHEDULE_PATH);
  // Auctions (#320): the list fills the window and scrolls inside itself.
  const isAuctions = location.pathname.startsWith('/buying/auctions');
  const isStaffRoutines = location.pathname.startsWith('/routines');
  const isFloorDesk = !isMobile && (isDashboard || isToday || isStaffRoutines || isHomeTab);
  const isPhoneShell = isMobile && showsPhoneTabBar(location.pathname, location.search);
  // The Preprocessing page (#247, Bill 12-02): the whole window for the manifest; the menu pops out from the top bar.
  const isFocusPage = !isMobile && location.pathname.startsWith('/preprocessing');
  const drawerTemporary = isMobile || isFocusPage;

  const handleDrawerToggle = () => setMobileOpen(!mobileOpen);

  useRememberPage();

  const { data: appVersion } = useQuery({
    queryKey: ['appVersion'],
    queryFn: async () => {
      const { data } = await getAppVersion();
      return data;
    },
    staleTime: Infinity,
  });

  useEffect(() => {
    const openFieldNavigation = () => setMobileOpen(true);
    window.addEventListener('eco-field-toggle-nav', openFieldNavigation);
    return () => window.removeEventListener('eco-field-toggle-nav', openFieldNavigation);
  }, []);

  const sidebarContent = (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        minWidth: 0,
        overflowX: 'hidden',
      }}
    >
      {/* The logo is home: it opens the Dashboard (its last tab). Its block is the top bar's height, so the grey line
          under it meets the line under the top bar (Bill, Dash Updates #32). */}
      <Box
        sx={{
          height: isPhoneShell ? 56 : { xs: 56, sm: 64 }, flexShrink: 0, px: 1,
          display: 'flex', alignItems: 'center', justifyContent: 'center', minWidth: 0, overflow: 'hidden',
        }}
      >
        <ButtonBase
          aria-label="Dashboard"
          data-testid="sidebar-logo"
          onClick={() => {
            setMobileOpen(false);
            navigate('/dashboard');
          }}
          sx={{ maxWidth: '100%', borderRadius: 1 }}
        >
          {/* The vector master (design/brand/logo) has no clear band, so it is sized by width: the same 174 / 198 px
              the old PNG's art drew at. The block keeps its fixed height, so the top line never moves. */}
          <Box
            component="img"
            src={logo}
            alt="Eco-Thrift"
            sx={{ display: 'block', maxWidth: '100%', height: 'auto', width: isPhoneShell ? 174 : { xs: 174, sm: 198 } }}
          />
        </ButtonBase>
      </Box>
      <Divider />
      <Box sx={{ flexGrow: 1, minWidth: 0, minHeight: 0, overflow: 'hidden' }}>
        <Sidebar />
      </Box>
      <Divider />
      {/* The Dash version, then this computer's print server; a click opens Printing (Bill, Dash Updates #9). */}
      <Box sx={{ px: 1, py: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 0.25 }}>
        {appVersion?.version && (
          <Typography variant="caption" color="text.disabled">
            v{appVersion.version}
          </Typography>
        )}
        <PrintServerButton />
      </Box>
    </Box>
  );

  return (
    <Box sx={{ display: 'flex', mt: BAND, height: `calc(100dvh - ${BAND})`, maxHeight: `calc(100dvh - ${BAND})`, overflow: 'hidden' }}>
      {/* Sidebar */}
      {drawerTemporary ? (
        <MuiDrawer
          variant="temporary"
          open={mobileOpen}
          onClose={handleDrawerToggle}
          ModalProps={{ keepMounted: true }}
          sx={{
            '& .MuiDrawer-paper': {
              width: SIDEBAR_WIDTH,
              boxSizing: 'border-box',
              overflowX: 'hidden',
              borderRight: '1px solid #f1f5f9',
            },
          }}
        >
          {sidebarContent}
        </MuiDrawer>
      ) : (
        <MuiDrawer
          variant="permanent"
          sx={{
            width: SIDEBAR_WIDTH,
            flexShrink: 0,
            '& .MuiDrawer-paper': {
              width: SIDEBAR_WIDTH,
              top: BAND,
              height: `calc(100% - ${BAND})`,
              boxSizing: 'border-box',
              overflowX: 'hidden',
              borderRight: '1px solid #f1f5f9',
            },
          }}
        >
          {sidebarContent}
        </MuiDrawer>
      )}

      {/* Main Content */}
      <Box sx={{ flex: 1, minWidth: 0, minHeight: 0, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        {/* AppBar */}
        {!isFieldMobile && (
          <AppBar
            position="sticky"
            color="default"
            elevation={0}
            sx={{
              borderBottom: '1px solid',
              borderColor: 'divider',
              bgcolor: 'background.paper',
            }}
          >
            <Toolbar
              variant={isPhoneShell ? 'dense' : undefined}
              sx={isPhoneShell ? { minHeight: 56, px: 1.5 } : undefined}
            >
              {drawerTemporary && (
                <IconButton edge="start" onClick={handleDrawerToggle} sx={{ mr: isPhoneShell ? 1 : 2 }}>
                  <MenuIcon />
                </IconButton>
              )}
              {/* A page's own header controls (PageHead) sit here, on the one top line. */}
              <Box id={PAGE_HEAD_SLOT_ID} sx={{ display: 'flex', alignItems: 'center', gap: 1.5, minWidth: 0, flexShrink: 1, '&:empty': { display: 'none' } }} />
              {isPhoneShell ? (
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, minWidth: 0, flexShrink: 0 }}>
                  <Box
                    component="img"
                    src={logoIcon}
                    alt=""
                    sx={{ width: 32, height: 32, display: 'block' }}
                  />
                  {/* The page name never cuts (#146): it keeps its width and the empty middle gives way. */}
                  <Typography variant="body2" fontWeight={800} noWrap sx={{ flexShrink: 0 }}>
                    {phoneShellTitle(location.pathname, lang, dashboardTab)}
                  </Typography>
                </Box>
              ) : null}
              {!isPhoneShell && kitPages > 0 ? (
                <Typography variant="h6" component="h1" noWrap sx={{ fontWeight: 800, minWidth: 0, flexShrink: 1 }}>
                  {pageTitleFor(location.pathname, location.search, location.hash, lang)}
                </Typography>
              ) : null}
              {/* The empty middle: "this is not normal" banners (View as, training register) live here, never above
                  the page (Dash Updates #54). */}
              <Box
                id={TOP_BAR_SLOT_ID}
                // On a phone its side padding would push the clock pill into the page name (#146).
                sx={{ flexGrow: 1, minWidth: 0, display: 'flex', justifyContent: 'center', px: isPhoneShell ? 0.5 : 1 }}
              >
                <TopBarBannerHost />
              </Box>
              {/* Top bar = right now: the clock, report something (#183), the one bell, me. */}
              {user ? (
                <>
                  <ClockPill />
                  <RotationPrompt />
                  <ReportSomethingButton />
                  <NotificationBell />
                  <AccountMenu />
                </>
              ) : null}
            </Toolbar>
          </AppBar>
        )}

        {/* Page Content */}
        <Box
          component="main"
          sx={{
            flex: 1,
            minWidth: 0,
            minHeight: 0,
            maxWidth: '100%',
            display: 'flex',
            flexDirection: 'column',
            overflowX: 'hidden',
            overflowY: isFocusPage || isRestorationBench || isRoutines || isRetailQa || isSignage || isAuctions || (isMobile && isTodayRunner) ? 'hidden' : 'auto',
            p: isFocusPage || isFieldMobile || isRoutines || isRetailQa || isSignage || isSchedule || isAuctions || isFloorDesk || isToday || isHomeTab || (isPhoneShell && isDashboard)
              ? 0
              : isRestoration
                ? { xs: 0.75, md: 1 }
                : isDashboard
                  ? { xs: 1, sm: 2, md: 3 }
                  : 3,
            ...(isDashboard
              ? {
                  background: DASHBOARD_BACKDROP,
                }
              : {}),
            bgcolor: isRetailQa
              ? '#f1f2ee'
              : isFieldMobile
                ? '#fff'
                : isDashboard
                  ? DASHBOARD_BACKDROP
                  : isFloorDesk
                    ? dutyColors.paper
                    : 'background.default',
          }}
        >
          <Box sx={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column', overflow: isRetailQa ? 'hidden' : undefined }}>
            <AppErrorBoundary variant="page" resetKey={location.pathname}>
              <Suspense fallback={<LoadingScreen message="Loading…" />}>
                {/* Any SKU / product / order link on any page opens its object modal (pages may wrap their own). */}
                <ObjectModalProvider>
                  <KitPageContext.Provider value={markKitPage}>
                    <PhoneShellContext.Provider value={isPhoneShell}>
                      <Outlet />
                    </PhoneShellContext.Provider>
                  </KitPageContext.Provider>
                </ObjectModalProvider>
              </Suspense>
            </AppErrorBoundary>
          </Box>
        </Box>
        {/* Print for phones: prints what phones send when this computer has it on (Settings > Printing). */}
        <PhonePrintStationRunner />
        {isPhoneShell ? <PhoneTabBar /> : null}
      </Box>
    </Box>
  );
}
