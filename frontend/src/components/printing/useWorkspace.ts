import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useSnackbar } from 'notistack';
import { localPrintService } from '../../services/localPrintService';
import type { PrinterCard, Workspace } from '../../printing/workspace';

/** This computer's workspace with each printer's Windows paper size. No data: the print server is older than 1.15.0. */
export function useWorkspace(online: boolean) {
  const qc = useQueryClient();
  const { enqueueSnackbar } = useSnackbar();
  const query = useQuery<Workspace>({
    queryKey: ['ps-workspace'], queryFn: () => localPrintService.getWorkspace(), enabled: online, retry: false,
  });
  const save = useMutation({
    mutationFn: (ws: Workspace) => localPrintService.saveWorkspace(ws),
    onSuccess: (ws) => {
      qc.setQueryData(['ps-workspace'], ws);
      qc.invalidateQueries({ queryKey: ['ps-cards'] });
      qc.invalidateQueries({ queryKey: ['ps-settings'] });
    },
    onError: (err) => enqueueSnackbar(err instanceof Error ? err.message : 'Not saved', { variant: 'error' }),
  });
  return { ...query, save };
}

/** The cards alone, for a page that shows where its labels print. Null: none set up here. */
export function usePrinterCards(): PrinterCard[] | null {
  const { data } = useQuery<Workspace>({
    queryKey: ['ps-cards'], queryFn: () => localPrintService.getCards(), retry: false, staleTime: 30_000,
  });
  return data?.printers?.length ? data.printers : null;
}
