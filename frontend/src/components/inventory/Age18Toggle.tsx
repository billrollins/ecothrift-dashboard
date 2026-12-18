import { ToggleButton } from '@mui/material';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { getAge18, setAge18 } from '../../api/age18.api';

/**
 * The 18+ switch (owner 2026-12-18, Dash Update #327). The mark is on the product, so identical units get it too; the
 * register flags the line and asks for ID, and THE BINS stop before the label.
 *
 * - With a product (`productId`): it reads the product's mark and a tap saves at once.
 * - With no product yet (a new product in Add item): `value` / `onChange`; the check-in marks the product it makes.
 *
 * One size whether on or off, so nothing beside it moves.
 */
export function Age18Toggle({
  productId = null, processingRowId = null, value, onChange, disabled = false,
}: {
  productId?: number | null;
  processingRowId?: number | null;
  value?: boolean;
  onChange?: (on: boolean) => void;
  disabled?: boolean;
}) {
  const qc = useQueryClient();
  const [saving, setSaving] = useState(false);
  const key = ['age18', productId, processingRowId];
  const saved = useQuery({
    queryKey: key,
    queryFn: () => getAge18({ productId, processingRowId }),
    enabled: productId != null,
    staleTime: 30_000,
  });
  const on = productId != null ? !!saved.data?.age_18 : !!value;

  const tap = async () => {
    if (productId == null) {
      onChange?.(!on);
      return;
    }
    setSaving(true);
    try {
      qc.setQueryData(key, await setAge18({ productId, processingRowId, on: !on }));
      void qc.invalidateQueries({ queryKey: ['age18-lines'] });
    } finally {
      setSaving(false);
    }
  };

  return (
    <ToggleButton
      value="age18" size="small" selected={on} disabled={disabled || saving || (productId != null && saved.isLoading)}
      onChange={() => void tap()} aria-label="18+ item" data-testid="age18-toggle"
      sx={{
        width: 56, flexShrink: 0, py: 0.25, fontWeight: 900, lineHeight: 1.6, borderWidth: 2,
        '&.Mui-selected, &.Mui-selected:hover': { bgcolor: 'error.main', color: '#fff', borderColor: 'error.main' },
      }}
    >
      18+
    </ToggleButton>
  );
}

export default Age18Toggle;
