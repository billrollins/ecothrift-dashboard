import { Navigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { LoadingScreen } from '../../components/feedback/LoadingScreen';
import { fetchOrdersForReceiving } from '../../api/inventory.api';
import ReceivingOrderList from '../../components/inventory/receiving/ReceivingOrderList';
import { useReceivingTouchLayout } from '../../components/inventory/receiving/useReceivingTouchLayout';

/**
 * /inventory/receiving. A phone or tablet gets the order list to choose from (Dash Update #281). A computer opens
 * the next eligible order in its workspace (for-receiving ordering), whose top bar has the order picker, or Orders
 * when none are queued.
 */
export default function ReceivingEntryRedirect() {
  const touch = useReceivingTouchLayout();
  return touch ? <ReceivingOrderList /> : <DeskReceivingRedirect />;
}

function DeskReceivingRedirect() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ['ordersForReceiving', 'landing', 1],
    queryFn: async () => {
      const { data: res } = await fetchOrdersForReceiving({ page: 1, page_size: 1 });
      return res;
    },
    staleTime: 0,
  });

  if (isLoading) return <LoadingScreen />;
  if (isError) {
    return <Navigate to="/inventory/orders" replace state={{ receiveError: true }} />;
  }

  const first = data?.results?.[0];
  if (first) {
    return <Navigate to={`/inventory/receiving/${first.id}`} replace />;
  }
  return <Navigate to="/inventory/orders" replace state={{ receiveEmpty: true }} />;
}
