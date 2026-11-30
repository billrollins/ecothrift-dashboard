import { Link as RouterLink, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Alert, Box, Button, Chip, CircularProgress, Typography } from '@mui/material';
import { getBStockDispute } from '../../../api/bstockDisputes.api';
import { BStockDisputeEditor } from './BStockDisputeEditor';
import { BStockDisputeFiling } from './BStockDisputeFiling';
import { detailKey } from './bstockDisputeDisplay';

/** One B-Stock dispute in Dash: what B-Stock sees, editable, then filing it (Dash Update #238). */
export default function BStockDisputePage() {
  const params = useParams<{ id: string; disputeId: string }>();
  const orderId = Number(params.id);
  const disputeId = Number(params.disputeId);
  const { data, isLoading, isError } = useQuery({
    queryKey: detailKey(orderId, disputeId),
    queryFn: async () => (await getBStockDispute(orderId, disputeId)).data,
    enabled: Number.isInteger(orderId) && Number.isInteger(disputeId),
  });

  if (isLoading) return <Box sx={{ p: 6, textAlign: 'center' }}><CircularProgress /></Box>;
  if (isError || !data) return <Alert severity="error" sx={{ m: 3 }}>This dispute could not be loaded.</Alert>;

  return (
    <Box sx={{ p: { xs: 1.5, md: 3 }, maxWidth: 1700, mx: 'auto', width: '100%', minWidth: 0, boxSizing: 'border-box' }}>
      <Box sx={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 1.5, mb: 2 }}>
        <Typography component="h1" sx={{ fontSize: 22, fontWeight: 800 }}>B-Stock dispute · {data.order.order_number}</Typography>
        <Chip label={data.status_label} color={data.status === 'refunded' ? 'success' : data.status === 'draft' ? 'default' : 'primary'} />
        <Box sx={{ flex: 1 }} />
        <Button component={RouterLink} to={`/inventory/orders/${orderId}/truck`}>Truck page</Button>
      </Box>
      <BStockDisputeEditor orderId={orderId} dispute={data} />
      <BStockDisputeFiling orderId={orderId} dispute={data} />
    </Box>
  );
}
